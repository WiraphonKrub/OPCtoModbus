# activation_server.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import time
import base64
import json

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

# ใช้ private key คนละอันกับ issuer ก็ได้ (แนะนำแยก)
PRIV_PEM_PATH = "license_keys/ed25519_private.pem"

app = FastAPI()

class ActivateReq(BaseModel):
    license_key: str
    machine_id: str

def b64u(b: bytes) -> str:
    import base64
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

def load_priv():
    pem = open(PRIV_PEM_PATH, "rb").read()
    return serialization.load_pem_private_key(pem, password=None)

@app.post("/activate")
def activate(req: ActivateReq):
    # TODO: verify license_key จริง ๆ (ใช้ public key verify)
    # TODO: เช็ค policy เช่น max activation count
    # ตัวอย่างนี้ "อนุมัติ" แล้วออก token อายุ 30 วัน
    priv: Ed25519PrivateKey = load_priv()
    payload = {
        "v": 1,
        "machine_id": req.machine_id,
        "issued_at": int(time.time()),
        "expires_at": int(time.time()) + 30 * 86400,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    sig = priv.sign(payload_bytes)
    token = f"{b64u(payload_bytes)}.{b64u(sig)}"
    return {"activation_token": token}
