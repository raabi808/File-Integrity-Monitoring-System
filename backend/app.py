"""Flask web app for the File Integrity Monitoring System."""
import os
from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename
import fim_core as fim

app = Flask(__name__, template_folder=os.path.join(fim.BASE, "templates"),
            static_folder=os.path.join(fim.BASE, "static"))


def safe_path(name):
    name = secure_filename(name or "")
    if not name or name.startswith("."):
        raise ValueError("Invalid file name")
    return name, os.path.join(fim.MONITOR_DIR, name)


@app.errorhandler(Exception)
def on_error(e):
    code = getattr(e, "code", 500)
    return jsonify(error=str(e)), code if isinstance(code, int) else 500


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state")
def state():
    q = fim.run
    return jsonify(
        monitoring=fim.monitor.running, folder=fim.MONITOR_DIR, stats=fim.stats(),
        files=[dict(r) for r in q("SELECT * FROM files ORDER BY name", fetch="all")],
        events=[dict(r) for r in q("SELECT * FROM events ORDER BY id DESC LIMIT 60", fetch="all")],
        alerts=[dict(r) for r in q("SELECT * FROM alerts ORDER BY id DESC LIMIT 40", fetch="all")])


@app.post("/api/monitor/<action>")
def monitor_ctl(action):
    if action == "start":
        fim.monitor.start()
    elif action == "stop":
        fim.monitor.stop()
    else:
        return jsonify(error="Unknown action"), 400
    return jsonify(ok=True, monitoring=fim.monitor.running)


@app.post("/api/scan")
def scan_now():
    fim.scan(manual=True)
    return jsonify(ok=True)


@app.post("/api/baseline")
def baseline():
    name = (request.get_json(silent=True) or {}).get("name")
    return jsonify(ok=True, updated=fim.accept_baseline(name))


@app.post("/api/alerts/clear")
def clear_alerts():
    fim.run("UPDATE alerts SET acknowledged=1")
    return jsonify(ok=True)


@app.post("/api/files")
def create_file():
    d = request.get_json(silent=True) or {}
    name, path = safe_path(d.get("name"))
    if os.path.exists(path):
        return jsonify(error="File already exists"), 409
    with open(path, "w", encoding="utf-8") as f:
        f.write(d.get("content", ""))
    if not fim.monitor.running:
        pass  # detected on next scan/start
    return jsonify(ok=True, name=name)


@app.get("/api/files/<path:name>")
def read_file(name):
    _, path = safe_path(name)
    if not os.path.isfile(path):
        return jsonify(error="File not found"), 404
    with open(path, encoding="utf-8", errors="replace") as f:
        return jsonify(name=name, content=f.read())


@app.put("/api/files/<path:name>")
def edit_file(name):
    _, path = safe_path(name)
    if not os.path.isfile(path):
        return jsonify(error="File not found"), 404
    with open(path, "w", encoding="utf-8") as f:
        f.write((request.get_json(silent=True) or {}).get("content", ""))
    return jsonify(ok=True)


@app.delete("/api/files/<path:name>")
def delete_file(name):
    _, path = safe_path(name)
    if os.path.isfile(path):
        os.remove(path)
    else:  # already deleted on disk -> remove its record
        fim.forget_deleted(name)
    return jsonify(ok=True)


if __name__ == "__main__":
    fim.init_db()
    fim.monitor.start()
    print(f"\n[+] FIM running. Monitoring: {fim.MONITOR_DIR}\n[+] Open http://127.0.0.1:5000\n")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
