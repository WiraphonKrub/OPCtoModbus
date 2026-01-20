# licensing.py
import base64
import json
import time
from dataclasses import dataclass
from typing import Optional, Tuple

import keyring
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from device_id import get_machine_id

APP_ID = "OPCModbusGateway"
TRIAL_DAYS = 30
TRIAL_EXTEND_DAYS = 30  # ต่ออายุได้อีก 30 วัน 1 ครั้ง
ROLLBACK_TOLERANCE_SEC = 300

# ใส่ public key raw base64 จาก license_issuer.py --gen-keys
PUBLIC_KEY_B64 = "REPLACE_WITH_YOUR_PUBLIC_KEY_BASE64"

# Keyring keys
K_TRIAL_FIRST = "trial_first_seen"
K_TRIAL_LAST = "trial_last_seen"
K_TRIAL_EXTENDED = "trial_extended_once"  # "1" if used
K_LICENSE_KEY = "license_key"
K_ACTIVATION_TOKEN = "activation_token"   # optional online activation


@dataclass
class LicenseStatus:
    ok: bool
    mode: str  # "trial" | "perpetual" | "site" | "expired"
    message: str
    days_left: int = 0
    max_plcs: Optional[int] = None  # None = unlimited
    device_locked: bool = False


def _utc_now() -> int:
    return int(time.time())


def _kr_get(key: str) -> Optional[str]:
    return keyring.get_password(APP_ID, key)


def _kr_set(key: str, value: str) -> None:
    keyring.set_password(APP_ID, key, value)


def _kr_del(key: str) -> None:
    try:
        keyring.delete_password(APP_ID, key)
    except Exception:
        pass


def set_license_key(license_str: str) -> None:
    _kr_set(K_LICENSE_KEY, license_str.strip())


def get_license_key() -> Optional[str]:
    v = _kr_get(K_LICENSE_KEY)
    return v.strip() if v else None


def clear_license_key() -> None:
    _kr_del(K_LICENSE_KEY)


def verify_license_signed(license_str: str) -> Tuple[bool, str, Optional[dict]]:
    """
    return (ok, msg, payload_dict)
    format: b64url(payload).b64url(signature)
    """
    try:
        parts = license_str.strip().split(".")
        if len(parts) != 2:
            return False, "Invalid license format.", None

        payload_b64, sig_b64 = parts

        pad1 = "=" * ((4 - len(payload_b64) % 4) % 4)
        pad2 = "=" * ((4 - len(sig_b64) % 4) % 4)

        payload = base64.urlsafe_b64decode(payload_b64 + pad1)
        sig = base64.urlsafe_b64decode(sig_b64 + pad2)

        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY_B64))
        pub.verify(sig, payload)

        data = json.loads(payload.decode("utf-8"))

        # expiry check (if present)
        exp = data.get("expires_at")
        if exp is not None and _utc_now() > int(exp):
            return False, "License expired.", None

        # device lock (if present)
        dev = data.get("device_id")
        if dev:
            my = get_machine_id()
            if dev != my:
                return False, f"License locked to another machine. This machine_id={my}", None

        return True, "License valid.", data

    except Exception as e:
        return False, f"License verify failed: {e}", None


def _ensure_trial_initialized():
    if _kr_get(K_TRIAL_FIRST) is None:
        now = str(_utc_now())
        _kr_set(K_TRIAL_FIRST, now)
        _kr_set(K_TRIAL_LAST, now)
        _kr_set(K_TRIAL_EXTENDED, "0")


def _trial_status() -> Tuple[bool, int, str]:
    _ensure_trial_initialized()

    first = int(_kr_get(K_TRIAL_FIRST) or "0")
    last = int(_kr_get(K_TRIAL_LAST) or "0")
    extended = (_kr_get(K_TRIAL_EXTENDED) or "0") == "1"
    now = _utc_now()

    if last and now + ROLLBACK_TOLERANCE_SEC < last:
        return False, 0, "System clock appears to have been set back. Trial is invalid."

    # update last seen
    _kr_set(K_TRIAL_LAST, str(now))

    total_days = TRIAL_DAYS + (TRIAL_EXTEND_DAYS if extended else 0)
    elapsed_days = (now - first) // 86400
    days_left = max(0, total_days - int(elapsed_days))

    if days_left <= 0:
        if not extended:
            return False, 0, "Trial expired. You can extend once using a Trial Extension code."
        return False, 0, "Trial expired."
    return True, days_left, f"Trial active: {days_left} day(s) left."


def apply_trial_extension(extension_key: str) -> Tuple[bool, str]:
    """
    Accepts a signed license with license_type="trial_extend".
    Can be applied only once.
    """
    _ensure_trial_initialized()
    if (_kr_get(K_TRIAL_EXTENDED) or "0") == "1":
        return False, "Trial extension already used."

    ok, msg, payload = verify_license_signed(extension_key)
    if not ok:
        return False, msg

    if payload.get("license_type") != "trial_extend":
        return False, "This code is not a trial extension."

    # (Optional) lock extension to device_id too (payload.device_id)
    _kr_set(K_TRIAL_EXTENDED, "1")
    return True, "Trial extended successfully."


def check_startup_license() -> LicenseStatus:
    """
    Priority:
    1) valid license (perpetual/site) -> ok
    2) trial ok -> ok
    3) expired -> not ok
    """
    lic = get_license_key()
    if lic:
        ok, msg, payload = verify_license_signed(lic)
        if ok and payload:
            lt = payload.get("license_type", "perpetual")
            max_plcs = payload.get("max_plcs", None)
            dev_locked = bool(payload.get("device_id"))

            if lt == "site":
                return LicenseStatus(True, "site", "✅ Site license active (Unlimited PLC).", days_left=9999, max_plcs=None, device_locked=dev_locked)

            # perpetual default
            return LicenseStatus(True, "perpetual", "✅ Licensed (Perpetual).", days_left=9999, max_plcs=max_plcs, device_locked=dev_locked)

    ok, days_left, msg = _trial_status()
    if ok:
        return LicenseStatus(True, "trial", msg, days_left=days_left, max_plcs=None, device_locked=False)

    return LicenseStatus(False, "expired", msg, days_left=0, max_plcs=None, device_locked=False)


def get_machine_id_text() -> str:
    return get_machine_id()
