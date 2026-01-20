import os
import sys
import shutil
from pathlib import Path

APP_NAME = "OPCModbusGateway"

def resource_path(rel: str) -> Path:
    """
    Path ของไฟล์ที่ bundle มากับ app (read-only ตอนเป็น .app)
    """
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / rel

def app_data_dir() -> Path:
    """
    Path ที่เขียนได้บน macOS: ~/Library/Application Support/<APP_NAME>
    """
    return Path.home() / "Library" / "Application Support" / APP_NAME

def ensure_writable_file(filename: str) -> Path:
    """
    คืน path ที่เขียนได้เสมอ:
    - ถ้าไฟล์ยังไม่มีใน app data dir → copy จาก bundle (ถ้ามี) หรือสร้างใหม่
    """
    dst_dir = app_data_dir()
    dst_dir.mkdir(parents=True, exist_ok=True)

    dst = dst_dir / filename
    if dst.exists():
        return dst

    src = resource_path(filename)
    if src.exists():
        shutil.copy2(src, dst)
    else:
        # ถ้าไม่มี default ใน bundle ก็สร้างไฟล์เปล่าไว้
        dst.write_text("", encoding="utf-8")

    return dst
