# File Integrity Monitoring System (FIM)

Real-time file integrity monitoring using **Python, Flask, Watchdog, SQLite, SHA-256**.

## Project Overview

The File Integrity Monitoring System (FIM) is a Python-based application designed to monitor files and folders and verify their integrity using SHA-256 cryptographic hashing.

It helps identify unauthorized or unexpected file changes by comparing the current file hashes with previously stored hash values.

The system can detect:
- Modified files
- Deleted files
- Newly created files

The project provides a web-based dashboard to view monitored files and their integrity status.

## Key Features

- **File Monitoring:** Monitors selected files and folders.
- **SHA-256 Hashing:** Generates secure SHA-256 hash values for files.
- **File Modification Detection:** Identifies changes in file contents.
- **File Deletion Detection:** Detects files that have been deleted.
- **New File Detection:** Identifies newly created files.
- **Integrity Verification:** Compares current hashes with previously stored hashes.
- **Web Dashboard:** Displays file information and integrity status.
- **Tampering Alerts:** Reports detected changes in monitored files.

## Technologies Used

- **Python:** Backend programming language.
- **Flask:** Web application framework.
- **HTML:** Structure of the web dashboard.
- **CSS:** Dashboard styling and layout.
- **JavaScript:** Frontend functionality.
- **SQLite:** Database for storing file monitoring information.
- **SHA-256:** Cryptographic hashing algorithm for file integrity verification.
- **Visual Studio Code:** Development environment.

## Installation Requirements

Before running the project, make sure the following are installed:

- Python 3.11 or a compatible version.
- Visual Studio Code.
- Required Python packages listed in `requirements.txt`.
- A modern web browser such as Google Chrome.

### Install Dependencies

Open the project folder in VS Code and run the following command in the terminal:

```bash
python -m pip install -r requirements.txt
```

## How to Run the Project

1. Open the project folder in Visual Studio Code.
2. Open the integrated terminal.
3. Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

4. Start the Flask application:

```bash
python backend/app.py
```

5. Open your web browser.
6. Visit the following address:

```text
http://127.0.0.1:5000
```

The File Integrity Monitoring System dashboard will appear in your browser.

## Screenshots

The following screenshots demonstrate the File Integrity Monitoring System:

### 1. Main Dashboard
Displays the web interface and monitored file information.

### 2. File Integrity Verification
Shows file hash values and integrity status.

### 3. File Modification Detection
Demonstrates the system identifying a modified file.

### 4. File Monitoring Results
Displays the results of file monitoring and verification.

## Credits and Contributors

This project was developed as part of an academic semester project.

- **Software Development:** [Rabeya & Mahnoor]
- **GitHub Repository Management and Documentation:** [Rabeya & Mahnoor]

Special thanks to everyone who contributed to the completion of this project.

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
