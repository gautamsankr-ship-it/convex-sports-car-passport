# Python client for the sports-car factory

Talks to a local Convex peer over REST. Demo keys and a local test network only; never use real keys.

## Setup (once per network)
1. `python -m pip install -r requirements.txt`
2. `python make_keys.py` creates six demo keys in `.env` and prints one line.
3. Paste that line into the Convex REPL as #12 (Transact). It returns six account numbers.
4. `python set_addresses.py <the six numbers>` (plain numbers, no `#`).
5. `python deploy_factory.py` deploys a fresh factory as the maker and saves its address.

## Use
| Command | What it does |
|---|---|
| `python scenario.py` | Runs a whole car life (order, build, delivery, service, compliance, resale) and checks every rule |
| `python show_car.py <factory> <serial>` | Prints one passport in plain English |
| `python device_sim.py 1 5 3` | Simulated device: 5 mileage and fuel readings, 3 s apart |
| `python -m uvicorn api:app --port 8000` | Read-only API; open `http://127.0.0.1:8000/docs` |
| `python -m pytest` | Unit tests (no network needed) |

## Notes
- Closing Convex Desktop wipes the local network. Repeat the setup afterwards (use `python make_keys.py --force`).
- The peer requires `Content-Type: application/json`; the client sets it.
- `.env` holds private keys and is git-ignored.
