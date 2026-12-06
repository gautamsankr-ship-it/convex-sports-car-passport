"""Create demo keys for the six demo accounts and print the REPL line that opens them.

Usage:  python make_keys.py
Then paste the printed line into the Convex REPL as account #12 (Transact mode).
"""
import os
import sys
from keys import NETWORK, ROLES, ENV_PATH, default_api, generate_keypair, save_env

if os.path.exists(ENV_PATH) and "--force" not in sys.argv:
    sys.exit(f"{ENV_PATH} already exists. Use --force to replace it (this discards the old keys).")

values, pubs = {}, []
for role in ROLES:
    seed, pub = generate_keypair()
    values[f"{role}_SEED"] = seed
    values[f"{role}_PUBLIC"] = pub
    pubs.append("0x" + pub)
if NETWORK != "local":
    values["CONVEX_API"] = default_api({})
save_env(values)

print(f"Keys saved to {os.path.basename(ENV_PATH)} (git-ignored). Roles, in order:", ", ".join(ROLES))
if NETWORK != "local":
    print()
    print("Next:  python testnet_setup.py   (creates and funds the six accounts on the public network)")
    sys.exit(0)
print()
print("Paste this into the Convex REPL as #12 (Transact). It creates and funds six accounts:")
print()
print("(map (fn [k] (let [a (create-account k)] (transfer a 100000000) a)) [" + " ".join(pubs) + "])")
print()
print("Then run:  python set_addresses.py <the six numbers it returns, in order>")
