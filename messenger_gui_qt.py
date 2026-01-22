import sys
import socket
import threading
import json
import os
import base64
import uuid
from hashlib import sha256

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QLineEdit, QLabel, QListWidget,
    QListWidgetItem, QFileDialog, QSplitter, QInputDialog, QMessageBox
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

# ---------------- USER PROFILE & PERSISTENCE ---------------- #

PROFILE_FILE = "profile.json"
GROUPS_FILE = "groups.json"
PEER_PROFILES_FILE = "peer_profiles.json"

profile = {
    "nickname": "User",
    "avatar": None
}

if os.path.exists(PROFILE_FILE):
    with open(PROFILE_FILE, "r") as f:
        profile = json.load(f)

# Load saved groups
def load_groups():
    if os.path.exists(GROUPS_FILE):
        with open(GROUPS_FILE, "r") as f:
            return json.load(f)
    return {"Global": {"messages": [], "invite_key": ""}}

def save_groups():
    with open(GROUPS_FILE, "w") as f:
        json.dump(rooms, f, indent=2)

# Load peer profiles
def load_peer_profiles():
    if os.path.exists(PEER_PROFILES_FILE):
        with open(PEER_PROFILES_FILE, "r") as f:
            return json.load(f)
    return {}

def save_peer_profiles():
    with open(PEER_PROFILES_FILE, "w") as f:
        json.dump(peer_profiles, f, indent=2)

# ---------------- STATE ---------------- #

peers = {}     # peer_hex -> ratchet
peer_profiles = load_peer_profiles()  # peer_hex -> {"nickname": str, "avatar": str (base64)}
rooms = load_groups()  # room_name -> {"messages": [...], "invite_key": str}
current_room = "Global"


# ---------------- NETWORK ---------------- #

