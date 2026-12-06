"""Add a showpiece (No. 0) and a second delivered car, so a fresh network looks lived-in.

Usage (testnet):  $env:CONVEX_NETWORK="testnet"; python showcase.py
Needs: a deployed factory with the roles approved (run scenario.py once first).
Safe to re-run: it skips anything that already exists.
"""
import time
from actions import Actions

YEAR = 31536000000
a = Actions()
edition = a.edition_status()

if edition.get("showpiece"):
    print("Showpiece No. 0 already exists, skipping.")
else:
    print("Maker reserves Showpiece No. 0, nft id:",
          a.reserve_showpiece({"colour": "Silver", "trim": "Carbon"}))

if edition.get("sold", 0) >= 2:
    print("A second car already exists, skipping.")
else:
    print("Jimmy orders a second car...")
    serial = a.order_car("JIMMY", ["paint"], {"colour": "Red", "trim": "Alcantara"}, 128)
    print("   order number:", serial)
    for status in ("IN-BUILD", "INSPECTED", "READY"):
        a.set_status(serial, status)
        print("   status:", status)
    print("   delivered, nft id:", a.take_delivery("JIMMY", serial, 1152))
    print("   services left:", a.add_service("WORKSHOP", serial, 1500, "First service: oil and filter"))
    print("   mpg:", a.add_telemetry("DEVICE", serial, 1700, 10))
    print("   mpg:", a.add_telemetry("DEVICE", serial, 2000, 10))
    for kind, ref in (("MOT", "MOT-0002"), ("ROAD-TAX", "VED-0002"), ("INSURANCE", "POL-0002")):
        a.set_compliance("KIM", serial, kind, YEAR, ref)
    print("   road-legal:", a.road_legal(serial))
print("\nDone. Refresh the dashboard.")
