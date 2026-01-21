import socket
import threading
import tkinter as tk
from tkinter import ttk
from hashlib import sha256
from nacl.public import Box, PublicKey

from crypto import Identity
from ratchet import DoubleRatchet

SERVER = ("127.0.0.1", 9000)


class MessengerApp:

    def __init__(self, root):
        self.root = root
        root.title("EncrypMessenger")
        root.geometry("650x600")
        root.configure(bg="#121212")

        self.identity = Identity()
        self.peers = {}     # peer_pub_hex -> ratchet
        self.sock = socket.socket()
        self.sock.connect(SERVER)

        self.build_ui()

        threading.Thread(target=self.receive_loop, daemon=True).start()

    # ---------------- UI ---------------- #

    def build_ui(self):

        style = ttk.Style()
        style.theme_use("clam")

        # ---------- TOP BAR ---------- #

        top = tk.Frame(self.root, bg="#1e1e1e")
        top.pack(fill="x")

        tk.Label(
            top,
            text="Your Public Key:",
            fg="#aaa",
            bg="#1e1e1e"
        ).pack(anchor="w", padx=10, pady=(8, 0))

        self.pubkey_box = tk.Text(
            top,
            height=3,
            bg="#111",
            fg="#00ffcc",
            wrap="word"
        )

        self.pubkey_box.pack(fill="x", padx=10, pady=5)
        self.pubkey_box.insert("1.0", self.identity.public_key.encode().hex())
        self.pubkey_box.config(state="disabled")

        # ---------- PEER INPUT ---------- #

        peer_frame = tk.Frame(self.root, bg="#121212")
        peer_frame.pack(fill="x", padx=10, pady=5)

        self.peer_entry = ttk.Entry(peer_frame)
        self.peer_entry.pack(side="left", fill="x", expand=True)

        ttk.Button(
            peer_frame,
            text="Add Peer",
            command=self.add_peer
        ).pack(side="right", padx=5)

        # ---------- CHAT WINDOW ---------- #

        self.chat = tk.Text(
            self.root,
            bg="#0d0d0d",
            fg="#eeeeee",
            insertbackground="white",
            font=("Segoe UI", 11),
            state="disabled"
        )

        self.chat.pack(fill="both", expand=True, padx=10, pady=10)

        # ---------- INPUT BAR ---------- #

        bottom = tk.Frame(self.root, bg="#121212")
        bottom.pack(fill="x", padx=10, pady=10)

        self.msg_entry = ttk.Entry(bottom)
        self.msg_entry.pack(side="left", fill="x", expand=True)
        self.msg_entry.bind("<Return>", self.send_message)

        ttk.Button(
            bottom,
            text="Send",
            command=self.send_message
        ).pack(side="right", padx=5)

        self.status("Ready — Add peer key to start chatting")

    # ---------------- STATUS ---------------- #

    def status(self, msg):
        self.root.title(f"EncrypMessenger — {msg}")

    # ---------------- PEER HANDLING ---------------- #

    def add_peer(self):
        peer_hex = self.peer_entry.get().strip()

        if not peer_hex:
            return

        try:
            peer_bytes = bytes.fromhex(peer_hex)
            peer_key = PublicKey(peer_bytes)

            box = Box(self.identity.private_key, peer_key)
            root_key = sha256(box.shared_key()).digest()

            ratchet = DoubleRatchet(root_key)

            self.peers[peer_hex] = ratchet

            self.peer_entry.delete(0, tk.END)

            self.log(f"[+] Peer added ({peer_hex[:16]}...)")
            self.status(f"{len(self.peers)} peer(s) connected")

        except Exception as e:
            self.log("[!] Invalid peer key")

    # ---------------- CHAT ---------------- #

    def log(self, text):
        self.chat.config(state="normal")
        self.chat.insert(tk.END, text + "\n")
        self.chat.see(tk.END)
        self.chat.config(state="disabled")

    def send_message(self, event=None):

        msg = self.msg_entry.get().strip()

        if not msg:
            return

        if not self.peers:
            self.log("[!] Add at least one peer key")
            return

        self.msg_entry.delete(0, tk.END)

        data = msg.encode()

        for peer_id, ratchet in self.peers.items():
            ciphertext = ratchet.encrypt(data)
            self.sock.sendall(ciphertext)

        self.log(f"You: {msg}")

    # ---------------- NETWORK ---------------- #

    def receive_loop(self):

        while True:
            try:
                data = self.sock.recv(4096)
                if not data:
                    break

                # Try decrypting with any ratchet (group support)
                for ratchet in self.peers.values():
                    try:
                        plaintext = ratchet.decrypt(data)
                        self.log(f"Peer: {plaintext.decode()}")
                        break
                    except:
                        pass

            except:
                break


if __name__ == "__main__":
    root = tk.Tk()
    MessengerApp(root)
    root.mainloop()
