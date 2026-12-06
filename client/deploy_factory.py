"""Deploy a fresh factory from Python, signing as the MAKER demo account.

Usage:  python deploy_factory.py
It sends the contract source from ../contracts/factory.cvx, then deploys it,
and saves the new factory address to .env as FACTORY_ADDRESS.
"""
import os
from convex_rest import ConvexClient, ConvexError
from keys import ENV_PATH, actor, load_env, save_env

CONFIG = ('{:model "Sports car" :edition-size 20 :showpiece 0 :base-price 1000 :vat-pct 20 '
          ':delivery-fee 20 :deposit-pct 10 :lock-months 12 :lock-ms 120000 :royalty-pct 5 '
          ':warranty-years 3 :included-services 3 :options {:paint 50 :carbon-trim 80}}')

here = os.path.dirname(os.path.abspath(__file__))
contract = os.path.join(here, "..", "contracts", "factory.cvx")
with open(contract, encoding="utf8") as f:
    source = f.read()

client = ConvexClient()
maker, seed = actor("MAKER")
print(f"Signing as MAKER #{maker}")

steps = [
    ("define the factory function", source),
    ("store the configuration", f"(def cfg {CONFIG})"),
    ("deploy the factory", "(def factory (deploy (sports-car-factory cfg)))"),
    ("read the factory address", "factory"),
]
result = None
for label, src in steps:
    try:
        result = client.transact(maker, src, seed)
    except ConvexError as e:
        raise SystemExit(f"Failed to {label}: {e}")
    print(f"OK: {label}")
    print("   ", str(result)[:300])

address = result.get("value")
print("Factory address:", address)
env = load_env()
env["FACTORY_ADDRESS"] = str(address).lstrip("#")
save_env(env)
print(f"Saved FACTORY_ADDRESS to {os.path.basename(ENV_PATH)}")
