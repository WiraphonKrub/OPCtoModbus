import yaml
from app_paths import ensure_writable_file

def load_mapping():
    path = ensure_writable_file("mapping.yaml")
    if not path.exists() or path.read_text(encoding="utf-8").strip() == "":
        return {"tags": []}

    return yaml.safe_load(path.read_text(encoding="utf-8")) or {"tags": []}