def receive_loop(update_ui):
    while True:
        try:
            data = sock.recv(8192)
            if not data:
                break

            for peer_hex, ratchet in peers.items():
                try:
                    plaintext = ratchet.decrypt(data).decode()
                    payload = json.loads(plaintext)

                    room = payload.get("room", "Global")
                    nickname = payload.get("nick", "Unknown")
                    msg = payload.get("msg", "")
                    avatar_b64 = payload.get("avatar", None)

                    # Store peer profile if avatar is included
                    if avatar_b64:
                        if peer_hex not in peer_profiles:
                            peer_profiles[peer_hex] = {}
                        peer_profiles[peer_hex]["nickname"] = nickname
                        peer_profiles[peer_hex]["avatar"] = avatar_b64
                        save_peer_profiles()

                    if room not in rooms:
                        rooms[room] = {"messages": [], "invite_key": ""}
                        save_groups()

                    rooms[room]["messages"].append({
                        "nick": nickname,
                        "msg": msg,
                        "peer_hex": peer_hex
                    })
                    save_groups()
                    
                    update_ui(room, nickname, msg, peer_hex)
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
        self.room_list.currentTextChanged.connect(self.switch_room)

        # Populate rooms from persistent storage
        for room_name in rooms.keys():
            self.room_list.addItem(room_name)

        create_room_btn = QPushButton("➕ New Group")
        create_room_btn.clicked.connect(self.create_room)
        
        invite_group_btn = QPushButton("📥 Join Group")
        invite_group_btn.clicked.connect(self.join_group_by_key)

        room_panel = QVBoxLayout()
        room_panel_widget = QWidget()
        room_panel_widget.setLayout(room_panel)

        room_panel.addLayout(peer_layout)
        room_panel.addWidget(QLabel("Rooms"))
        room_panel.addWidget(self.room_list)
        room_panel.addWidget(create_room_btn)
        room_panel.addWidget(invite_group_btn)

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
            QLineEdit.Normal,
            "Friends"
        )

        if ok and room_name:
            if room_name not in rooms:
                # Generate unique invite key for this group
                invite_key = str(uuid.uuid4())
                rooms[room_name] = {
                    "messages": [],
                    "invite_key": invite_key
                }
                save_groups()
                self.room_list.addItem(room_name)
                
                # Show the invite key so user can share it
                QMessageBox.information(
                    self,
                    f"Group '{room_name}' Created",
                    f"Share this key with friends to invite them:\n\n{invite_key}"
                )

    def join_group_by_key(self):
        invite_key, ok = QInputDialog.getText(
            self,
            "Join Group",
            "Enter group invite key:",
            QLineEdit.Normal
        )
        
        if ok and invite_key:
            # Find group by invite key
            found = False
            for room_name, room_data in rooms.items():
                if isinstance(room_data, dict) and room_data.get("invite_key") == invite_key:
                    found = True
                    self.room_list.addItem(room_name)
                    self.room_list.setCurrentItem(self.room_list.findItems(room_name, Qt.MatchExactly)[0])
                    QMessageBox.information(self, "Success", f"✓ Joined group '{room_name}'")
                    break
            
            if not found:
                QMessageBox.warning(self, "Error", "✗ Invalid invite key")

    def switch_room(self, room):
        global current_room
        if room:
            current_room = room
            self.refresh_chat()

    # Helper to get avatar as base64
    def get_avatar_base64(self):
        if profile["avatar"] and os.path.exists(profile["avatar"]):
            with open(profile["avatar"], "rb") as f:
                return base64.b64encode(f.read()).decode()
        return None

    # ---------------- CHAT ---------------- #

    def send_message(self):
        text = self.message_input.text().strip()

        if not text:
            return

        if not peers:
            self.add_message(current_room, "[System]", "✗ Add at least one peer first!", None)
            return

        avatar_b64 = self.get_avatar_base64()
        
        payload = json.dumps({
            "room": current_room,
            "nick": profile["nickname"],
            "msg": text,
            "avatar": avatar_b64
        })

        try:
            for ratchet in peers.values():
                encrypted = ratchet.encrypt(payload.encode())
                sock.sendall(encrypted)
        except Exception as e:
            self.add_message(current_room, "[System]", f"✗ Send failed: {str(e)}", None)
            return

        if current_room not in rooms:
            rooms[current_room] = {"messages": [], "invite_key": ""}
            
        rooms[current_room]["messages"].append({
            "nick": "You",
            "msg": text,
            "peer_hex": None
        })
        save_groups()
        
        self.add_message(current_room, "You", text, None)
        self.message_input.clear()

    def add_message(self, room, sender, text, peer_hex=None):
        if room != current_room:
            return

        # Get avatar for this sender
        avatar_pixmap = None
        if peer_hex and peer_hex in peer_profiles:
            avatar_b64 = peer_profiles[peer_hex].get("avatar")
            if avatar_b64:
                try:
                    avatar_data = base64.b64decode(avatar_b64)
                    avatar_pixmap = QPixmap()
                    avatar_pixmap.loadFromData(avatar_data)
                except:
                    pass
        elif sender == "You" and profile["avatar"] and os.path.exists(profile["avatar"]):
            avatar_pixmap = QPixmap(profile["avatar"])

        item = QListWidgetItem(f"{sender}: {text}")
        
        if avatar_pixmap:
            icon = QIcon(avatar_pixmap.scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            item.setIcon(icon)

        if sender == "You":
            item.setTextAlignment(Qt.AlignRight)

        self.chat_view.addItem(item)
        self.chat_view.scrollToBottom()

    def refresh_chat(self):
        self.chat_view.clear()

        if current_room in rooms:
            room_data = rooms[current_room]
            messages = room_data.get("messages", []) if isinstance(room_data, dict) else room_data
            
            for msg_data in messages:
                if isinstance(msg_data, dict):
                    sender = msg_data.get("nick", "Unknown")
                    text = msg_data.get("msg", "")
                    peer_hex = msg_data.get("peer_hex")
                else:
                    sender, text = msg_data
                    peer_hex = None
                
                self.add_message(current_room, sender, text, peer_hex)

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
