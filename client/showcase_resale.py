"""Resales for car No. 2: Jimmy sells to Rob, then Rob sells to Harry.

Usage (testnet):  $env:CONVEX_NETWORK="testnet"; python showcase_resale.py
Run showcase.py first, and add_buyer.py HARRY before the second sale.
Each sale is skipped if it already happened, so it is safe to re-run.
Jimmy's sale waits out the 2-minute lock-in; Rob's does not, because the lock-in counts from delivery.
"""
import time
from actions import Actions
from convex_rest import ConvexError

YEAR = 31536000000
SERIAL = 2
a = Actions()


def resell(seller, buyer, price):
    print(f"{seller.title()} offers car No. {SERIAL}, lists it at {price}...")
    a.offer_nft(seller, SERIAL)
    while True:
        try:
            a.list_car(seller, SERIAL, price)
            break
        except ConvexError:
            print("   still locked, waiting...")
            time.sleep(10)
    print(f"{buyer.title()} buys it, NFT", a.buy_resale(buyer, SERIAL, price))
    for kind, ref in (("MOT", "MOT-0002"), ("ROAD-TAX", "VED-0002"), ("INSURANCE", "POL-0002")):
        a.set_compliance("KIM", SERIAL, kind, YEAR, ref)  # the contract resets certificates on a sale
    print("   certificates re-recorded for the new owner.")


car = a.passport(SERIAL)
if car is None:
    raise SystemExit("Car No. 2 does not exist yet. Run showcase.py first.")
if len(car["owners"]) == 1 and car["owner"] == a.addr("JIMMY"):
    resell("JIMMY", "ROB", 1800)
    car = a.passport(SERIAL)
if len(car["owners"]) == 2 and car["owner"] == a.addr("ROB"):
    if "HARRY_ADDRESS" not in a.env:
        raise SystemExit("Harry does not exist yet. Run:  python add_buyer.py HARRY")
    resell("ROB", "HARRY", 2200)
else:
    print("No sale needed: car No. 2 has already changed hands as far as this script goes.")
print("Done. Refresh the dashboard.")
