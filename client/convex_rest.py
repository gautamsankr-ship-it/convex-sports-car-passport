"""Minimal Convex REST client (read-only layer).

Talks to a local Convex peer, for example http://localhost:8080/api.
Signed transactions are added in the next step.
"""
import json
import requests
from nacl.signing import SigningKey


class ConvexError(Exception):
    """Raised when the peer returns an error for a query."""

    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class ConvexClient:
    def __init__(self, api=None, timeout=30):
        if api is None:
            from keys import default_api  # local or testnet, chosen by CONVEX_NETWORK
            api = default_api()
        self.api = api.rstrip("/")
        self.timeout = timeout
        # A session that ignores system proxy settings, so local calls are never intercepted.
        self.session = requests.Session()
        self.session.trust_env = False

    def query_raw(self, address, source):
        """Run a read-only expression and return the full JSON response."""
        # The peer requires an explicit JSON content type; without it the request hangs.
        res = self.session.post(
            f"{self.api}/v1/query",
            data=json.dumps({"address": address, "source": source}),
            headers={"Content-Type": "application/json"},
            timeout=self.timeout,
        )
        return res.status_code, res.json()

    def query(self, address, source):
        """Run a read-only expression and return its value, or raise ConvexError."""
        status, payload = self.query_raw(address, source)
        if "errorCode" in payload:
            raise ConvexError(payload["errorCode"], payload.get("value"))
        return payload.get("value")

    # ---- signed transactions -------------------------------------------------
    def _post(self, path, body):
        res = self.session.post(
            f"{self.api}{path}",
            data=json.dumps(body),
            headers={"Content-Type": "application/json"},
            timeout=self.timeout,
        )
        try:
            payload = res.json()
        except ValueError:
            payload = {"error": res.text}
        return res.status_code, payload

    def transact(self, address, source, seed_hex):
        """Prepare, sign and submit a transaction as `address`.

        seed_hex is the account's 32-byte Ed25519 private seed (64 hex digits).
        Returns the submit response. Raises ConvexError if prepare or submit is refused.
        """
        status, prep = self._post("/v1/transaction/prepare", {"address": str(address), "source": source})
        if "hash" not in prep or "data" not in prep:
            raise ConvexError(prep.get("errorCode", status), prep.get("error") or prep.get("value") or prep)
        key = SigningKey(bytes.fromhex(seed_hex))
        sig = key.sign(bytes.fromhex(prep["hash"])).signature.hex()
        public = key.verify_key.encode().hex()
        status, out = self._post("/v1/transaction/submit", {
            "hash": prep["hash"],
            "data": prep["data"],
            "accountKey": public,
            "sig": sig,
        })
        if "errorCode" in out:
            raise ConvexError(out["errorCode"], out.get("value"))
        if "error" in out and "value" not in out:
            raise ConvexError(status, out["error"])
        return out

    # ---- public network helpers ----------------------------------------------
    def create_account(self, public_key_hex):
        """Create an account controlled by this public key. Returns the new address number."""
        status, out = self._post("/v1/createAccount", {"accountKey": public_key_hex})
        address = out.get("address") if isinstance(out, dict) else out
        if status != 200 or address is None:
            raise ConvexError(status, f"createAccount failed: {out}")
        return int(str(address).lstrip("#"))

    def faucet(self, address, amount):
        """Ask a test network's faucet for free test coins (amount in copper)."""
        status, out = self._post("/v1/faucet", {"address": int(address), "amount": int(amount)})
        if status != 200 or (isinstance(out, dict) and "errorCode" in out):
            raise ConvexError(status, f"faucet failed (a 403 means this network has no faucet): {out}")
        return out
