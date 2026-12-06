"""Download a car passport (or the whole fleet) as CSV, Excel or PDF.

Everything is built from the same plain-English data as the web page, so a download
always matches what the dashboard shows. Pure functions: no network, easy to test.
"""
import csv
import io
from datetime import datetime, timezone

from translate import (COMPLIANCE_NAME, STATUS_TEXT, compliance_from_passport, fmt_addr, fmt_date,
                       fmt_money, fmt_time)

FORMATS = {
    "csv": ("text/csv; charset=utf-8", "csv"),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"),
    "pdf": ("application/pdf", "pdf"),
}
CERT_ORDER = ("MOT", "ROAD-TAX", "INSURANCE")


def car_sections(p, names=None, now_ms=0):
    """A passport as a list of (title, headers, rows). Every cell is text or a number."""
    names = names or {}
    money = p.get("money") or {}
    delivered = p["status"] == "DELIVERED"
    overview = [
        ("Chassis", p["chassis"]),
        ("Status", STATUS_TEXT.get(p["status"], p["status"])),
        ("Colour", (p.get("spec") or {}).get("colour", "")),
        ("Trim", (p.get("spec") or {}).get("trim", "")),
        ("Options", ", ".join(p.get("options") or []) or "none"),
    ]
    if money:
        overview += [("Price before VAT", money["price"]), ("VAT", money["vat"]),
                     ("Delivery", money["delivery"]), ("Total price", money["total"])]
    if delivered:
        overview += [
            ("Current owner", fmt_addr(p.get("owner"), names)),
            ("NFT id", p.get("nft")),
            ("Odometer (miles)", p.get("odometer")),
            ("Delivered", fmt_date(p["delivered-at"]) if p.get("delivered-at") else ""),
            ("Warranty until", fmt_date(p["warranty-until"]) if p.get("warranty-until") else ""),
            ("Included services left", p.get("services-left")),
        ]
    if p.get("listing"):
        overview.append(("For sale at", p["listing"]["price"]))
    sections = [("Overview", ["Field", "Value"], overview)]

    if delivered:
        status = compliance_from_passport(p, now_ms)
        rows = []
        for kind in CERT_ORDER:
            cert = (p.get("compliance") or {}).get(kind)
            rows.append([COMPLIANCE_NAME[kind], status.get(kind, "MISSING").title(),
                         fmt_date(cert["valid-until"]) if cert else "", cert["ref"] if cert else ""])
        sections.append(("MOT, road tax and insurance", ["Certificate", "Status", "Valid until", "Reference"], rows))

    sections.append(("Service history", ["Date", "Miles", "Work", "Workshop", "Cost"],
                     [[fmt_date(s["at"]), s["miles"], s["note"], fmt_addr(s["workshop"], names),
                       "included" if s["included"] else "paid"] for s in p.get("services") or []]))
    sections.append(("Fuel readings", ["Date", "Miles driven", "Fuel", "Miles per gallon"],
                     [[fmt_date(t["at"]), t["miles-driven"], t["fuel"], round(t["mpg"], 1)]
                      for t in p.get("telemetry") or []]))
    sections.append(("Owner history", ["Date", "Owner", "Price", "Royalty to maker"],
                     [[fmt_date(o["at"]), fmt_addr(o["owner"], names), o["price"], o.get("royalty", 0)]
                      for o in p.get("owners") or []]))
    return sections


def fleet_sections(cars, names=None):
    """cars: the /cars summaries."""
    names = names or {}
    rows = [[c["serial"], c["chassis"], STATUS_TEXT.get(c["status"], c["status"]),
             fmt_addr(c.get("owner"), names) if c.get("owner") is not None else "",
             c.get("odometer") if c.get("odometer") is not None else "",
             (c.get("listing") or {}).get("price", "")] for c in cars]
    return [("All cars", ["Serial", "Chassis", "Status", "Owner", "Odometer (miles)", "For sale at"], rows)]


def to_csv(title, sections):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow([title])
    for name, headers, rows in sections:
        w.writerow([])
        w.writerow([name])
        w.writerow(headers)
        w.writerows(rows)
    return ("﻿" + out.getvalue()).encode("utf-8")  # BOM so Excel reads it as UTF-8


def to_xlsx(title, sections):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    wb.remove(wb.active)
    for name, headers, rows in sections:
        ws = wb.create_sheet(name[:31])
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for r in rows:
            ws.append(list(r))
        for i, col in enumerate(ws.columns, 1):
            width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = min(max(width + 2, 10), 60)
    wb.properties.title = title
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _latin(s):
    """The built-in PDF fonts only cover Latin-1, so swap anything else for a safe character."""
    return str(s).replace("·", "-").encode("latin-1", "replace").decode("latin-1")


def to_pdf(title, sections, note=""):
    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, _latin(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    stamp = datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC")
    pdf.multi_cell(0, 5, _latin(f"Generated {stamp}. {note}".strip()), new_x="LMARGIN", new_y="NEXT")
    for name, headers, rows in sections:
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 7, _latin(name), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        if not rows:
            pdf.cell(0, 6, "Nothing recorded.", new_x="LMARGIN", new_y="NEXT")
            continue
        with pdf.table(first_row_as_headings=True) as table:
            head = table.row()
            for h in headers:
                head.cell(_latin(h))
            for r in rows:
                row = table.row()
                for v in r:
                    row.cell(_latin(fmt_money(v) if isinstance(v, int) and not isinstance(v, bool) and abs(v) >= 1000 else v))
    return bytes(pdf.output())


def render(fmt, title, sections, note=""):
    if fmt == "csv":
        return to_csv(title, sections)
    if fmt == "xlsx":
        return to_xlsx(title, sections)
    if fmt == "pdf":
        return to_pdf(title, sections, note)
    raise ValueError(f"Unknown format {fmt}")
