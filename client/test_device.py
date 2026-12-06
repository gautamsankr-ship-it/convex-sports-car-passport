import random
from device_sim import next_reading


def test_reading_goes_up_and_fuel_positive():
    rng = random.Random(1)
    odo = 6650
    for _ in range(50):
        new, fuel = next_reading(odo, rng)
        assert new > odo and fuel >= 1
        odo = new
