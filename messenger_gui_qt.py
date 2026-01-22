import sys
import socket
import threading
import json
import os
from hashlib import sha256

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QLineEdit, QLabel, QListWidget,
    QListWidgetItem, QFileDialog, QSplitter, QInputDialog
)
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtCore import Qt, QSize

from nacl.public import Box, PublicKey

from crypto import Identity
from ratchet import DoubleRatchet

SERVER = ("127.0.0.1", 9000)

identity = Identity()
sock = socket.socket()
sock.connect(SERVER)

# ---------------- USER PROFILE ---------------- #

PROFILE_FILE = "profile.json"

profile = {
    "nickname": "User",
    "avatar": None
}

if os.path.exists(PROFILE_FILE):
    with open(PROFILE_FILE, "r") as f:
        profile = json.load(f)

# ---------------- STATE ---------------- #

peers = {}     # peer_hex -> ratchet
rooms = {"Global": []}
current_room = "Global"


# ---------------- NETWORK ---------------- #

def receive_loop(update_ui):
    while True:
        try:
            data = sock.recv(8192)
            if not data:
                break

            for ratchet in peers.values():
                try:
                    plaintext = ratchet.decrypt(data).decode()
                    payload = json.loads(plaintext)

                    room = payload["room"]
                    nickname = payload["nick"]
                    msg = payload["msg"]

                    if room not in rooms:
                        rooms[room] = []

                    rooms[room].append((nickname, msg))
                    update_ui(room, nickname, msg)
                    break

                except:
                    pass
        except:
            break


# ---------------- GUI ---------------- #

