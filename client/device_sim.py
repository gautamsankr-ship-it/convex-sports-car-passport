"""Simulated connected-car device.

Sends an odometer reading and fuel use for one car every few seconds, signed as the
DEVICE demo account. No GPS or location is sent: only mileage and fuel.

Usage:  python device_sim.py [serial] [readings] [seconds_between]
Example: python device_sim.py 1 5 3
"""
import random
import sys
import time

from actions import Actions
from convex_rest import ConvexError


def next_reading(odometer, rng):
    """Return (new_odometer, fuel_gallons) for a plausible short trip."""
    miles = rng.randint(20, 120)
    mpg = rng.uniform(24.0, 38.0)
    fuel = max(1, round(miles / mpg))
    return odometer + miles, fuel


def main():
    serial = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    readings = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    pause = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
    a = Actions()
    rng = random.Random()
    for n in range(1, readings + 1):
        car = a.passport(serial)
        if car is None or car["status"] != "DELIVERED":
            sys.exit("Car is not delivered, so the device cannot report on it.")
        odo, fuel = next_reading(car["odometer"], rng)
        try:
            mpg = a.add_telemetry("DEVICE", serial, odo, fuel)
            print(f"reading {n}: odometer {odo:,} miles, fuel {fuel} gal, {mpg:.1f} mpg")
        except ConvexError as e:
            print(f"reading {n} refused by the contract: {e}")
        time.sleep(pause)
    eff = a.efficiency(serial)
    print(f"Average so far: {eff['avg-mpg']:.1f} mpg over {eff['total-miles']:,} miles")


if __name__ == "__main__":
    main()
