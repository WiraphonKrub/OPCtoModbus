# device_id.py
import hashlib
import os
import platform
import uuid

APP_SALT = "OPCModbusGateway::v1"  # เปลี่ยนได้ (แต่เปลี่ยนแล้วเครื่องเดิมจะ ID เปลี่ยน)

def get_machine_id() -> str:
    """
    Machine ID แบบไม่โชว์ข้อมูลดิบ:
    - ใช้ uuid.getnode() (MAC addr) + platform info + salt
    - hash ออกมาเป็น string คงที่
    """
    node = uuid.getnode()  # 48-bit MAC-ish
    info = f"{platform.system()}|{platform.release()}|{platform.machine()}|{node}|{APP_SALT}"
    digest = hashlib.sha256(info.encode("utf-8")).hexdigest()
    # ทำให้สั้นลงหน่อย
    return digest[:24]
