"""Turn raw contract data into plain English.

Convex REST returns keywords as plain strings (e.g. 'DELIVERED'), addresses as
numbers and times as Unix milliseconds. These helpers make that readable.
"""
from datetime import datetime, timezone

STATUS_TEXT = {
    "SHOWPIECE": "the manufacturer's showpiece (not for sale)",
    "ORDERED": "ordered, deposit paid",
    "IN-BUILD": "being built",
    "INSPECTED": "built and inspected",
    "READY": "ready for delivery",
    "DELIVERED": "delivered to its owner",
    "CANCELLED": "order cancelled",
    "SCRAPPED": "scrapped (end of life)",
}
COMPLIANCE_NAME = {"MOT": "MOT", "ROAD-TAX": "Road tax", "INSURANCE": "Insurance"}
REASON_TEXT = {"END-OF-LIFE": "end of life", "TOTAL-LOSS": "total loss"}


def fmt_time(ms):
    """Unix milliseconds to a readable UTC date and time."""
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%d %b %Y %H:%M UTC")


def fmt_date(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%d %b %Y")


def fmt_addr(a, names=None):
    if a is None:
        return "nobody"
    label = (names or {}).get(a)
    return f"{label} (#{a})" if label else f"#{a}"


def fmt_money(x):
    return f"{x:,}"


def describe_edition(e):
    state = "paused" if e["paused"] else "open"
    show = "present" if e["showpiece"] else "not yet created"
    return (f"{e['model']}: {e['sold']} of {e['edition-size']} numbered cars ordered, "
            f"{e['remaining']} remaining. The factory is {state}. Showpiece No. 0 is {show}.")


def describe_quote(q):
    return (f"Price {fmt_money(q['price'])} + VAT {fmt_money(q['vat'])} + delivery "
            f"{fmt_money(q['delivery'])} = {fmt_money(q['total'])}. "
            f"Deposit {fmt_money(q['deposit'])} now, the rest on delivery.")


def describe_compliance(status, record=None, now_ms=None):
    """status is {'MOT': 'VALID', ...}; record is the passport's compliance map."""
    lines = []
    for kind in ("MOT", "ROAD-TAX", "INSURANCE"):
        s = status.get(kind, "MISSING")
        name = COMPLIANCE_NAME[kind]
        entry = (record or {}).get(kind)
        if s == "VALID" and entry:
            lines.append(f"{name}: valid until {fmt_date(entry['valid-until'])}")
        elif s == "EXPIRED" and entry:
            lines.append(f"{name}: EXPIRED on {fmt_date(entry['valid-until'])}")
        elif s == "VALID":
            lines.append(f"{name}: valid")
        elif s == "EXPIRED":
            lines.append(f"{name}: EXPIRED")
        else:
            lines.append(f"{name}: no certificate recorded")
    return lines


def compliance_from_passport(p, now_ms):
    """Work out VALID / EXPIRED / MISSING from a passport and the current time."""
    rec = p.get("compliance") or {}
    out = {}
    for kind in ("MOT", "ROAD-TAX", "INSURANCE"):
        e = rec.get(kind)
        out[kind] = "MISSING" if e is None else ("VALID" if e["valid-until"] > now_ms else "EXPIRED")
    return out


def describe_passport(p, names=None, now_ms=None):
    """A plain-English summary of one car's passport."""
    if p is None:
        return "No such car."
    lines = []
    spec = p.get("spec") or {}
    lines.append(f"Car {p['chassis']}: {spec.get('colour', '?')} with {spec.get('trim', '?')} trim, "
                 f"{STATUS_TEXT.get(p['status'], p['status'].lower())}.")
    if p.get("options"):
        lines.append("Options: " + ", ".join(p["options"]) + ".")
    m = p.get("money")
    if m:
        lines.append(f"Price {fmt_money(m['total'])} including VAT and delivery.")
    if p["status"] == "CANCELLED":
        lines.append(f"The order was cancelled. Fee kept {fmt_money(p['fee'])}, refunded {fmt_money(p['refunded'])}.")
    if p.get("delivered-at"):
        lines.append(f"Delivered on {fmt_date(p['delivered-at'])}; warranty until {fmt_date(p['warranty-until'])}.")
        lines.append(f"Current owner: {fmt_addr(p.get('owner'), names)}. NFT id {p.get('nft')}.")
        lines.append(f"Odometer: {p['odometer']:,} miles. Included services left: {p['services-left']}.")
    if p.get("listing"):
        lines.append(f"For sale at {fmt_money(p['listing']['price'])}.")
    for s in p.get("services") or []:
        tag = "included" if s["included"] else "paid"
        lines.append(f"Service on {fmt_date(s['at'])} at {s['miles']:,} miles by {fmt_addr(s['workshop'], names)}: "
                     f"{s['note']} ({tag}).")
    t = p.get("telemetry") or []
    if t:
        miles = sum(x["miles-driven"] for x in t)
        fuel = sum(x["fuel"] for x in t)
        lines.append(f"Fuel economy: {miles / fuel:.1f} miles per gallon over {miles:,} miles ({len(t)} readings).")
    if p.get("delivered-at") and p["status"] == "DELIVERED":
        if now_ms is not None:
            status = compliance_from_passport(p, now_ms)
            lines.extend(describe_compliance(status, p.get("compliance")))
    if p.get("owners"):
        lines.append("Owner history:")
        for o in p["owners"]:
            extra = f", royalty {fmt_money(o['royalty'])} to the maker" if "royalty" in o else ""
            lines.append(f"  {fmt_date(o['at'])}: {fmt_addr(o['owner'], names)} at {fmt_money(o['price'])}{extra}")
    if p["status"] == "SCRAPPED":
        sc = p["scrapped"]
        lines.append(f"Scrapped on {fmt_date(sc['at'])} ({REASON_TEXT.get(sc['reason'], sc['reason'])}) at "
                     f"{sc['odometer']:,} miles, recorded by {fmt_addr(sc['by'], names)}.")
    return "\n".join(lines)
