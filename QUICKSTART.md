# 🔐 EncryptedMessenger - Quick Start Guide

## Installation

```bash
# 1. Clone the repository
git clone <repo-url>
cd EncryptedMessenger

# 2. Install dependencies
pip install -r requirements.txt

# 3. Setup environment (optional but recommended)
cp .env.example .env
# Edit .env and set AESS_SECURITY_KEY to a unique value
```

## Starting the System

### Terminal 1: Start the Relay Server
```bash
python relay_server.py
```

You should see:
```
============================================================
🔐 ENCRYPTED MESSENGER RELAY SERVER
============================================================
📡 Listening on 127.0.0.1:9000
🛡️  SECURITY STATUS: ACTIVE
   ├─ AI Threat Detection: ✓ ONLINE
   ├─ Integrity Verification: ✓ RUNNING
   ├─ Cryptographic Signing: ✓ ENABLED
   └─ ML-based IDS: ✓ LOADED
============================================================
```

### Terminal 2: Start User 1's Client
```bash
python messenger_gui_qt.py
```

### Terminal 3: Start User 2's Client
```bash
python messenger_gui_qt.py
```

## Using the Messenger

### Step 1: Share Public Keys
1. In Client 1, click "Copy" button next to your public key
2. Send the key to User 2 (email, QR code, etc.)
3. In Client 2, paste User 1's key in "Paste peer public key..." and click "Add Peer"
4. Repeat for User 1 to add User 2's key

### Step 2: Create a Group
1. Click "➕ New Group"
2. Enter a group name (e.g., "Friends")
3. Copy the invite key shown in the popup
4. Share this key with friends securely

### Step 3: Join a Group
1. Click "📥 Join Group"
2. Paste the invite key you received
3. You'll now have access to that group

### Step 4: Send Messages
1. Select a room from the left panel
2. Type your message
3. Click "Send"
4. Message is encrypted end-to-end!

### Step 5: Customize Profile
1. Click "Edit Profile"
2. Select an avatar image
3. Enter your nickname
4. Changes saved automatically

## Security Status

### Monitor Threats in Real-Time
```bash
# In a new terminal, watch security alerts
tail -f security_alerts.json | python -m json.tool
```

### Check Blocked IPs
```python
from ai_security_system import get_security_report
import json

report = get_security_report()
print(json.dumps(report, indent=2))
```

## Files & Data Storage

```
EncryptedMessenger/
├── messenger_gui_qt.py       # Main GUI app
├── relay_server.py           # Message relay
├── ai_security_system.py     # Threat detection AI
├── requirements.txt          # Dependencies
├── SECURITY.md              # Full security docs
│
├── profile.json             # Your profile (nickname, avatar)
├── groups.json              # Groups, messages, invite keys
├── peer_profiles.json       # Peer nicknames & avatars
├── security_alerts.json     # Security logs
└── ids_model.pkl            # ML threat model
```

## Troubleshooting

### "Cannot connect to relay server"
- Make sure `relay_server.py` is running
- Check port 9000 is not in use: `lsof -i :9000`
- Try: `python relay_server.py`

### "Invalid peer key"
- Public keys must be hex-encoded
- Copy the full key, no spaces
- Ask your friend to copy again

### "Join group failed - Invalid invite key"
- Check the key is copied correctly
- Make sure it's a UUID format (xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx)
- Verify the key with the person who created the group

### AI Threat Detection blocking my IP
- Check `security_alerts.json` for reason
- Wait 10 minutes for the block to expire
- Restart relay server if urgent

## Performance Tips

1. **Use local network for best speed**
   - Server and clients on same network
   - Latency < 1ms

2. **Limit group size for faster syncing**
   - Up to 50 people recommended
   - Each person sees all messages

3. **Profile pictures should be < 1MB**
   - Reduces network overhead
   - Faster avatar loading

4. **Archive old messages**
   - Large `groups.json` slows loading
   - Delete old messages to clean up

## Security Best Practices

✅ DO:
- Keep private keys secure
- Change AESS_SECURITY_KEY in production
- Monitor security_alerts.json
- Update dependencies regularly
- Use strong nicknames
- Verify public keys before adding peers

❌ DON'T:
- Share your private key
- Send public keys over insecure channels
- Use the same AESS_SECURITY_KEY for multiple deployments
- Disable the AI security system
- Share invite keys publicly

## Advanced: Custom AI Configuration

Edit `ai_security_system.py`:
```python
# Increase threat threshold (more permissive)
THREAT_THRESHOLD = 0.85  # Default: 0.75

# Extend block duration
BLOCK_DURATION = 1800  # 30 minutes (default: 600)

# Add custom threat patterns
THREAT_PATTERNS["custom_attack"] = {...}
```

## Monitoring Dashboard

### Real-time Threat Visualization
```python
import json
from ai_security_system import get_security_report

while True:
    report = get_security_report()
    print(f"🛡️  Active Threats: {report['active_threats']}")
    print(f"🚫 Blocked IPs: {report['blocked_ips']}")
    time.sleep(5)
```

## License & Support

For security issues: Follow responsible disclosure practices.
For bugs: Open an issue with reproduction steps.
For features: Check existing issues before requesting.

---

**🔐 Secure. Private. Encrypted. Trust the math, not the hype.**
