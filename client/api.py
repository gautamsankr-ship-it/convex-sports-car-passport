"""Read-only web API over the factory contract, for the Phase 3 front end.

Run:  python -m uvicorn api:app --port 8000
Docs: http://127.0.0.1:8000/docs
Writes are NOT exposed by default: the public API only reads the chain.
For the local demo dashboard only, start with DEMO_WRITES=1 to add /demo/... routes that
sign owner and manufacturer actions with the throwaway demo keys in .env (local test network).
"""
import os
import time

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from convex_rest import ConvexError
from export import FORMATS, car_sections, fleet_sections, render
from translate import (compliance_from_passport, describe_compliance, describe_edition,
                       describe_passport, describe_quote)


OWNER_ROLES = ("ROB", "JIMMY", "HARRY")
BUILD_STATUSES = ("IN-BUILD", "INSPECTED", "READY")


class StatusIn(BaseModel):
    serial: int
    status: str


class PauseIn(BaseModel):
    paused: bool


class ListIn(BaseModel):
    role: str
    serial: int
    price: int


class CarRoleIn(BaseModel):
    role: str
    serial: int


def role_names(env):
    labels = {"MAKER": "Alice (maker)", "ROB": "Rob", "KIM": "Kim (attester)",
              "JIMMY": "Jimmy", "HARRY": "Harry", "WORKSHOP": "Workshop", "DEVICE": "Device"}
    return {int(env[f"{r}_ADDRESS"]): n for r, n in labels.items() if f"{r}_ADDRESS" in env}


def create_app(factory, names=None, demo=False):
    app = FastAPI(title="Sports Car Factory API", version="0.1")
    origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
    # Hosted front end address(es), comma separated, e.g. ALLOWED_ORIGINS=https://my-site.onrender.com
    origins += [o.strip().rstrip("/") for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origins,
                       allow_methods=["GET", "POST"], allow_headers=["*"])
    names = names or {}

    def now_ms():
        return int(time.time() * 1000)

    def chain(fn, *args):
        try:
            return fn(*args)
        except ConvexError as e:
            raise HTTPException(status_code=502, detail=f"Chain error: {e}")
        except Exception as e:  # peer not running, timeout, bad JSON ...
            raise HTTPException(status_code=503, detail=f"Cannot reach the Convex peer: {e}")

    def car_or_404(serial):
        p = chain(factory.passport, serial)
        if p is None:
            raise HTTPException(status_code=404, detail="No such car")
        return p

    @app.get("/edition")
    def edition():
        e = chain(factory.edition_status)
        return {"data": e, "text": describe_edition(e)}

    @app.get("/quote")
    def quote(options: str = ""):
        opts = [o for o in options.split(",") if o]
        q = chain(factory.quote, opts)
        return {"data": q, "text": describe_quote(q)}

    @app.get("/cars")
    def cars():
        reg = chain(factory.registry) or {}
        items = reg.items() if isinstance(reg, dict) else enumerate(reg)
        out = []
        for k, p in items:
            if p is None:
                continue
            out.append({"serial": int(k), "chassis": p["chassis"], "status": p["status"],
                        "owner": p.get("owner"), "odometer": p.get("odometer"),
                        "listing": p.get("listing")})
        return sorted(out, key=lambda c: c["serial"])

    @app.get("/cars/{serial}")
    def car(serial: int):
        p = car_or_404(serial)
        status = compliance_from_passport(p, now_ms()) if p["status"] == "DELIVERED" else None
        return {"data": p, "text": describe_passport(p, names, now_ms()),
                "compliance": status,
                "road_legal": all(v == "VALID" for v in status.values()) if status else None}

    @app.get("/cars/{serial}/compliance")
    def compliance(serial: int):
        p = car_or_404(serial)
        status = compliance_from_passport(p, now_ms())
        return {"status": status, "text": describe_compliance(status, p.get("compliance")),
                "road_legal": all(v == "VALID" for v in status.values())}

    @app.get("/cars/{serial}/services")
    def services(serial: int):
        return car_or_404(serial).get("services") or []

    @app.get("/cars/{serial}/efficiency")
    def efficiency(serial: int):
        car_or_404(serial)
        return chain(factory.efficiency, serial)

    def download(fmt, title, sections, filename, note=""):
        if fmt not in FORMATS:
            raise HTTPException(status_code=400, detail="Format must be csv, xlsx or pdf")
        media, ext = FORMATS[fmt]
        body = render(fmt, title, sections, note)
        return Response(content=body, media_type=media,
                        headers={"Content-Disposition": f'attachment; filename="{filename}.{ext}"'})

    @app.get("/export/cars")
    def export_fleet(format: str = "csv"):
        e = chain(factory.edition_status)
        return download(format, "Sports car edition: all cars", fleet_sections(cars(), names),
                        "car-edition", describe_edition(e))

    @app.get("/export/cars/{serial}")
    def export_car(serial: int, format: str = "csv"):
        p = car_or_404(serial)
        return download(format, f"Digital car passport {p['chassis']}", car_sections(p, names, now_ms()),
                        f"{p['chassis']}-passport", "Educational demo on a local test network.")

    if demo:
        add_demo_routes(app, factory, names)
    return app


