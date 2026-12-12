# File Integrity Monitoring System (FIM)
Real-time file integrity monitoring using **Python, Flask, Watchdog, SQLite, SHA-256**.

## Folder structure
| Path | Purpose |
|---|---|
| `backend/fim_core.py` | Core engine: SHA-256 hashing, SQLite, change detection, Watchdog monitor |
| `backend/app.py` | Flask server + REST API (what the dashboard talks to) |
| `templates/index.html` | Dashboard page (HTML5) |
| `static/css/style.css` | Dark cyber theme (CSS3) |
| `static/js/app.js` | Live updates every 1.5 s, alerts, editor (JavaScript) |
| `database/fim.db` | SQLite DB (auto-created): files, events, alerts |
| `monitored_files/` | The folder being protected |

## Setup (VS Code terminal)
```
python -m venv venv
source venv/bin/activate        # Kali/Linux/Mac
venv\Scripts\activate           # Windows
pip install -r requirements.txt
python backend/app.py
```
Open http://127.0.0.1:5000

## How it works
1. A new file -> its SHA-256 is saved as the **trusted baseline** (event CREATED).
2. Watchdog reports any change instantly -> hash recalculated -> compared with baseline.
3. Different hash = **MODIFIED** (alert). File missing = **DELETED** (high alert). Same as baseline = **SAFE**.
4. "Trust"/"Accept All" = authorized update: current hash becomes the new baseline.
5. Everything is stored permanently in SQLite. No fake data anywhere.

## Reset everything
Stop the server, delete `database/fim.db`, restart.
