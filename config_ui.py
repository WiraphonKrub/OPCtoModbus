from pathlib import Path
import yaml
import ipaddress
from flask import Flask, render_template, request, redirect, url_for, flash

APP_DIR = Path(__file__).parent
CONFIG_FILE = APP_DIR / "config.yaml"

app = Flask(__name__)
app.secret_key = "change-this-secret-in-prod"


def load_config():
    if CONFIG_FILE.exists():
        return yaml.safe_load(CONFIG_FILE.read_text()) or {}
    return {}


def save_config(cfg):
    CONFIG_FILE.write_text(yaml.safe_dump(cfg))


def valid_ip(ip):
    try:
        ipaddress.ip_address(ip)
        return True
    except Exception:
        return False


@app.route("/", methods=["GET", "POST"])
def config():
    cfg = load_config()
    if request.method == "POST":
        # primary fields requested: IP, Port, OPC Type, Slave ID, opc_endpoint
        source_ip = request.form.get("source_ip", "").strip()
        port = request.form.get("port", "").strip()
        connection = request.form.get("connection", "OPC UA")
        slave = request.form.get("slave", "").strip()
        opc_endpoint = request.form.get("opc_endpoint", "").strip()

        # optional destination IP (kept for compatibility)
        dest_ip = request.form.get("dest_ip", "").strip()
        enforce = request.form.get("enforce_same_ip") == "on"

        # validation
        errors = []
        if not valid_ip(source_ip):
            errors.append("IP ต้นทางไม่ถูกต้อง")
        if not port.isdigit():
            errors.append("Port ต้องเป็นตัวเลข")
        if not slave.isdigit():
            errors.append("SLAVE ต้องเป็นตัวเลข")
        if dest_ip and not valid_ip(dest_ip):
            errors.append("IP ปลายทางไม่ถูกต้อง")
        if enforce and dest_ip and source_ip != dest_ip:
            errors.append("บังคับให้ IP ปลายทางต้องเท่ากับ IP ต้นทาง แต่ทั้งสองไม่ตรงกัน")
        # opc_endpoint optional; if provided, basic check (contains ':' for scheme or host:port)
        if opc_endpoint and ":" not in opc_endpoint:
            errors.append("OPC Endpoint ไม่ถูกต้อง (ตัวอย่าง: opc.tcp://192.168.1.10:4840)")

        if errors:
            for e in errors:
                flash(e, "error")
            cfg.update({
                "source_ip": source_ip,
                "port": port,
                "connection": connection,
                "slave": slave,
                "opc_endpoint": opc_endpoint,
                "dest_ip": dest_ip,
                "enforce_same_ip": enforce,
            })
            return render_template("config.html", cfg=cfg)

        cfg = {
            "source_ip": source_ip,
            "port": int(port),
            "connection": connection,
            "slave": int(slave),
            "opc_endpoint": opc_endpoint or None,
            "dest_ip": dest_ip or None,
            "enforce_same_ip": enforce,
        }
        save_config(cfg)
        flash("Saved config", "success")
        return redirect(url_for("config"))

    return render_template("config.html", cfg=cfg)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)