def add_demo_routes(app, factory, names):
    """Signed demo actions. The contract still enforces every rule: a wrong role is refused on-chain."""

    def tx(fn, *args):
        try:
            return fn(*args)
        except ConvexError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"Cannot reach the Convex peer: {e}")

    def check_role(role):
        if role not in OWNER_ROLES:
            raise HTTPException(status_code=400, detail="Unknown demo role")

    @app.get("/demo/roles")
    def roles():
        out = [{"role": "MAKER", "address": factory.addr("MAKER")}]
        for r in OWNER_ROLES:
            try:
                out.append({"role": r, "address": factory.addr(r)})
            except KeyError:  # an optional buyer such as HARRY that has not been created
                pass
        for o in out:
            o["name"] = names.get(o["address"], o["role"].title())
        return out

    @app.post("/demo/maker/status")
    def maker_status(body: StatusIn):
        if body.status not in BUILD_STATUSES:
            raise HTTPException(status_code=400, detail="Status must be IN-BUILD, INSPECTED or READY")
        tx(factory.set_status, body.serial, body.status)
        return {"ok": True}

    @app.post("/demo/maker/pause")
    def maker_pause(body: PauseIn):
        tx(factory.set_paused, body.paused)
        return {"ok": True}

    @app.post("/demo/maker/withdraw")
    def maker_withdraw():
        return {"ok": True, "withdrawn": tx(factory.withdraw)}

    @app.post("/demo/owner/list")
    def owner_list(body: ListIn):
        check_role(body.role)
        tx(factory.offer_nft, body.role, body.serial)
        tx(factory.list_car, body.role, body.serial, body.price)
        return {"ok": True}

    @app.post("/demo/owner/cancel-listing")
    def owner_cancel(body: CarRoleIn):
        check_role(body.role)
        tx(factory.cancel_listing, body.role, body.serial)
        return {"ok": True}

    @app.post("/demo/buyer/buy")
    def buyer_buy(body: CarRoleIn):
        check_role(body.role)
        p = tx(factory.passport, body.serial)
        listing = (p or {}).get("listing")
        if not listing:
            raise HTTPException(status_code=400, detail="STATE: The car is not for sale")
        tx(factory.buy_resale, body.role, body.serial, listing["price"])
        return {"ok": True}


def build_default_app():
    from actions import Actions
    from keys import load_env
    env = load_env()
    return create_app(Actions(), role_names(env), demo=os.environ.get("DEMO_WRITES") == "1")


try:
    app = build_default_app()
except Exception:  # lets the module import in tests without a .env
    app = None
