# ZTNA Lab - Production Setup Guide

## Overview

ZTNA Lab supports two operating modes:

### 🧪 **Demo Mode**
- **Purpose:** Testing, learning, demonstrations
- **Users:** 20 pre-made demo users with auto-rotating passwords
- **Security:** Localhost-only, demo credentials, simplified setup
- **Data:** Stored in `desktop_data_gui/`
- **Launcher:** `START_DEMO.bat` or `START_ZTNA_GUI.bat`

### 🚀 **Production Mode**
- **Purpose:** Real-world deployments with actual users
- **Users:** Real user accounts with strong authentication
- **Security:** Production-grade keys, network-ready, full audit
- **Data:** Stored in `production_data/`
- **Launcher:** `START_PRODUCTION.bat` or `START_PRODUCTION_GUI.bat`

---

## Quick Start

### Demo Mode (Already Configured)
```batch
# Just run:
START_DEMO.bat

# Or the original launcher:
START_ZTNA_GUI.bat
```

Demo mode works out of the box with:
- 20 test users (alice, bob, carol, etc.)
- Passwords shown in popup on launch
- All features enabled (MFA, alerts, biometrics)
- Email/SMS notifications if configured in `.env`

### Production Mode (Requires Setup)
```batch
# Step 1: Run the setup wizard
python setup_production.py

# Step 2: Test locally with GUI
START_PRODUCTION_GUI.bat

# Step 3: Deploy server
START_PRODUCTION.bat
```

---

## Production Setup Wizard

The interactive wizard (`setup_production.py`) will guide you through:

### 1. First Admin User
- Create your administrator account
- Set a strong password (min 8 characters)
- Configure admin email
- Generate TOTP secret for authenticator app

### 2. Cryptographic Keys
Automatically generates:
- **JWT Key:** Session token signing (64 hex chars)
- **Admin Key:** Administrator API access (64 hex chars)
- **Session Wrap Key:** Encrypt stored TOTP secrets (64 hex chars)
- **Audit Anchor Key:** Tamper-evident audit chain (64 hex chars)

### 3. Email Configuration (Optional)
Configure SMTP for:
- Email-based MFA (magic link codes)
- Security alert notifications

Supported providers:
- Gmail (smtp.gmail.com:587) - requires app password
- Outlook (smtp-mail.outlook.com:587)
- Office 365 (smtp.office365.com:587)
- Any SMTP server

### 4. SMS Configuration (Optional)
Configure Twilio for:
- SMS security alerts to managers
- Real-time incident notifications

Requirements:
- Twilio account (free trial available)
- Account SID and Auth Token
- Twilio phone number

### 5. Webhook Configuration (Optional)
Configure webhook for:
- Slack channel notifications
- Microsoft Teams alerts
- Discord server messages

### 6. Network Configuration
- Server bind address (0.0.0.0 for network, 127.0.0.1 for localhost)
- Server port (default: 8443)
- Allowed hosts (prevents host header attacks)
- Office/Home network CIDRs (for location-based policies)

---

## Running the Setup Wizard

```batch
python setup_production.py
```

### Wizard Flow

