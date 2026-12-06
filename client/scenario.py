"""Run a whole car life from Python on your local network and print it in plain English.

Usage:  python scenario.py
Needs: a deployed factory (python deploy_factory.py). Takes about 2 minutes because
of the resale lock-in in the demo configuration.
"""
import time
from actions import Actions
from convex_rest import ConvexError
from translate import describe_edition, describe_passport, describe_compliance

YEAR = 31536000000
a = Actions()
NAMES = {a.addr("MAKER"): "Alice (maker)", a.addr("ROB"): "Rob", a.addr("KIM"): "Kim (attester)",
         a.addr("JIMMY"): "Jimmy", a.addr("WORKSHOP"): "Workshop", a.addr("DEVICE"): "Device"}


def step(text):
    print(f"\n== {text}")


def expect_refusal(code, fn):
    """Run fn and require the contract to refuse it with the given error code."""
    try:
        fn()
    except ConvexError as e:
        assert code in str(e), f"expected {code}, got {e}"
        print(f"   refused as expected: {e}")
        return
    raise AssertionError(f"expected {code} but the call succeeded")


def show(serial):
    print(describe_passport(a.passport(serial), NAMES, now_ms=int(time.time() * 1000)))


step("Maker approves the roles")
a.allow_buyer("ROB"); a.allow_buyer("JIMMY")
a.approve_workshop("WORKSHOP"); a.approve_device("DEVICE"); a.approve_attester("KIM")
print("   Rob and Jimmy may buy; the workshop, the device and Kim are approved.")

step("Price quote")
print("  ", a.quote(["paint"]))

step("Rob orders a car (deposit 128)")
serial = a.order_car("ROB", ["paint"], {"colour": "Blue", "trim": "Leather"}, 128)
print("   order number:", serial)
print("  ", describe_edition(a.edition_status()))

step("Rob cannot move the build; the maker can, in order")
expect_refusal("TRUST", lambda: a._tx("ROB", f"(set-status {serial} :IN-BUILD)"))
for s in ("IN-BUILD", "INSPECTED", "READY"):
    print("  ", a.set_status(serial, s))

step("Rob takes delivery (balance 1152) and receives the NFT")
nft = a.take_delivery("ROB", serial, 1152)
print("   NFT id:", nft)

step("Service, odometer and telemetry")
expect_refusal("TRUST", lambda: a.add_service("ROB", serial, 7000, "Owner test"))
print("   services left:", a.add_service("WORKSHOP", serial, 6000, "First service: oil and filter"))
expect_refusal("ODOMETER", lambda: a.add_service("WORKSHOP", serial, 5000, "Wrong reading"))
print("   mpg:", a.add_telemetry("DEVICE", serial, 6300, 10))
expect_refusal("ODOMETER", lambda: a.add_telemetry("DEVICE", serial, 6200, 10))
print("   mpg:", a.add_telemetry("DEVICE", serial, 6650, 10))

step("Kim records MOT, road tax and insurance")
expect_refusal("TRUST", lambda: a.set_compliance("ROB", serial, "MOT", YEAR, "MOT-0001"))
for kind, ref in (("MOT", "MOT-0001"), ("ROAD-TAX", "VED-0001"), ("INSURANCE", "POL-0001")):
    a.set_compliance("KIM", serial, kind, YEAR, ref)
print("   road-legal:", a.road_legal(serial))
show(serial)

step("Rob offers the car, waits out the 2-minute lock-in, then lists it")
a.offer_nft("ROB", serial)
print("   trying to list; the demo lock-in lasts 2 minutes after delivery...")
while True:
    try:
        print("   listed at", a.list_car("ROB", serial, 2000))
        break
    except ConvexError:
        print("   still locked, waiting...")
        time.sleep(10)

step("Jimmy buys the car")
expect_refusal("FUNDS", lambda: a.buy_resale("JIMMY", serial, 1000))
print("   bought NFT", a.buy_resale("JIMMY", serial, 2000))
print("   compliance after the sale:", describe_compliance(a.compliance_status(serial)))
show(serial)

step("Maker collects the income")
print("   withdrawn:", a.withdraw(), "(expect 1380: 1280 for the car plus 100 royalty)")
print("\nDone.")
