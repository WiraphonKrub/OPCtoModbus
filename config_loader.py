import yaml
import os

CONFIG_FILE = "config.yaml"


def load_config():
    """
    Load config.yaml
    ถ้าไม่มีไฟล์ → return default config กันโปรแกรมเด้ง
    """
    if not os.path.exists(CONFIG_FILE):
        return {
            "opc": {
                "type": "UA",
                "endpoint": ""
            },
            "plcs": {}
        }

    with open(CONFIG_FILE, "r") as f:
        return yaml.safe_load(f) or {}
