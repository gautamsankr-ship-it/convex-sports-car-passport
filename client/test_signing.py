"""Check that our signing produces signatures Convex-style verifiers accept."""
import os
from nacl.signing import SigningKey, VerifyKey
from keys import generate_keypair


def test_sign_and_verify_roundtrip():
    seed, pub = generate_keypair()
    key = SigningKey(bytes.fromhex(seed))
    assert key.verify_key.encode().hex() == pub
    digest = os.urandom(32)
    sig = key.sign(digest).signature
    VerifyKey(bytes.fromhex(pub)).verify(digest, sig)  # raises if invalid
    assert len(sig) == 64 and len(seed) == 64 and len(pub) == 64


def test_env_roundtrip(tmp_path):
    import keys
    p = str(tmp_path / ".env")
    keys.save_env({"MAKER_SEED": "ab", "MAKER_ADDRESS": "5"}, p)
    assert keys.load_env(p) == {"MAKER_SEED": "ab", "MAKER_ADDRESS": "5"}
