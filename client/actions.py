"""Signed write functions for the factory, one per contract function.

Each method names the demo role that signs (MAKER, ROB, KIM, JIMMY, WORKSHOP, DEVICE).
"""
import json
from factory import Factory, _cvx_list
from keys import actor, load_env


def cvx_val(v):
    if isinstance(v, str):
        return json.dumps(v)
    return str(v)


def cvx_map(d):
    return "{" + " ".join(f":{k} {cvx_val(v)}" for k, v in d.items()) + "}"


class Actions(Factory):
    def __init__(self, address=None, client=None):
        self.env = load_env()
        address = address or int(self.env["FACTORY_ADDRESS"])
        super().__init__(address, client)

    def addr(self, role):
        return actor(role, self.env)[0]

    def _tx(self, role, expr, offer=None):
        address, seed = actor(role, self.env)
        amount = f" {offer}" if offer is not None else ""
        out = self.client.transact(address, f"(call #{self.address}{amount} {expr})", seed)
        return out.get("value")

    # --- owner (maker) ---
    def allow_buyer(self, buyer_role):
        return self._tx("MAKER", f"(allow-buyer #{self.addr(buyer_role)})")

    def approve_workshop(self, role):
        return self._tx("MAKER", f"(approve-workshop #{self.addr(role)})")

    def approve_device(self, role):
        return self._tx("MAKER", f"(approve-device #{self.addr(role)})")

    def approve_attester(self, role):
        return self._tx("MAKER", f"(approve-attester #{self.addr(role)})")

    def set_status(self, serial, status):
        return self._tx("MAKER", f"(set-status {int(serial)} :{status})")

    def set_paused(self, flag):
        return self._tx("MAKER", f"(set-paused {'true' if flag else 'false'})")

    def reserve_showpiece(self, spec):
        return self._tx("MAKER", f"(reserve-showpiece {cvx_map(spec)})")

    def withdraw(self):
        return self._tx("MAKER", "(withdraw)")

    # --- buyer ---
    def order_car(self, role, options, spec, deposit):
        return self._tx(role, f"(order-car {_cvx_list(options)} {cvx_map(spec)})", offer=deposit)

    def take_delivery(self, role, serial, balance):
        return self._tx(role, f"(take-delivery {int(serial)})", offer=balance)

    def cancel_order(self, role, serial):
        return self._tx(role, f"(cancel-order {int(serial)})")

    def list_car(self, role, serial, price):
        return self._tx(role, f"(list-car {int(serial)} {int(price)})")

    def cancel_listing(self, role, serial):
        return self._tx(role, f"(cancel-listing {int(serial)})")

    def buy_resale(self, role, serial, amount):
        return self._tx(role, f"(buy-resale {int(serial)})", offer=amount)

    def offer_nft(self, role, serial):
        """The owner offers the car's NFT to the factory (needed before listing, buying or scrapping)."""
        nft_id = self.passport(serial)["nft"]
        address, seed = actor(role, self.env)
        src = ("(do (import convex.asset :as asset) (import asset.nft.basic :as nft) "
               f"(asset/offer #{self.address} [nft #{{{nft_id}}}]))")
        return self.client.transact(address, src, seed).get("value")

    # --- workshop, device, attester ---
    def add_service(self, role, serial, miles, note):
        return self._tx(role, f"(add-service {int(serial)} {int(miles)} {cvx_val(note)})")

    def add_telemetry(self, role, serial, reading, fuel):
        return self._tx(role, f"(add-telemetry {int(serial)} {int(reading)} {int(fuel)})")

    def set_compliance(self, role, serial, kind, valid_ms, ref):
        return self._tx(role, f"(set-compliance {int(serial)} :{kind} (+ *timestamp* {int(valid_ms)}) {cvx_val(ref)})")

    def scrap_car(self, role, serial, reason):
        return self._tx(role, f"(scrap-car {int(serial)} :{reason})")