```
╔════════════════════════════════════════════════════════╗
║  ZTNA Lab - Production Setup Wizard                    ║
╚════════════════════════════════════════════════════════╝

▶ First Admin User Setup
  Admin username [admin]: admin
  Admin password (min 8 chars): ********
  Confirm password: ********
  Admin email: admin@company.com
  
  ✓ Admin user 'admin' created
  ℹ TOTP Secret: JBSWY3DPEHPK3PXP
  ℹ Save this secret! You'll need it for your authenticator app.

▶ Cryptographic Key Generation
  ℹ Generating secure random keys for production...
  ✓ All cryptographic keys generated
  ⚠ These keys will be saved to .env.production - keep it secure!

▶ Email Configuration (Optional)
  Do you want to configure email now? [y/N]: y
  
  Common SMTP providers:
    Gmail:   smtp.gmail.com:587
    Outlook: smtp-mail.outlook.com:587
    Office365: smtp.office365.com:587
  
  SMTP host (e.g., smtp.gmail.com): smtp.gmail.com
  SMTP port [587]: 587
  SMTP username/email: notifications@company.com
  SMTP password: ****************
  From email address [notifications@company.com]: 
  Manager email(s) for alerts: manager@company.com,security@company.com

▶ SMS Configuration (Optional)
  Do you want to configure SMS alerts now? [y/N]: y
  
  ℹ Get your Twilio credentials from: https://www.twilio.com/console
  
  Twilio Account SID: ACxxxxxxxxxxxxxxxxxxxx
  Twilio Auth Token: ********************************
  Twilio From Number: +1234567890
  Manager phone(s) for alerts: +1234567890,+9876543210

▶ Webhook Configuration (Optional)
  Do you want to configure webhook alerts now? [y/N]: y
  Webhook URL: https://hooks.slack.com/services/YOUR/WEBHOOK/URL

▶ Network Configuration
  Server bind address [0.0.0.0]: 0.0.0.0
  Server port [8443]: 8443
  Allowed hosts [0.0.0.0:8443]: company.com:8443,10.0.1.100:8443
  
  Do you want to configure office network CIDRs? [y/N]: y
  Office network CIDRs: 10.0.0.0/8,192.168.1.0/24
  Home network CIDRs (optional): 

▶ Writing Production Configuration
  ✓ Configuration saved to: .env.production
  ✓ File permissions set to 0600

▶ Creating User Database
  ✓ User database created: production_data/users.json
  ✓ File permissions set to 0600

▶ Creating Launcher Scripts
  ✓ Demo launcher created: START_DEMO.bat
  ✓ Production launcher created: START_PRODUCTION.bat
  ✓ Production GUI launcher created: START_PRODUCTION_GUI.bat

╔════════════════════════════════════════════════════════╗
║  Setup Complete!                                       ║
╚════════════════════════════════════════════════════════╝

✓ Production environment has been configured successfully!

Next Steps:

1. Test Your Configuration
   Run: START_PRODUCTION_GUI.bat
   This starts the GUI with production config on localhost.

2. Set Up Your Authenticator
   Username: admin
   TOTP Secret: JBSWY3DPEHPK3PXP
   Email: admin@company.com
   Add this secret to Google Authenticator, Authy, etc.

3. Launch Production Server
   Run: START_PRODUCTION.bat
   This starts the ZTNA server in full production mode.

4. Access the System
   Open: https://your-server-address:8443/
   Login with your admin credentials

Important Security Notes:
   • Keep .env.production secure - it contains sensitive keys
   • Back up .env.production in a secure location
   • Configure firewall to allow port 8443
   • Consider using TLS certificates for production
   • Review SECURITY.md for deployment guidelines

Demo Mode is Still Available:
   Run: START_DEMO.bat to use demo mode with 20 test users
```

---

## Generated Files

After running the wizard, you'll have:

### Configuration Files
- `.env.production` - Production environment variables and keys
- `production_data/users.json` - User database (first admin)
- `production_data/` - Production data directory

### Launcher Scripts
- `START_DEMO.bat` - Launch demo mode (20 test users)
- `START_PRODUCTION.bat` - Launch production server
- `START_PRODUCTION_GUI.bat` - Launch production GUI (for testing)

---

## Mode Comparison

