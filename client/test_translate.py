"""Tests for the plain-English layer, using a real passport from the local network."""
from translate import describe_passport, describe_edition, describe_quote, compliance_from_passport

PASSPORT = {'deposit-paid': 128, 'services': [{'note': 'First service: oil and filter', 'included': True, 'workshop': 16, 'miles': 6000, 'at': 1796552999158}], 'odometer': 6650, 'services-left': 2, 'money': {'price': 1050, 'deposit': 128, 'vat': 210, 'delivery': 20, 'total': 1280}, 'buyer': 13, 'warranty-until': 1891160777301, 'owner': 133, 'nft': 0, 'status': 'DELIVERED', 'chassis': 'CH-1001', 'telemetry': [{'miles-driven': 300, 'fuel': 10, 'mpg': 30.0, 'device': 12, 'at': 1796553120578}, {'miles-driven': 350, 'fuel': 10, 'mpg': 35.0, 'device': 12, 'at': 1796553139764}], 'options': ['paint'], 'compliance': {}, 'listing': None, 'delivered-at': 1796552777301, 'owners': [{'price': 1280, 'owner': 13, 'at': 1796552777301}, {'royalty': 100, 'price': 2000, 'owner': 133, 'at': 1796556204399}], 'spec': {'trim': 'Leather', 'colour': 'Blue'}}
NOW = 1796560000000


def test_passport_text():
    t = describe_passport(PASSPORT, {133: "Jimmy"}, now_ms=NOW)
    assert "delivered to its owner" in t
    assert "Current owner: Jimmy (#133)" in t
    assert "Odometer: 6,650 miles" in t
    assert "32.5 miles per gallon" in t
    assert "MOT: no certificate recorded" in t
    assert "royalty 100 to the maker" in t


def test_compliance_expiry():
    p = dict(PASSPORT, compliance={"MOT": {"valid-until": NOW + 1000}, "INSURANCE": {"valid-until": NOW - 1000}})
    s = compliance_from_passport(p, NOW)
    assert s == {"MOT": "VALID", "ROAD-TAX": "MISSING", "INSURANCE": "EXPIRED"}


def test_edition_and_quote():
    e = {'paused': False, 'edition-size': 20, 'model': 'Sports car', 'remaining': 19, 'showpiece': False, 'sold': 1}
    assert "1 of 20" in describe_edition(e)
    q = {'price': 1050, 'deposit': 128, 'vat': 210, 'delivery': 20, 'total': 1280}
    assert "= 1,280" in describe_quote(q)


def test_unknown_car():
    assert describe_passport(None) == "No such car."
