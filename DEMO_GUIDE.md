# Exhibition Demo Guide  (keep 2 windows: Browser dashboard + Terminal)

0. Terminal: `python backend/app.py` -> browser http://127.0.0.1:5000 (status = ACTIVE)  [SCREENSHOT 1]
1. Click **+ New File** -> name `salary.txt`, content `Ali = 50000` -> Save.
2. File appears as SAFE; click the row -> SHA-256 hash details.  [SCREENSHOT 2]
3. (Real attack) 2nd terminal: `echo "Ali = 900000" >> monitored_files/salary.txt`
4. Within ~2 seconds: status MODIFIED + red toast + alert. No refresh needed.  [SCREENSHOT 3]
5. Click the row: **Original hash vs Current hash** differ.  [SCREENSHOT 4]
6. Delete: `rm monitored_files/salary.txt` -> DELETED + HIGH alert.  [SCREENSHOT 5]
7. Click **Stop Monitoring**, create/modify a file in terminal, nothing happens;
   click **Scan Now** -> changes are caught by the manual scan.  [SCREENSHOT 6]
8. Click **Start Monitoring**, then **Trust** on a modified file (authorized update) -> SAFE again.
9. Show **Recent Activity Log** (full history, timestamps) and **Alerts** panel.  [SCREENSHOT 7]
10. Optional: `sqlite3 database/fim.db "select * from events;"` to prove permanent storage.

Talking points: hashing = fingerprint; one changed character gives a completely different SHA-256.
