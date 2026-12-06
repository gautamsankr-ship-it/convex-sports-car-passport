# Limited-Edition Sports Car Factory with a Digital Car Passport

A smart contract on the [Convex](https://github.com/Convex-Dev/convex) blockchain for a manufacturer that sells a numbered, limited edition of sports cars. Each delivered car is an NFT, and a **digital passport** records its specification, build progress, service history, mileage, fuel efficiency, MOT / road tax / insurance status, owner history and end of life.

Built and tested on Convex 0.8.x on a local network, and deployed to the public Convex test network. **Educational demo: not audited, not for real money.**

> **Live dashboard (read-only):** [car-passport.onrender.com](https://car-passport.onrender.com) shows the real car passport read from the test network, with PDF, Excel and CSV downloads. It runs on free hosting, so **the first load can take a minute or two to wake up**. The Owner and Manufacturer tabs are switched off there because they sign with demo keys that only run on your own computer.
>
> **Try it live (no install):** the contract is deployed on the public Convex test network as account **#144**. Browse it in the [test network explorer](https://mikera1337-convex-testnet.hf.space/explorer) (Accounts section).
> *Note for reviewers: the test network is run by the Convex community on a free host, and the dashboard is on free hosting too. Either can be slow to wake up, may sleep, and the test network may be reset at any time. If the link is unavailable, the notebooks and screenshots in this repository show the same results.*

## What it does

- **Edition limit:** 20 numbered cars plus a No. 0 showpiece, enforced by the contract (tested up to 100).
- **Pricing:** base price plus options, VAT and delivery. A deposit is paid at order and the balance at delivery.
- **Build stages:** ordered, in build, inspected, ready, delivered. Forward only, owner only.
- **Roles:** approved buyers, workshops, connected-car devices and certificate attesters, each limited to its own actions.
- **Passport:** service log, odometer (a reading can never go down), fuel efficiency, compliance certificates that expire by themselves.
- **Resale:** lock-in period, 5% royalty to the maker, allowlist of buyers, compliance reset for the new owner, owner history.
- **Safety:** cancellation with a fee before inspection, a pause switch, end-of-life burn, and no controller (nobody can change the deployed rules).
- **No personal data on-chain:** owners are addresses only.

## Screenshots

The public passport for car CH-1001, read straight from the Convex test network: price, owner, service history, fuel economy, owner history with the maker's royalty, and downloads in PDF, Excel and CSV.

![Public car passport for CH-1001](docs/screenshots/01-public-passport.png)

The Owner tab, here as Jimmy (#141): his cars, listing a car for sale (the contract refuses it during the 2-minute demo lock-in), and cars other owners have listed. A 5% royalty goes to the maker on each resale.

![Owner view](docs/screenshots/02-owner-view.png)

The Manufacturer tab: pause or resume the factory, collect income, and move cars through the build stages (only the maker can).

![Manufacturer view](docs/screenshots/03-manufacturer-view.png)

## Start here

Open `notebooks/convex_sports_car_factory_passport.ipynb`. It explains the concepts in plain words, shows how to install Convex for free, and walks through every transaction in tables (scenario, code, output, explanation).

## Repository layout

| Path | Contents |
|---|---|
| `contracts/factory.cvx` | The complete factory contract (Convex Lisp) |
| `notebooks/` | Notebook 1 (REPL walkthrough) and notebook 2 (the same car driven from Python) |
| `client/` | Python client over Convex REST: reads, signed writes, plain-English layer, read-only API, device simulator |
| `frontend/` | React + TypeScript demo dashboard (public car page; owner and manufacturer views to come) |

## Python client (Phase 2)

Everything is in `client/` and uses only demo keys on a local test network.

| File | Purpose |
|---|---|
| `convex_rest.py` | REST calls: `query()` and signed `transact()` (Ed25519) |
| `factory.py`, `actions.py` | One function per contract function: reads and signed writes |
| `translate.py` | Turns raw data into plain English (e.g. insurance expired) |
| `scenario.py` | Runs a whole car life from Python and checks every rule |
| `api.py` | Read-only FastAPI service for a front end (`/cars/1`, `/edition`, ...) |
| `showcase.py` | Adds the showpiece (No. 0) and a second delivered car to a network that already ran `scenario.py` |
| `add_buyer.py` | Adds an extra demo buyer (Harry) to a test network: keys, funded account, maker approval |
| `showcase_resale.py` | Car No. 2 is resold, Jimmy to Rob and then Rob to Harry, so the cars have different owners |
| `export.py` | Downloads: a car passport or the whole edition as PDF, Excel or CSV |
| `device_sim.py` | Simulated connected-car device sending mileage and fuel |

Setup: `python make_keys.py`, paste the printed line into the Convex REPL as #12, `python set_addresses.py ...`, `python deploy_factory.py`, then `python scenario.py` or `python -m uvicorn api:app`. Run the tests with `python -m pytest`.

## Front end (Phase 3)

In `frontend/` (Node 18+): `npm install`, then `npm run dev` and open http://localhost:5173. It reads from the API, so start that first from `client/`: `python -m uvicorn api:app --port 8000`.

The Owner and Manufacturer tabs need demo writes, which are **off by default** (the public API only reads). In PowerShell: `$env:DEMO_WRITES="1"` before starting the API. They sign with throwaway demo keys on a local test network; a real product would use the user's own wallet.

## Live on the public Convex test network

The same contract is deployed on the public Convex **test network** (free test coins, no real value), so anyone can inspect it without installing anything.

| | |
|---|---|
| Factory contract | account **#144** |
| Demo accounts | maker #138, Rob #139, Kim #140, Jimmy #141, workshop #142, device #143 |
| Explorer | https://mikera1337-convex-testnet.hf.space/explorer (browse Accounts) |

The test network is run by the Convex community, runs an older Convex version than a local install, and may be restarted or reset, so the notebooks in this repository remain the permanent record of the results. To run the client against it yourself, generate your own keys:

```
$env:CONVEX_NETWORK="testnet"
python make_keys.py
python testnet_setup.py      # creates and funds accounts from the test faucet
python deploy_factory.py
python scenario.py
```

## Run it yourself

1. Install a JDK and download `convex.jar` from the [Convex releases](https://github.com/Convex-Dev/convex/releases).
2. `java -jar convex.jar local gui`, launch 3 peers, open the REPL.
3. Follow Section 2 and Part A of the notebook.

## Roadmap

| Phase | What | Status |
|---|---|---|
| 1 | Smart contract and REPL tests | Done |
| 2 | Python client over the Convex REST API: signed transactions, plain-English passports, read-only web API, simulated connected-car device | Done |
| 3 | Demo dashboard: public car page, downloads (PDF / Excel / CSV) and owner / manufacturer views (demo keys only). A read-only chat assistant is a possible future extension | Done |

## Limits and disclaimer

- **Educational demo, not legal, financial or vehicle-regulatory advice.** UK rules (MOT, road tax, insurance) are simplified into certificates with a valid-until time and are not checked against the real DVLA / insurer systems.
- The contract is not audited and is not for real money. Convex Coin stands in for pounds.
- Cost figures come from a local test network.
- The dashboard signs with throwaway demo keys held by a local API. A real product would let each user sign in their own wallet.

## Licence

MIT. See `LICENSE`.

Author: Gautam