| Feature | Demo Mode | Production Mode |
|---------|-----------|-----------------|
| **Users** | 20 pre-made | Real users (create via GUI/CLI) |
| **Passwords** | Auto-rotating, shown in popup | Secure, user-managed |
| **Binding** | 127.0.0.1 (localhost only) | 0.0.0.0 (network-ready) |
| **Data Directory** | `desktop_data_gui/` | `production_data/` |
| **Cryptographic Keys** | Auto-generated local files | Production-grade from .env.production |
| **Audit Chain** | Demo-only anchor | Production external anchor |
| **MFA** | TOTP + Email + Biometric | TOTP + Email + Biometric |
| **Alerts** | ✅ All 10 alert types | ✅ All 10 alert types |
| **Email Notifications** | ✅ If configured in .env | ✅ Configured in .env.production |
| **SMS Notifications** | ✅ If configured in .env | ✅ Configured in .env.production |
| **Webhook Alerts** | ✅ If configured in .env | ✅ Configured in .env.production |
| **TLS/HTTPS** | Self-signed cert | Production cert recommended |
| **Launcher** | START_DEMO.bat | START_PRODUCTION.bat |

---

## Configuration Examples

### .env.production Structure
```bash
# Production Mode
ZTNA_DEMO=0
ZTNA_DATA_DIR=production_data

# Network
ZTNA_HOST=0.0.0.0
ZTNA_PORT=8443
ZTNA_ALLOWED_HOSTS=company.com:8443,10.0.1.100:8443

# Cryptographic Keys (64 hex chars each)
ZTNA_JWT_KEY=abc123...
ZTNA_ADMIN_KEY=def456...
ZTNA_SESSION_WRAP_KEY=ghi789...
ZTNA_AUDIT_ANCHOR_KEY=jkl012...

# SMTP Email
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=notifications@company.com
ZTNA_SMTP_PASS=your-app-password
ZTNA_EMAIL_FROM=noreply@company.com
ZTNA_ALERT_EMAIL_ENABLED=1
ZTNA_ALERT_EMAILS=manager@company.com,security@company.com

# Twilio SMS
ZTNA_ALERT_SMS_ENABLED=1
TWILIO_ACCOUNT_SID=ACxxxx...
TWILIO_AUTH_TOKEN=your-token
TWILIO_FROM_NUMBER=+1234567890
ZTNA_ALERT_PHONES=+1234567890,+9876543210

# Webhook
ZTNA_ALERT_WEBHOOK=https://hooks.slack.com/services/...

# MFA
ZTNA_MFA_METHODS=totp,email,biometric
ZTNA_MFA_REQUIRED_COUNT=1
```

### Demo Mode (.env or START_DEMO.bat)
```bash
# Demo Mode
ZTNA_DEMO=1
ZTNA_DEMO_OTP=1
ZTNA_DATA_DIR=desktop_data_gui
ZTNA_HOST=127.0.0.1
ZTNA_PORT=8443
ZTNA_DEMO_ROTATE_PASSWORDS=1

# Optional: Add notifications even in demo mode
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_PORT=587
# ... (same SMTP/Twilio config as production)
```

---

## Adding More Users in Production

### Via GUI (Manager Console)
1. Launch production mode
2. Login as admin
3. Open Manager Console (Manager/Manager123)
4. Navigate to User Management
5. Click "Add User"

### Via Command Line
```batch
python ztna.py adduser
```

Follow prompts to create new users with roles:
- `admin` - Full system access
- `engineer` - Source code, wiki
- `security` - SIEM, audit logs
- `hr` - Employee records
- `finance` - Financial data
- And more (see ROLES in ztna_lab/03_users_and_devices.py)

---

## Security Best Practices

### Production Deployment

1. **Secure Configuration Files**
   ```batch
   # Windows: Set file permissions
   icacls .env.production /inheritance:r /grant:r %USERNAME%:F
   
   # Linux/Mac:
   chmod 600 .env.production
   chmod 600 production_data/users.json
   ```

2. **Back Up Critical Files**
   - `.env.production` (contains all keys)
   - `production_data/users.json`
   - `production_data/audit.jsonl` (audit chain)
   - `production_data/audit.monotonic` (external anchor)

3. **Firewall Configuration**
   ```batch
   # Windows Firewall: Allow inbound on port 8443
   netsh advfirewall firewall add rule name="ZTNA Lab" dir=in action=allow protocol=TCP localport=8443
   
   # Linux iptables:
   iptables -A INPUT -p tcp --dport 8443 -j ACCEPT
   ```

