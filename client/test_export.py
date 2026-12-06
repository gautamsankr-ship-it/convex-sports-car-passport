"""Download tests: CSV, Excel and PDF built from a sample passport. No network needed."""
import csv
import io

from fastapi.testclient import TestClient

from api import create_app
from export import car_sections, fleet_sections, render
from test_api import Fake
from test_translate import NOW, PASSPORT

NAMES = {133: "Jimmy", 13: "Rob"}


def test_sections_match_the_passport():
    s = dict((n, (h, r)) for n, h, r in car_sections(PASSPORT, NAMES, NOW))
    assert ("Current owner", "Jimmy (#133)") in s["Overview"][1]
    assert ("Total price", 1280) in s["Overview"][1]
    certs = s["MOT, road tax and insurance"][1]
    assert certs[0] == ["MOT", "Missing", "", ""]
    assert len(s["Fuel readings"][1]) == 2
    assert s["Owner history"][1][1] == ["06 Dec 2026", "Jimmy (#133)", 2000, 100]


def test_csv_xlsx_pdf_are_real_files():
    sections = car_sections(PASSPORT, NAMES, NOW)
    text = render("csv", "Passport", sections).decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[0] == ["Passport"] and ["Chassis", "CH-1001"] in rows

    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(render("xlsx", "Passport", sections)))
    assert "Overview" in wb.sheetnames and wb["Service history"]["C2"].value == "First service: oil and filter"

    pdf = render("pdf", "Passport", sections, "Test")
    assert pdf.startswith(b"%PDF") and len(pdf) > 1000


def test_fleet_sections():
    cars = [{"serial": 1, "chassis": "CH-1001", "status": "DELIVERED", "owner": 133, "odometer": 6650,
             "listing": {"price": 2500, "seller": 133}}]
    (name, headers, rows), = fleet_sections(cars, NAMES)
    assert rows[0] == [1, "CH-1001", "delivered to its owner", "Jimmy (#133)", 6650, 2500]


def test_download_routes():
    c = TestClient(create_app(Fake(), NAMES))
    r = c.get("/export/cars/1?format=pdf")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert "CH-1001-passport.pdf" in r.headers["content-disposition"]
    assert c.get("/export/cars/1?format=xlsx").status_code == 200
    assert b"CH-1001" in c.get("/export/cars/1").content
    assert c.get("/export/cars?format=csv").status_code == 200
    assert c.get("/export/cars/1?format=doc").status_code == 400
    assert c.get("/export/cars/99").status_code == 404
