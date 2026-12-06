"""Create and fund the six demo accounts on a public network, over REST.

Usage (PowerShell, from the client folder):
    $env:CONVEX_NETWORK="testnet"
    python make_keys.py
    python testnet_setup.py
Safe to run again: accounts that already have an address are skipped.
Test coins have no real value. The maker gets two faucet payments so it can pay for deployment.
"""
import sys
from convex_rest import ConvexClient, ConvexError
from keys import NETWORK, ROLES, load_env, save_env

if NETWORK == "local":
    sys.exit('Set the network first:  $env:CONVEX_NETWORK="testnet"')
env = load_env()
if f"{ROLES[0]}_SEED" not in env:
    sys.exit("No keys yet. Run:  python make_keys.py")

client = ConvexClient()
print("Network:", NETWORK, "|", client.api)

for role in ROLES:
    if env.get(f"{role}_ADDRESS"):
        print(f"{role}: already has account #{env[f'{role}_ADDRESS']}")
        continue
    try:
        address = client.create_account(env[f"{role}_PUBLIC"])
    except ConvexError as e:
        sys.exit(f"Could not create the {role} account: {e}")
    env[f"{role}_ADDRESS"] = str(address)
    save_env(env)  # save after every account so a failure never loses one
    print(f"{role}: created account #{address}")

FAUCET = 100_000_000  # 0.1 coin in copper, the amount the docs give as plenty for testing
for role in ROLES:
    address = int(env[f"{role}_ADDRESS"])
    for _ in range(2 if role == "MAKER" else 1):
        try:
            client.faucet(address, FAUCET)
        except ConvexError as e:
            sys.exit(f"Could not fund {role} #{address}: {e}")
    print(f"{role}: funded")

print("Done. Next:  python deploy_factory.py")
