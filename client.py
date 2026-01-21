import socket
import threading
from crypto import Identity, Session

SERVER = ("127.0.0.1", 9000)

identity = Identity()
peer_public_key = None
session = None

def receive(sock):
    global session
    while True:
        data = sock.recv(4096)
        if session:
            print("[peer]:", session.decrypt(data).decode())

def main():
    global peer_public_key, session

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect(SERVER)

    # Exchange public keys manually for demo
    print("Your public key:", identity.public_key.encode().hex())
    peer_hex = input("Paste peer public key: ")
    peer_public_key = peer_hex
    peer_public_key = bytes.fromhex(peer_public_key)
    peer_public_key = type(identity.public_key)(peer_public_key)

    session = Session(identity.private_key, peer_public_key)

    threading.Thread(target=receive, args=(sock,), daemon=True).start()

    while True:
        msg = input("> ").encode()
        sock.sendall(session.encrypt(msg))

if __name__ == "__main__":
    main()