4. **TLS/HTTPS Certificates**
   - Use Let's Encrypt for free certificates
   - Or generate self-signed for internal use
   - Configure via ZTNA_TLS_CERT and ZTNA_TLS_KEY env vars

5. **Network Isolation**
   - Run ZTNA server on dedicated host
   - Use separate database server if scaling
   - Implement network segmentation

6. **Monitor Audit Logs**
   ```batch
   # View recent audit events
   tail -f production_data/audit.jsonl
   
   # Verify audit chain integrity
   python ztna.py verify
   ```

7. **Regular Updates**
   ```batch
   # Update dependencies
   pip install -r requirements-enterprise.txt --upgrade
   
   # Pull latest code
   git pull origin main
   ```

---

## Troubleshooting

### "Production configuration not found" Error
**Solution:** Run `python setup_production.py` to create `.env.production`

### Can't Connect to Server
**Check:**
1. Firewall rules allow port 8443
2. `ZTNA_HOST` is set correctly (0.0.0.0 for network access)
3. Server is actually running (check logs)

### Email MFA Not Working
**Check:**
1. SMTP credentials are correct
2. For Gmail: Use "App Password", not regular password
3. SMTP port is correct (usually 587 for TLS)
4. Check SMTP logs in terminal output

### SMS Alerts Not Sending
**Check:**
1. Twilio credentials are correct
2. Twilio account has credits (trial has $15)
3. Phone numbers include country code (+1...)
4. `ZTNA_ALERT_SMS_ENABLED=1` in config

### "TOTP Secret Cannot Be Decrypted"
**Problem:** Wrong `ZTNA_SESSION_WRAP_KEY`
**Solution:** Use the same wrap key that encrypted the secrets

### Permission Denied on Audit Files
**Solution:** Ensure the user running ZTNA has write access to production_data/

---

## Migration from Demo to Production

If you've been using demo mode and want to migrate to production:

1. **Back Up Demo Data** (optional)
   ```batch
   xcopy desktop_data_gui desktop_data_gui_backup /E /I
   ```

2. **Run Production Setup**
   ```batch
   python setup_production.py
   ```

3. **Recreate Users**
   - Demo users are NOT migrated automatically
   - Create real users via GUI or CLI
   - Issue new TOTP secrets

4. **Configure Policies**
   - Review access rules in Manager Console
   - Adjust for your production environment

5. **Test Thoroughly**
   - Use `START_PRODUCTION_GUI.bat` to test locally first
   - Verify all features work before deploying

---

## Support & Resources

- **Documentation:** `README.md`, `SECURITY.md`, `MFA_AND_ALERTS_SETUP.md`
- **GitHub:** https://github.com/AZ7cy/ZTNA
- **Issues:** Report bugs or request features on GitHub

---

## Quick Reference

### Commands
```batch
# Setup production
python setup_production.py

# Launch demo mode
START_DEMO.bat

# Launch production GUI (testing)
START_PRODUCTION_GUI.bat

# Launch production server
START_PRODUCTION.bat

# Add user (production)
python ztna.py adduser

# Verify audit chain
python ztna.py verify

# Run tests
python -m pytest tests/
```

### Demo Users
- **Usernames:** alice, bob, carol, dave, erin, frank, grace, henry, ivy, jack, kate, leo, mia, nina, omar, priya, quinn, raj, sara, tom
- **Passwords:** Shown in popup on demo launch (auto-rotating)
- **Manager Console:** Manager / Manager123

### Production Admin
- **Username:** Set during `setup_production.py`
- **Password:** Set during `setup_production.py`
- **TOTP:** Configured in authenticator app
- **Manager Console:** Manager / Ztna123 (default, change in production!)

---

**Remember:** Demo mode is for testing. Production mode is for real deployments. Both support all features (MFA, alerts, biometrics). Choose the mode that fits your use case!
