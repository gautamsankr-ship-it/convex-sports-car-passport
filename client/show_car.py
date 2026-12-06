"""Print a car's passport in plain English.

Usage (PowerShell, from the client folder):
    python show_car.py 132 1
where 132 is the factory address and 1 is the car's serial number.
"""
import sys
import time
from factory import Factory
from translate import describe_edition, describe_passport

NAMES = {12: "Alice (maker)", 13: "Rob", 14: "Kim (attester)", 16: "Workshop", 133: "Jimmy"}

address = int(sys.argv[1]) if len(sys.argv) > 1 else 132
serial = int(sys.argv[2]) if len(sys.argv) > 2 else 1
f = Factory(address)
print(describe_edition(f.edition_status()))
print()
print(describe_passport(f.passport(serial), NAMES, now_ms=int(time.time() * 1000)))
