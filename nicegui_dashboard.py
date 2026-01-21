from nicegui import ui
import json
import os
import time
from threading import Thread

ALERT_LOG = "security_alerts.json"
REFRESH_RATE = 2  # seconds

alerts = []
stats = {
    "blocked": {},
    "trust": {}
}


# ---------------- DATA LOADER ---------------- #

def load_alerts():
    global alerts, stats

    while True:
        if os.path.exists(ALERT_LOG):
            with open(ALERT_LOG, "r") as f:
                lines = f.readlines()

            alerts.clear()
            stats["blocked"].clear()
            stats["trust"].clear()

            for line in lines:
                try:
                    entry = json.loads(line.strip())
                    alerts.append(entry)

                    ip = entry.get("ip")
                    trust = entry.get("trust")
                    event = entry.get("event")

                    if trust is not None:
                        stats["trust"][ip] = trust

                    if event == "BLOCK":
                        stats["blocked"][ip] = entry["time"]

                except:
                    pass

        time.sleep(REFRESH_RATE)


Thread(target=load_alerts, daemon=True).start()

# ---------------- UI ---------------- #

ui.page_title("EncrypMessenger Security Dashboard")

ui.markdown("## 🔐 Local IDS Security Dashboard")

with ui.row():

    total_alerts = ui.label("Alerts: 0")
    blocked_ips = ui.label("Blocked IPs: 0")

ui.separator()

# ---------- TRUST TABLE ---------- #

ui.markdown("### 🧠 Client Trust Scores")

trust_table = ui.table(
    columns=[
        {"name": "ip", "label": "IP Address", "field": "ip"},
        {"name": "trust", "label": "Trust Score", "field": "trust"},
        {"name": "severity", "label": "Severity", "field": "severity"}
    ],
    rows=[]
)

# ---------- ALERT TABLE ---------- #

ui.markdown("### 🚨 Alert Log")

alert_table = ui.table(
    columns=[
        {"name": "time", "label": "Time", "field": "time"},
        {"name": "ip", "label": "IP", "field": "ip"},
        {"name": "event", "label": "Event", "field": "event"},
        {"name": "severity", "label": "Severity", "field": "severity"},
        {"name": "trust", "label": "Trust", "field": "trust"}
    ],
    rows=[],
    pagination=10
)


# ---------------- UI UPDATE LOOP ---------------- #

def severity_from_trust(trust):
    if trust < 40:
        return "HIGH"
    elif trust < 70:
        return "MEDIUM"
    else:
        return "LOW"


def update_ui():
    while True:

        total_alerts.set_text(f"Alerts: {len(alerts)}")
        blocked_ips.set_text(f"Blocked IPs: {len(stats['blocked'])}")

        # Trust table update
        trust_rows = []

        for ip, trust in stats["trust"].items():
            trust_rows.append({
                "ip": ip,
                "trust": trust,
                "severity": severity_from_trust(trust)
            })

        trust_table.rows = trust_rows
        trust_table.update()

        # Alert log update
        alert_rows = []

        for a in reversed(alerts[-50:]):
            alert_rows.append({
                "time": a.get("time"),
                "ip": a.get("ip"),
                "event": a.get("event"),
                "severity": a.get("severity", ""),
                "trust": a.get("trust", "")
            })

        alert_table.rows = alert_rows
        alert_table.update()

        time.sleep(REFRESH_RATE)


Thread(target=update_ui, daemon=True).start()

# ---------------- RUN LOCAL ONLY ---------------- #

ui.run(
    host="127.0.0.1",   # LOCAL ONLY
    port=8080,
    reload=False
)
