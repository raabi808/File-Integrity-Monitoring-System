"""FIM core: SHA-256 hashing, SQLite storage, change detection, watchdog monitor."""
import hashlib, os, sqlite3, threading, time
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONITOR_DIR = os.path.join(BASE, "monitored_files")
DB_PATH = os.path.join(BASE, "database", "fim.db")
os.makedirs(MONITOR_DIR, exist_ok=True)
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
LOCK = threading.RLock()


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def run(sql, args=(), fetch=None):
    """Run one SQL statement on a fresh connection (thread-safe)."""
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        cur = c.execute(sql, args)
        c.commit()
        if fetch == "one":
            return cur.fetchone()
        if fetch == "all":
            return cur.fetchall()
        return cur.lastrowid
    finally:
        c.close()


def init_db():
    run("""CREATE TABLE IF NOT EXISTS files(
        name TEXT PRIMARY KEY, path TEXT, size INTEGER,
        baseline_hash TEXT, current_hash TEXT,
        status TEXT, last_checked TEXT)""")
    run("""CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, event_type TEXT,
        file_name TEXT, old_hash TEXT, new_hash TEXT, details TEXT)""")
    run("""CREATE TABLE IF NOT EXISTS alerts(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, severity TEXT,
        title TEXT, message TEXT, file_name TEXT,
        old_hash TEXT, new_hash TEXT, acknowledged INTEGER DEFAULT 0)""")


def sha256_file(path):
    for _ in range(5):  # retry: file may still be written by an editor
        try:
            h = hashlib.sha256()
            with open(path, "rb") as f:
                for block in iter(lambda: f.read(65536), b""):
                    h.update(block)
            return h.hexdigest()
        except (PermissionError, FileNotFoundError):
            time.sleep(0.1)
    return None


def ignored(name):
    base = os.path.basename(name)
    return base.startswith(".") or base.endswith(("~", ".swp", ".swx", ".tmp"))


def log_event(etype, name, old=None, new=None, details=""):
    run("INSERT INTO events(ts,event_type,file_name,old_hash,new_hash,details) VALUES(?,?,?,?,?,?)",
        (now(), etype, name, old, new, details))


def raise_alert(severity, title, message, name, old=None, new=None):
    run("INSERT INTO alerts(ts,severity,title,message,file_name,old_hash,new_hash) VALUES(?,?,?,?,?,?,?)",
        (now(), severity, title, message, name, old, new))


def rel_name(abspath):
    return os.path.relpath(abspath, MONITOR_DIR).replace(os.sep, "/")


def process_path(abspath):
    """Compare ONE file on disk with its record in the database."""
    name = rel_name(abspath)
    if ignored(name):
        return
    with LOCK:
        row = run("SELECT * FROM files WHERE name=?", (name,), "one")
        if os.path.isfile(abspath):
            h = sha256_file(abspath)
            if h is None:
                return
            size = os.path.getsize(abspath)
            if row is None:  # NEW FILE -> trusted baseline is saved
                run("INSERT INTO files VALUES(?,?,?,?,?,?,?)",
                    (name, abspath, size, h, h, "safe", now()))
                log_event("CREATED", name, None, h, "New file detected, baseline hash saved")
                raise_alert("low", "File Created", f"{name} was added to the monitored folder.", name, None, h)
            elif h != row["current_hash"] or row["status"] == "deleted":
                status = "safe" if h == row["baseline_hash"] else "modified"
                run("UPDATE files SET current_hash=?, size=?, status=?, last_checked=? WHERE name=?",
                    (h, size, status, now(), name))
                if status == "modified":
                    log_event("MODIFIED", name, row["baseline_hash"], h, "Content changed")
                    raise_alert("medium", "File Modification Detected",
                                f"{name} integrity has changed.", name, row["baseline_hash"], h)
                else:
                    log_event("RESTORED", name, row["current_hash"], h, "File matches trusted baseline again")
            else:
                run("UPDATE files SET last_checked=? WHERE name=?", (now(), name))
        elif row is not None and row["status"] != "deleted":  # DELETED
            run("UPDATE files SET status='deleted', last_checked=? WHERE name=?", (now(), name))
            log_event("DELETED", name, row["baseline_hash"], None, "File missing from monitored folder")
            raise_alert("high", "File Deletion Detected",
                        f"{name} is missing from the monitored folder.", name, row["baseline_hash"], None)


def scan(manual=True):
    """Full integrity scan of the folder + every file known to the database."""
    with LOCK:
        for root, _, names in os.walk(MONITOR_DIR):
            for n in names:
                process_path(os.path.join(root, n))
        for r in run("SELECT path FROM files WHERE status!='deleted'", fetch="all"):
            if not os.path.isfile(r["path"]):
                process_path(r["path"])
        s = stats()
        if manual:
            log_event("SCAN", "-", None, None,
                      f"Manual scan: {s['total']} files, {s['modified']} modified, {s['deleted']} deleted")


def accept_baseline(name=None):
    """Authorized update: trust the current hash as the new baseline."""
    with LOCK:
        rows = ([run("SELECT * FROM files WHERE name=?", (name,), "one")] if name
                else run("SELECT * FROM files WHERE status='modified'", fetch="all"))
        count = 0
        for r in rows:
            if r is None or r["status"] == "deleted":
                continue
            run("UPDATE files SET baseline_hash=current_hash, status='safe' WHERE name=?", (r["name"],))
            log_event("BASELINE_UPDATED", r["name"], r["baseline_hash"], r["current_hash"],
                      "Authorized update: new trusted baseline")
            count += 1
        return count


def forget_deleted(name):
    """Remove a deleted file's record (authorized deletion)."""
    with LOCK:
        run("DELETE FROM files WHERE name=? AND status='deleted'", (name,))
        log_event("RECORD_REMOVED", name, None, None, "Deleted file removed from monitoring")


def stats():
    s = {"total": 0, "safe": 0, "modified": 0, "deleted": 0}
    for r in run("SELECT status, COUNT(*) n FROM files GROUP BY status", fetch="all"):
        s[r["status"]] = r["n"]
        s["total"] += r["n"]
    s["alerts"] = run("SELECT COUNT(*) n FROM alerts WHERE acknowledged=0", fetch="one")["n"]
    return s


class Handler(FileSystemEventHandler):
    def on_any_event(self, event):
        if event.is_directory or event.event_type == "opened" or event.event_type == "closed":
            return
        time.sleep(0.2)  # let editors finish writing
        process_path(os.path.abspath(event.src_path))
        dest = getattr(event, "dest_path", "")
        if dest:
            process_path(os.path.abspath(dest))


class Monitor:
    def __init__(self):
        self.observer = None

    @property
    def running(self):
        return self.observer is not None and self.observer.is_alive()

    def start(self):
        if self.running:
            return
        scan(manual=False)  # catch anything that changed while stopped
        self.observer = Observer()
        self.observer.schedule(Handler(), MONITOR_DIR, recursive=True)
        self.observer.start()
        log_event("MONITOR_START", "-", None, None, "Real-time monitoring started")

    def stop(self):
        if self.running:
            self.observer.stop()
            self.observer.join(timeout=3)
            log_event("MONITOR_STOP", "-", None, None, "Real-time monitoring stopped")
        self.observer = None


monitor = Monitor()