class Messenger(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("EncrypMessenger")
        self.resize(1100, 700)

        main_layout = QVBoxLayout(self)

        # ---------- HEADER ---------- #

        header = QHBoxLayout()

        self.avatar_label = QLabel()
        self.avatar_label.setFixedSize(48, 48)
        self.load_avatar()

        self.nick_label = QLabel(profile["nickname"])
        self.nick_label.setStyleSheet("font-size:18px;")

        edit_profile_btn = QPushButton("Edit Profile")
        edit_profile_btn.clicked.connect(self.edit_profile)

        header.addWidget(self.avatar_label)
        header.addWidget(self.nick_label)
        header.addStretch()
        header.addWidget(edit_profile_btn)

        main_layout.addLayout(header)

        # ---------- PUBLIC KEY DISPLAY ---------- #

        pubkey_layout = QHBoxLayout()
        pubkey_label = QLabel("Your Public Key:")
        pubkey_label.setStyleSheet("color:#aaa;font-size:10px;")
        
        self.pubkey_display = QLineEdit()
        self.pubkey_display.setText(identity.public_key.encode().hex())
        self.pubkey_display.setReadOnly(True)
        self.pubkey_display.setStyleSheet("font-size:9px;font-family:monospace;")
        
        copy_pubkey_btn = QPushButton("Copy")
        copy_pubkey_btn.clicked.connect(self.copy_pubkey)
        
        pubkey_layout.addWidget(pubkey_label)
        pubkey_layout.addWidget(self.pubkey_display)
        pubkey_layout.addWidget(copy_pubkey_btn)
        
        main_layout.addLayout(pubkey_layout)

        # ---------- SPLITTER (RESPONSIVE) ---------- #

        splitter = QSplitter(Qt.Horizontal)

        # ---------- PEER MANAGEMENT ---------- #

        peer_layout = QHBoxLayout()
        self.peer_input = QLineEdit()
        self.peer_input.setPlaceholderText("Paste peer public key...")
        add_peer_btn = QPushButton("Add Peer")
        add_peer_btn.clicked.connect(self.add_peer)
        peer_layout.addWidget(self.peer_input)
        peer_layout.addWidget(add_peer_btn)

        # ---------- ROOM LIST ---------- #

        self.room_list = QListWidget()
        self.room_list.addItem("Global")
        self.room_list.currentTextChanged.connect(self.switch_room)

        create_room_btn = QPushButton("➕ New Group")
        create_room_btn.clicked.connect(self.create_room)

        room_panel = QVBoxLayout()
        room_panel_widget = QWidget()
        room_panel_widget.setLayout(room_panel)

        room_panel.addLayout(peer_layout)
        room_panel.addWidget(QLabel("Rooms"))
        room_panel.addWidget(self.room_list)
        room_panel.addWidget(create_room_btn)

        splitter.addWidget(room_panel_widget)

        # ---------- CHAT AREA ---------- #

        self.chat_view = QListWidget()
        self.chat_view.setIconSize(QSize(32, 32))

        input_layout = QHBoxLayout()

        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Type message...")
        self.message_input.returnPressed.connect(self.send_message)

        send_btn = QPushButton("Send")
        send_btn.clicked.connect(self.send_message)

        input_layout.addWidget(self.message_input)
        input_layout.addWidget(send_btn)

        chat_panel = QVBoxLayout()
        chat_panel_widget = QWidget()
        chat_panel_widget.setLayout(chat_panel)

        chat_panel.addWidget(self.chat_view)
        chat_panel.addLayout(input_layout)

        splitter.addWidget(chat_panel_widget)

        splitter.setStretchFactor(1, 3)

        main_layout.addWidget(splitter)

        self.apply_theme()

        threading.Thread(
            target=receive_loop,
            args=(self.add_message,),
            daemon=True
        ).start()

    # ---------------- PROFILE ---------------- #

    def add_peer(self):
        peer_hex = self.peer_input.text().strip()

        if not peer_hex:
            return

        try:
            peer_bytes = bytes.fromhex(peer_hex)
            peer_key = PublicKey(peer_bytes)

            box = Box(identity.private_key, peer_key)
            root_key = sha256(box.shared_key()).digest()

            ratchet = DoubleRatchet(root_key)

            peers[peer_hex] = ratchet

            self.peer_input.clear()

            self.add_message("Global", "[System]", f"✓ Peer added ({peer_hex[:16]}...)")

        except Exception as e:
            self.add_message("Global", "[System]", f"✗ Invalid peer key: {str(e)}")

    # ---------------- PROFILE ---------------- #

    def edit_profile(self):

        file, _ = QFileDialog.getOpenFileName(
            self,
            "Select Avatar",
            "",
            "Images (*.png *.jpg)"
        )

        if file:
            profile["avatar"] = file

        nickname, ok = QInputDialog.getText(
            self, 
            "Nickname", 
            "Enter nickname:", 
            QLineEdit.Normal,       # Required: Echo mode
            profile["nickname"]     # Default text
        )

        if ok:
            profile["nickname"] = nickname

        with open(PROFILE_FILE, "w") as f:
            json.dump(profile, f)

        self.load_avatar()
        self.nick_label.setText(profile["nickname"])

    def load_avatar(self):

        if profile["avatar"] and os.path.exists(profile["avatar"]):
            pix = QPixmap(profile["avatar"])
        else:
            pix = QPixmap(48, 48)
            pix.fill(Qt.gray)

        self.avatar_label.setPixmap(
            pix.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    def copy_pubkey(self):
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(self.pubkey_display.text())
        # Optional: show feedback (you could add a status message here)

    # ---------------- ROOMS ---------------- #

    def create_room(self):

        room_name, ok = QInputDialog.getText(
            self, 
            "Create Group", 
            "Group name:", 
            QLineEdit.Normal,      # Fourth argument: Echo mode
            "Friends"    # Fifth argument: Initial text
        )

        if ok and room_name:
            if room_name not in rooms:
                rooms[room_name] = []
                self.room_list.addItem(room_name)

    def switch_room(self, room):
        global current_room
        current_room = room
        self.refresh_chat()

    # ---------------- CHAT ---------------- #

    def send_message(self):
        text = self.message_input.text().strip()

        if not text:
            return

        if not peers:
            self.add_message(current_room, "[System]", "✗ Add at least one peer first!")
            return

        payload = json.dumps({
            "room": current_room,
            "nick": profile["nickname"],
            "msg": text
        })

        try:
            for ratchet in peers.values():
                encrypted = ratchet.encrypt(payload.encode())
                sock.sendall(encrypted)
        except Exception as e:
            self.add_message(current_room, "[System]", f"✗ Send failed: {str(e)}")
            return

        rooms[current_room].append(("You", text))
        self.add_message(current_room, "You", text)

        self.message_input.clear()

    def add_message(self, room, sender, text):

        if room != current_room:
            return

        item = QListWidgetItem(f"{sender}: {text}")

        if sender == "You":
            item.setTextAlignment(Qt.AlignRight)

        self.chat_view.addItem(item)
        self.chat_view.scrollToBottom()

    def refresh_chat(self):
        self.chat_view.clear()

        for sender, text in rooms[current_room]:
            self.add_message(current_room, sender, text)

    # ---------------- THEME ---------------- #

    def apply_theme(self):
        self.setStyleSheet("""
            QWidget {
                background:#0f172a;
                color:#e5e7eb;
                font-size:14px;
            }
            QListWidget {
                background:#020617;
                border-radius:8px;
            }
            QLineEdit {
                background:#020617;
                padding:6px;
                border-radius:6px;
            }
            QPushButton {
                background:#2563eb;
                border-radius:6px;
                padding:6px;
            }
            QPushButton:hover {
                background:#1d4ed8;
            }
        """)


# ---------------- START ---------------- #

app = QApplication(sys.argv)

window = Messenger()
window.show()

sys.exit(app.exec())
