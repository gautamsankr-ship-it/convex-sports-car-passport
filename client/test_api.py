"""API tests with a fake factory, so no running network is needed."""
from fastapi.testclient import TestClient
from api import create_app
from test_translate import PASSPORT


class Fake:
    def edition_status(self):
        return {'paused': False, 'edition-size': 20, 'model': 'Sports car', 'remaining': 19, 'showpiece': False, 'sold': 1}

    def quote(self, options):
        return {'price': 1050, 'deposit': 128, 'vat': 210, 'delivery': 20, 'total': 1280}

    def passport(self, serial):
        return PASSPORT if serial == 1 else None

    def registry(self):
        return {"1": PASSPORT}

    def efficiency(self, serial):
        return {'avg-mpg': 32.5, 'total-miles': 650, 'total-fuel': 20}


client = TestClient(create_app(Fake(), {133: "Jimmy"}))


def test_edition_and_quote():
    assert "1 of 20" in client.get("/edition").json()["text"]
    assert client.get("/quote?options=paint").json()["data"]["total"] == 1280


def test_car_and_listing():
    r = client.get("/cars/1").json()
    assert "Jimmy (#133)" in r["text"] and r["road_legal"] is False
    assert client.get("/cars").json()[0]["chassis"] == "CH-1001"


def test_missing_car_and_compliance():
    assert client.get("/cars/99").status_code == 404
    assert client.get("/cars/1/compliance").json()["status"]["MOT"] == "MISSING"
    assert client.get("/cars/1/efficiency").json()["avg-mpg"] == 32.5


class FakeActions(Fake):
    def __init__(self):
        self.calls = []

    def addr(self, role):
        return {"MAKER": 134, "ROB": 135, "JIMMY": 137}[role]

    def offer_nft(self, role, serial):
        self.calls.append(("offer", role, serial))

    def list_car(self, role, serial, price):
        from convex_rest import ConvexError
        if role == "ROB":
            raise ConvexError("STATE", "Resale lock-in has not ended")
        self.calls.append(("list", role, serial, price))

    def set_status(self, serial, status):
        self.calls.append(("status", serial, status))


def test_demo_routes_are_off_by_default():
    assert client.get("/demo/roles").status_code == 404
    assert client.post("/demo/maker/withdraw").status_code in (404, 405)


def test_demo_routes_when_enabled():
    fake = FakeActions()
    c = TestClient(create_app(fake, {135: "Rob"}, demo=True))
    assert [r["role"] for r in c.get("/demo/roles").json()] == ["MAKER", "ROB", "JIMMY"]
    assert c.post("/demo/maker/status", json={"serial": 1, "status": "READY"}).status_code == 200
    assert c.post("/demo/maker/status", json={"serial": 1, "status": "DELIVERED"}).status_code == 400
    assert c.post("/demo/owner/list", json={"role": "JIMMY", "serial": 1, "price": 2000}).status_code == 200
    r = c.post("/demo/owner/list", json={"role": "ROB", "serial": 1, "price": 2000})
    assert r.status_code == 400 and "lock-in" in r.json()["detail"]
    assert c.post("/demo/owner/list", json={"role": "MAKER", "serial": 1, "price": 5}).status_code == 400
    assert ("list", "JIMMY", 1, 2000) in fake.calls


def test_hosted_settings_come_from_environment_without_seeds(monkeypatch):
    import keys
    monkeypatch.setenv("FACTORY_ADDRESS", "144")
    monkeypatch.setenv("CONVEX_API", "https://example.test/api")
    monkeypatch.setenv("MAKER_ADDRESS", "138")
    monkeypatch.setenv("MAKER_SEED", "should-never-be-read")
    env = keys.load_env("no-such-file.env")
    assert env["FACTORY_ADDRESS"] == "144" and env["MAKER_ADDRESS"] == "138"
    assert env["CONVEX_API"] == "https://example.test/api"
    assert "MAKER_SEED" not in env


def test_allowed_origins_from_environment(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://demo.example.com/")
    client = TestClient(create_app(Fake()))
    r = client.options("/edition", headers={"Origin": "https://demo.example.com",
                                            "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "https://demo.example.com"
