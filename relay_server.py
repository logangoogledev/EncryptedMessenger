import socket
import threading
import time
import json
from collections import defaultdict, deque
from datetime import datetime
import joblib

HOST, PORT = "127.0.0.1", 9000

MODEL_FILE = "ids_model.pkl"
ALERT_LOG = "security_alerts.json"

WINDOW = 15
FLOOD_LIMIT = 10
BLOCK_TIME = 120
TRUST_START = 100

clients = {}
running = True

traffic = defaultdict(lambda: deque(maxlen=WINDOW))
blocked_ips = {}
trust_scores = defaultdict(lambda: TRUST_START)

# Load trained model
model = joblib.load(MODEL_FILE)

# ---------------- LOGGING ---------------- #

def log_alert(entry):
    try:
        with open(ALERT_LOG, "a") as f:
            f.write(json.dumps(entry) + "\n")
    except:
        pass


# ---------------- BLOCK ENGINE ---------------- #

def is_blocked(ip):
    if ip not in blocked_ips:
        return False

    if time.time() > blocked_ips[ip]:
        del blocked_ips[ip]
        return False

    return True


def block_ip(ip, reason):
    blocked_ips[ip] = time.time() + BLOCK_TIME

    log_alert({
        "time": datetime.utcnow().isoformat(),
        "ip": ip,
        "event": "BLOCK",
        "reason": reason
    })


# ---------------- FEATURE ENGINE ---------------- #

def extract_features(times):
    if len(times) < 6:
        return None

    gaps = [times[i] - times[i - 1] for i in range(1, len(times))]

    avg_gap = sum(gaps) / len(gaps)
    jitter = max(gaps) - min(gaps)
    rate = len(times)

    return [avg_gap, jitter, rate]


# ---------------- ANALYSIS ---------------- #

def analyze(ip):
    times = traffic[ip]

    # Flood rule
    if len(times) >= FLOOD_LIMIT:
        trust_scores[ip] -= 30

        log_alert({
            "time": datetime.utcnow().isoformat(),
            "ip": ip,
            "event": "FLOOD",
            "trust": trust_scores[ip]
        })

        if trust_scores[ip] < 40:
            block_ip(ip, "Flooding")

        return

    features = extract_features(list(times))

    if not features:
        return

    result = model.predict([features])[0]

    if result == -1:
        trust_scores[ip] -= 20

        severity = "HIGH" if trust_scores[ip] < 40 else "MEDIUM"

        log_alert({
            "time": datetime.utcnow().isoformat(),
            "ip": ip,
            "event": "AI_ANOMALY",
            "features": features,
            "severity": severity,
            "trust": trust_scores[ip]
        })

        if trust_scores[ip] < 40:
            block_ip(ip, "Repeated anomaly")

    else:
        trust_scores[ip] = min(100, trust_scores[ip] + 1)


# ---------------- CLIENT HANDLER ---------------- #

def handle(conn, addr):
    ip = addr[0]

    if is_blocked(ip):
        conn.close()
        return

    clients[addr] = conn

    try:
        while running:
            data = conn.recv(8192)
            if not data:
                break

            traffic[ip].append(time.time())
            analyze(ip)

            for a, c in list(clients.items()):
                if a != addr:
                    c.sendall(data)

    except:
        pass

    finally:
        clients.pop(addr, None)
        conn.close()


# ---------------- CONSOLE ---------------- #

def console():
    global running
    while running:
        cmd = input().strip().lower()
        if cmd == "shutdown":
            running = False


# ---------------- MAIN ---------------- #

def main():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen()
    s.settimeout(1)

    print("[SECURE RELAY RUNNING]")
    print("[Type 'shutdown' to stop]")

    threading.Thread(target=console, daemon=True).start()

    while running:
        try:
            c, a = s.accept()
            threading.Thread(target=handle, args=(c, a), daemon=True).start()
        except socket.timeout:
            continue

    for c in clients.values():
        c.close()

    s.close()
    print("[SERVER STOPPED]")


if __name__ == "__main__":
    main()
