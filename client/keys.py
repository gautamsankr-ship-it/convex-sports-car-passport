"""Demo key handling for the local test network. Never use real keys here."""
import os
from nacl.signing import SigningKey

ROLES = ["MAKER", "ROB", "KIM", "JIMMY", "WORKSHOP", "DEVICE"]
EXTRA_BUYERS = ["HARRY"]  # optional extra demo buyers, added later with add_buyer.py

# Which network the scripts talk to. In PowerShell:  $env:CONVEX_NETWORK="testnet"
# local (default) uses .env and your laptop's peer; testnet uses .env.testnet and the public test network.
NETWORK = os.environ.get("CONVEX_NETWORK", "local").strip().lower()
LOCAL_API = "http://127.0.0.1:8080/api"
TESTNET_API = "https://mikera1337-convex-testnet.hf.space/api"
_HERE = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(_HERE, ".env" if NETWORK == "local" else f".env.{NETWORK}")


def generate_keypair():
    key = SigningKey.generate()
    return bytes(key).hex(), key.verify_key.encode().hex()


def load_env(path=ENV_PATH):
    out = {}
    if os.path.exists(path):
        with open(path, encoding="utf8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    out[k.strip()] = v.strip()
    # Hosted deployments have no .env file: take the PUBLIC settings from environment variables.
    # Seeds (private keys) are never read from the environment, so a hosted API cannot sign.
    for name in ["FACTORY_ADDRESS", "CONVEX_API"] + [f"{r}_ADDRESS" for r in ROLES + EXTRA_BUYERS]:
        if name not in out and os.environ.get(name):
            out[name] = os.environ[name].strip()
    return out


def save_env(values, path=ENV_PATH):
    lines = ["# Demo keys for the local test network only. Never commit this file."]
    lines += [f"{k}={v}" for k, v in values.items()]
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def default_api(env=None):
    """The REST address for the chosen network (CONVEX_API in the env file overrides it)."""
    env = load_env() if env is None else env
    return env.get("CONVEX_API") or (LOCAL_API if NETWORK == "local" else TESTNET_API)


def actor(role, env=None):
    """Return (address, seed_hex) for a role such as 'MAKER'."""
    env = env or load_env()
    return int(env[f"{role}_ADDRESS"]), env[f"{role}_SEED"]
