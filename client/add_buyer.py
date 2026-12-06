"""Add an extra demo buyer (for example Harry) to a public test network.

Usage (PowerShell, from the client folder):
    $env:CONVEX_NETWORK="testnet"
    python add_buyer.py HARRY
Creates keys, opens and funds the account over REST, and the maker approves the buyer.
Keys go into .env.testnet (git-ignored). Safe to run again.
"""
import sys
from convex_rest import ConvexClient, ConvexError
from keys import NETWORK, EXTRA_BUYERS, generate_keypair, load_env, save_env

if NETWORK == "local":
    sys.exit('Set the network first:  $env:CONVEX_NETWORK="testnet"')
role = (sys.argv[1] if len(sys.argv) > 1 else "").upper()
if role not in EXTRA_BUYERS:
    sys.exit(f"Give one of: {', '.join(EXTRA_BUYERS)}")

env = load_env()
if "MAKER_SEED" not in env:
    sys.exit("No keys yet. Run the testnet setup first (make_keys.py, testnet_setup.py).")
if f"{role}_SEED" not in env:
    env[f"{role}_SEED"], env[f"{role}_PUBLIC"] = generate_keypair()
    save_env(env)
    print(f"{role}: keys created")
client = ConvexClient()
if not env.get(f"{role}_ADDRESS"):
    env[f"{role}_ADDRESS"] = str(client.create_account(env[f"{role}_PUBLIC"]))
    save_env(env)
    print(f"{role}: created account #{env[f'{role}_ADDRESS']}")
try:
    client.faucet(int(env[f"{role}_ADDRESS"]), 100_000_000)
    print(f"{role}: funded")
except ConvexError as e:
    sys.exit(f"Could not fund {role}: {e}")

from actions import Actions  # imported late so it reads the updated env file
Actions().allow_buyer(role)
print(f"{role}: approved by the maker. Account #{env[f'{role}_ADDRESS']} is ready.")
print("Remember to add HARRY_ADDRESS to the Render API settings so the dashboard shows the name.")
