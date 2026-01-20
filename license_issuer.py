# license_issuer.py
import argparse
import base64
import json
import time
from pathlib import Path
from typing import Optional

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey, Ed25519PublicKey
)
from cryptography.hazmat.primitives import serialization

KEY_DIR = Path("license_keys")
KEY_DIR.mkdir(exist_ok=True)

PRIV_PATH = KEY_DIR / "ed25519_private.pem"
PUB_PATH  = KEY_DIR / "ed25519_public.pem"

def b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")

def b64u_decode(s: str) -> bytes:
    pad = "=" * ((4 - len(s) % 4) % 4)
    return base64.urlsafe_b64decode(s + pad)

def generate_keys():
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()

    PRIV_PATH.write_bytes(priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ))
    PUB_PATH.write_bytes(pub.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ))

    # export public key raw base64 for client embedding
    pub_raw = pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )
    print("✅ Keys generated.")
    print("Public key (RAW base64) => put into licensing.py PUBLIC_KEY_B64:")
    print(base64.b64encode(pub_raw).decode("utf-8"))

def load_private() -> Ed25519PrivateKey:
    pem = PRIV_PATH.read_bytes()
    return serialization.load_pem_private_key(pem, password=None)

def issue_license(
    customer: str,
    license_type: str,
    device_id: Optional[str],
    max_plcs: Optional[int],
    expires_at: Optional[int],
    note: Optional[str],
) -> str:
    priv = load_private()
    payload = {
        "v": 1,
        "issued_at": int(time.time()),
        "license_type": license_type,  # "perpetual" | "site" | "trial_extend"
        "customer": customer,
        "device_id": device_id,        # None = not locked
        "max_plcs": max_plcs,          # None = unlimited
        "expires_at": expires_at,      # None = no expiry (perpetual/site)
        "note": note or "",
    }
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    sig = priv.sign(payload_bytes)
    return f"{b64u(payload_bytes)}.{b64u(sig)}"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen-keys", action="store_true")
    ap.add_argument("--customer", default="Customer")
    ap.add_argument("--type", default="perpetual", choices=["perpetual", "site", "trial_extend"])
    ap.add_argument("--device-id", default=None, help="lock to machine id (optional)")
    ap.add_argument("--max-plcs", default=None, help="e.g. 5, or 'unlimited'")
    ap.add_argument("--expires-days", type=int, default=None, help="expiry in N days (optional)")
    ap.add_argument("--note", default="")
    args = ap.parse_args()

    if args.gen_keys:
        generate_keys()
        return

    if not PRIV_PATH.exists():
        raise SystemExit("❌ Private key not found. Run: python license_issuer.py --gen-keys")

    max_plcs = None
    if args.max_plcs and args.max_plcs.lower() != "unlimited":
        max_plcs = int(args.max_plcs)

    expires_at = None
    if args.expires_days is not None:
        expires_at = int(time.time()) + args.expires_days * 86400

    key = issue_license(
        customer=args.customer,
        license_type=args.type,
        device_id=args.device_id,
        max_plcs=max_plcs,
        expires_at=expires_at,
        note=args.note,
    )
    print("\n====== LICENSE KEY ======")
    print(key)
    print("=========================\n")

if __name__ == "__main__":
    main()
