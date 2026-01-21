import socket
import threading
import time
import random

SERVER = ("127.0.0.1", 9000)

CLIENT_COUNT = 10
BURST_MESSAGES = 50


def normal_client(client_id):
    try:
        sock = socket.socket()
        sock.connect(SERVER)

        for _ in range(5):
            msg = f"NORMAL-{client_id}".encode()
            sock.sendall(msg)
            time.sleep(random.uniform(0.5, 1.5))

        sock.close()
        print(f"[NORMAL {client_id}] done")

    except Exception as e:
        print(f"[NORMAL {client_id}] error:", e)


def burst_spammer(client_id):
    try:
        sock = socket.socket()
        sock.connect(SERVER)

        for i in range(BURST_MESSAGES):
            sock.sendall(b"SPAM_TEST_PACKET")
            time.sleep(0.01)

        sock.close()
        print(f"[BURST {client_id}] sent")

    except Exception as e:
        print(f"[BURST {client_id}] error:", e)


def slow_probe(client_id):
    try:
        sock = socket.socket()
        sock.connect(SERVER)

        for i in range(10):
            sock.sendall(b"PROBE")
            time.sleep(5)

        sock.close()
        print(f"[SLOW {client_id}] done")

    except Exception as e:
        print(f"[SLOW {client_id}] error:", e)


def connect_disconnect(client_id):
    try:
        for _ in range(10):
            sock = socket.socket()
            sock.connect(SERVER)
            sock.sendall(b"CONNECT_TEST")
            sock.close()
            time.sleep(0.2)

        print(f"[FLAP {client_id}] done")

    except Exception as e:
        print(f"[FLAP {client_id}] error:", e)


def run_tests():

    print("\n=== AI SECURITY TEST STARTED ===\n")

    threads = []

    # Normal traffic
    for i in range(3):
        t = threading.Thread(target=normal_client, args=(i,))
        threads.append(t)

    # Burst spam behavior
    for i in range(3):
        t = threading.Thread(target=burst_spammer, args=(i,))
        threads.append(t)

    # Slow probing behavior
    for i in range(2):
        t = threading.Thread(target=slow_probe, args=(i,))
        threads.append(t)

    # Connection abuse
    for i in range(2):
        t = threading.Thread(target=connect_disconnect, args=(i,))
        threads.append(t)

    random.shuffle(threads)

    for t in threads:
        t.start()

    for t in threads:
        t.join()

    print("\n=== AI SECURITY TEST COMPLETE ===")


if __name__ == "__main__":
    run_tests()
