"""Typed read functions for the sports-car factory contract."""
from convex_rest import ConvexClient


def _cvx_list(items):
    """Turn ['paint', 'carbon-trim'] into the Convex source text [:paint :carbon-trim]."""
    return "[" + " ".join(":" + str(i).lstrip(":") for i in items) + "]"


class Factory:
    def __init__(self, address, client=None, caller=12):
        self.address = address
        self.client = client or ConvexClient()
        self.caller = caller  # any funded account works for read-only queries

    def _call(self, expr):
        return self.client.query(self.caller, f"(call #{self.address} {expr})")

    def edition_status(self):
        return self._call("(edition-status)")

    def quote(self, options=()):
        return self._call(f"(quote-car {_cvx_list(options)})")

    def passport(self, serial):
        return self._call(f"(passport {int(serial)})")

    def compliance_status(self, serial):
        return self._call(f"(compliance-status {int(serial)})")

    def road_legal(self, serial):
        return self._call(f"(road-legal {int(serial)})")

    def efficiency(self, serial):
        return self._call(f"(efficiency {int(serial)})")

    def service_history(self, serial):
        return self._call(f"(service-history {int(serial)})")

    def registry(self):
        return self._call("(registry)")
