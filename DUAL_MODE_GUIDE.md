# ZTNA Dual-Mode Quick Reference

## Overview
Your ZTNA system now supports **two modes** with a GUI mode selector:
- **Demo Mode**: 20 test users, plaintext passwords, localhost testing
- **Production Mode**: Real users, encrypted credentials, production-ready

## Starting the System

### Method 1: Using the GUI Launcher (Recommended)
```bash
START_ZTNA_GUI.bat
```
or
```bash
python ztna.py gui
```

This will show a **Mode Selector Dialog** where you can choose:
- 🧪 **Demo Mode** - For testing and development
- 🚀 **Production Mode** - For real deployments

### Method 2: Direct Mode Selection (Advanced)
- **Demo Mode Only**: `START_DEMO.bat`
- **Production Mode Only**: Set environment variables in `.env.production`

## Demo Mode Credentials

### Manager Console (Both Modes)
- **Username**: `Ztna`
- **Password**: `Ztna123`
- **URL**: http://127.0.0.1:8443/manager

### Employee Portal (Demo Mode)
When you launch **Demo Mode**, a popup will automatically display **all 20 test users** with their:
- Username
- **Plaintext password** (not hashed!)
- Role
- TOTP secret

**Example Demo Users:**
```
alice      role=engineer     password=abc123xyz...         TOTP=JBSWY3DPEHPK3PXP
bob        role=manager      password=def456uvw...         TOTP=HXDMVJECJJWSRB3H
...and 18 more
```

You can copy all credentials from the popup and test any user.

## Production Mode Credentials

### Manager Console
- **Username**: `Ztna`
- **Password**: `Ztna123`
- **URL**: http://127.0.0.1:8443/manager

### Employee Portal
- **Username**: `reviewer`
- **Password**: `demo-password`
- **Email**: manager@example.com
- **Role**: admin

**For TOTP code (while testing on localhost):**
1. Enter username and password
2. Click **"Generate demo code"** button (enabled for localhost testing)
3. The TOTP code will be automatically filled

**For production deployment** (not localhost), you would:
- Use an authenticator app (Google Authenticator, Authy, etc.)
- Set `ZTNA_DEMO_OTP=0` in `.env.production` to disable the demo code button

## Key Differences

| Feature | Demo Mode | Production Mode |
|---------|-----------|-----------------|
| **User Count** | 20 test users | Only users you create |
| **Password Display** | Plaintext in popup | Hidden (encrypted) |
| **Data Directory** | `desktop_data_gui/` | `production_data/` |
| **TOTP Helper** | Enabled | Enabled (localhost only) |
| **Config File** | Environment vars | `.env.production` |
| **Network Binding** | 127.0.0.1:8443 | Configurable via setup |
| **Email/SMS Alerts** | Test mode | Real Twilio/SMTP |

## Production Setup

If you need to **reset or reconfigure production**:

```bash
python setup_production.py
```

This interactive wizard will guide you through:
1. Creating an admin user
2. Generating encryption keys
3. Configuring SMTP (email MFA & alerts)
4. Configuring Twilio (SMS alerts)
5. Setting network binding and allowed hosts

**Current Production Configuration:**
- SMTP: smtp.gmail.com:587 (manager@example.com)
- Twilio: +1234567890
- Bind: 127.0.0.1:8443
- Allowed Hosts: 127.0.0.1:8443, localhost:8443

## Testing Both Modes

### Test Demo Mode
1. Launch with `START_ZTNA_GUI.bat`
2. Select "Demo Mode"
3. Note the popup with **plaintext passwords**
4. Test Manager Console: http://127.0.0.1:8443/manager (Ztna/Ztna123)
5. Test Employee Portal with any user from the popup

### Test Production Mode
1. Launch with `START_ZTNA_GUI.bat`
2. Select "Production Mode"
3. Test Manager Console: http://127.0.0.1:8443/manager (Ztna/Ztna123)
4. Test Employee Portal: reviewer/demo-password + "Generate demo code"

## Troubleshooting

### "Audit chain corrupt" Error
Production audit files got corrupted. Reset them:
```bash
reset_production_audit.bat
```

### "Authentication failed" in Production
1. Verify password: `demo-password`
2. Use "Generate demo code" button for TOTP (localhost testing)
3. Check logs in `production_data/ztna_lab.sqlite3`

### Mode Selector Not Showing
- Production mode is only available if `.env.production` exists
- Run `setup_production.py` first to create production config

### Password Reset Needed
```bash
python reset_production_password.py
```

## Files Reference

### Demo Mode Files
- `desktop_data_gui/demo_users.json` - 20 test users
- `desktop_data_gui/ztna_lab.sqlite3` - Demo state database
- `desktop_data_gui/audit.jsonl` - Demo audit log

### Production Mode Files
- `.env.production` - Production configuration
- `production_data/users.json` - Real users (encrypted)
- `production_data/ztna_lab.sqlite3` - Production state
- `production_data/audit.jsonl` - Production audit log

## Security Notes

⚠️ **Demo Mode Security:**
- Plaintext passwords are stored in memory and displayed
- Only use on localhost for testing
- Never expose demo mode to the network

✅ **Production Mode Security:**
- Passwords hashed with scrypt (N=32768, r=8, p=1)
- TOTP secrets encrypted with Fernet
- Audit chain cryptographically signed
- MFA enforced (TOTP + Email)

## Next Steps

For **localhost testing**: Current setup is perfect - both modes work with TOTP helper enabled.

For **real production deployment**:
1. Disable TOTP helper: Edit `.env.production`, set `ZTNA_DEMO_OTP=0`
2. Configure network binding: Update `ZTNA_SERVER_BIND` in `.env.production`
3. Set up SSL certificates: Add `ZTNA_TLS_CERT` and `ZTNA_TLS_KEY`
4. Test MFA with real authenticator apps
5. Configure alerting thresholds and webhooks

---

**Everything is now working!** 🎉
- Mode selector ✓
- Demo plaintext passwords ✓
- Production authentication ✓
- TOTP helper (localhost) ✓
