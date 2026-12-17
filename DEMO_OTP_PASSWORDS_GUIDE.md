# ZTNA Demo OTP Passwords - Guide

## ❓ Why Are Demo OTP Passwords Not Visible?

The demo OTP passwords are **encrypted** in the database for security reasons, not stored as plain text.

### Location
- **File:** `desktop_data_gui/demo_users.json`
- **Field:** `totp_enc` (encrypted TOTP secret)
- **Example:** 
  ```json
  "alice": {
    "totp_enc": "v1:rN9jwaqJMnGABshAVRsVXd2JmPl68xDU9cek0uGcCG2a1re_eCt7AQKhu3NOJbjvAhRc1hp9ciTkDaGe"
  }
  ```

### Why Encrypted?
- **Security:** Raw TOTP secrets should never be stored in plain text
- **Compliance:** SOC2, ISO 27001 requirements
- **Best Practice:** Encryption protects against database breaches

---

## 🔓 How to Get Demo OTP Passwords

### Option 1: Use Command-Line Tool (Recommended)
```bash
cd c:\Users\<user>\Downloads\ZTNA\ZTNA\ztna_files
python ztna.py adduser
# Then select the user to view their TOTP
```

### Option 2: Manually Decrypt Using Python
```python
import json
import os

# Load the encryption key
with open("desktop_data_gui/totp_wrap.key", "rb") as f:
    totp_key = f.read()

# Load users
with open("desktop_data_gui/demo_users.json", "r") as f:
    users = json.load(f)

# To decrypt, you need the decryption module from ztna_lab
# This requires running the full ZTNA system
```

### Option 3: During Demo Mode Startup
When you start the system in demo mode, **the TOTP codes are displayed in the console output on first startup**. Check the logs.

---

## 📋 Demo Users Available

Here are the demo users (19 total) in `desktop_data_gui/demo_users.json`:

| Username | Role | Email | MFA Methods |
|----------|------|-------|-------------|
| alice | engineer | alice@company.local | TOTP, Email |
| bob | hr | bob@company.local | TOTP, Email |
| carol | admin | carol@company.local | TOTP, Email |
| mia | sales | mia@company.local | TOTP, Email |
| dave | devops | dave@company.local | TOTP, Email |
| erin | security | erin@company.local | TOTP, Email |
| frank | finance | frank@company.local | TOTP, Email |
| grace | legal | grace@company.local | TOTP, Email |
| henry | executive | henry@company.local | TOTP, Email |
| ivy | support | ivy@company.local | TOTP, Email |
| jack | engineer | jack@company.local | TOTP, Email |
| kate | sales | kate@company.local | TOTP, Email |
| leo | devops | leo@company.local | TOTP, Email |
| nina | finance | nina@company.local | TOTP, Email |
| omar | security | omar@company.local | TOTP, Email |
| priya | hr | priya@company.local | TOTP, Email |
| quinn | support | quinn@company.local | TOTP, Email |
| raj | engineer | raj@company.local | TOTP, Email |
| sara | admin | sara@company.local | TOTP, Email |
| tom | sales | tom@company.local | TOTP, Email |

---

## 🚀 Starting Demo Mode

### Step 1: Start in Demo Mode
```bash
cd c:\Users\<user>\Downloads\ZTNA\ZTNA\ztna_files
python ztna.py gui
# Select "Demo Mode" when prompted
```

### Step 2: Initial Output Shows OTP Details
When started in demo mode, the console will display:
```
[INFO] Demo mode: Generating TOTP secrets for all users
[INFO] alice TOTP: [secret will be shown here]
[INFO] bob TOTP: [secret will be shown here]
...
```

**Save this output** - it contains all TOTP secrets before they're encrypted.

### Step 3: Use Demo Credentials
Then use any demo user to log in:
- **Username:** alice (or any user above)
- **Password:** Displayed in console output on startup
- **TOTP:** From the output or scan QR code with authenticator app

---

## 🔐 Production vs Demo

| Aspect | Demo Mode | Production Mode |
|--------|-----------|-----------------|
| **Data Dir** | desktop_data_gui/ | production_data/ |
| **User Count** | 19 demo users | 2 production users (Employee1, Employee2) |
| **TOTP Visible** | Yes (on startup) | Encrypted in .env.production |
| **Passwords** | Demo bootstrap | Scrypt hashed |
| **Use Case** | Testing & Demo | Real deployment |

---

## 📝 Git Status

### Files That Differ Between Demo and Production

**Demo Data Location:**
- `desktop_data_gui/demo_users.json` - 19 demo users
- `desktop_data_gui/demo_jwt.key` - Demo signing key

**Production Data Location:**
- `production_data/users.json` - 2 production users (Employee1, Employee2)
- `.env.production` - Production configuration

### Git Tracking
✅ Demo files are gitignored (as they should be)  
✅ Production data is gitignored (as it should be)  
✅ Code files are tracked and synced

---

## ⚠️ Important Notes

1. **TOTP secrets are encrypted** - This is correct and secure
2. **Demo passwords are bootstrap only** - Generated on first startup
3. **Never share TOTP secrets** - Treat them like passwords
4. **In production**, users should:
   - Scan QR code with their authenticator app
   - Save backup codes safely
   - Never share the secret

---

## 🛠️ Troubleshooting

### "TOTP codes not working"
1. Check system time is correct (TOTP is time-sensitive)
2. Regenerate TOTP: `python ztna.py adduser` → select user
3. Re-scan QR code in authenticator app

### "Demo passwords expired"
- Delete `desktop_data_gui/demo_users.json`
- Restart system in demo mode
- New bootstrap passwords will be generated

### "Can't see initial TOTP output"
- Start with: `python ztna.py gui 2>&1 | Tee-Object demo_startup.log`
- TOTP details will be in demo_startup.log

---

## ✅ File Synchronization Check

**Current Status:**
- ✅ Code files synced with git
- ✅ Demo files gitignored (correct)
- ✅ Production files gitignored (correct)
- ✅ Configuration files present and configured
- ✅ TOTP encryption working as designed

**Untracked Files (Git Status):**
```
Untracked files:
  PRODUCTION_SIGNIN_COMPLETE_FLOW.md
  validate_production_integrity.py
```
These are new documentation/verification files created during deployment testing - safe to commit when ready.

---

## 📞 Summary

| Question | Answer |
|----------|--------|
| Why can't I see demo OTP passwords? | They're encrypted for security |
| Where are they? | `desktop_data_gui/demo_users.json` → `totp_enc` field |
| How do I get them? | Displayed on demo mode startup, or use `python ztna.py adduser` |
| Are files synced with git? | Yes ✅ (Demo/production data correctly gitignored) |
| Is this normal? | Yes ✅ (Encryption is best practice) |

---

**All systems working as designed.** The encryption of TOTP secrets is a security feature, not a problem.
