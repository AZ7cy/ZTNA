# Alerts in Demo vs Production Mode - Complete Guide

## Quick Answer

**Yes! SMS and Email alerts work in BOTH demo and production modes.** ✅

The alert system uses the same code and configuration in both modes. The only differences are:
- **Demo mode** can optionally print alerts to console for testing
- **Production mode** uses production data directory
- Both use the same `.env` or `.env.production` file for SMTP/Twilio settings

## Your Current Configuration

### ✅ Already Configured

**Production Mode** (`.env.production`):
```bash
# Email Alerts
ZTNA_ALERT_EMAIL_ENABLED=1
ZTNA_ALERT_EMAILS=manager@example.com

# SMTP Settings
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=manager@example.com
ZTNA_SMTP_PASS=<gmail-app-password>

# SMS Alerts
ZTNA_ALERT_SMS_ENABLED=1
ZTNA_ALERT_PHONES=+1234567890

# Twilio Settings
TWILIO_ACCOUNT_SID=YOUR_TWILIO_ACCOUNT_SID
TWILIO_AUTH_TOKEN=YOUR_TWILIO_AUTH_TOKEN
TWILIO_FROM_NUMBER=+1234567890
```

**Demo Mode** (`.env`) - Just Updated:
```bash
# Email Alerts - NOW ENABLED
ZTNA_ALERT_EMAIL_ENABLED=1
ZTNA_ALERT_EMAILS=manager@example.com

# SMTP Settings - NOW CONFIGURED
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=manager@example.com
ZTNA_SMTP_PASS=<gmail-app-password>

# SMS Alerts - ALREADY ENABLED
ZTNA_ALERT_SMS_ENABLED=1
ZTNA_ALERT_PHONES=+1234567890

# Twilio Settings - ALREADY CONFIGURED
TWILIO_ACCOUNT_SID=YOUR_TWILIO_ACCOUNT_SID
TWILIO_AUTH_TOKEN=YOUR_TWILIO_AUTH_TOKEN
TWILIO_FROM_NUMBER=+1234567890
```

## How Alerts Work in Each Mode

### Demo Mode (ZTNA_DEMO=1)

**What Happens:**
1. ✅ **Real emails sent** to `manager@example.com` via Gmail SMTP
2. ✅ **Real SMS sent** to `+1234567890` via Twilio
3. ✅ **Alerts appear** in Manager Console GUI
4. ✅ **Optional console logging** (if `ZTNA_DEMO_OTP=1`)
5. ✅ **Webhooks work** (if configured)

**Console Logging Example** (when `ZTNA_DEMO_OTP=1`):
```
==================================================================
🚨 SECURITY ALERT - EMAIL NOTIFICATION
==================================================================
To: manager@example.com
Severity: HIGH
Type: MFA_REPEATED_FAILURES
User: alice
Device: alice-laptop
Details: User failed EMAIL verification 3 times in 5 minutes...
Time: 2024-12-10 14:30:00
==================================================================
```

**Why Console Logging?**
- Helps with debugging during development
- Confirms alert was triggered even if email/SMS fails
- **Does NOT replace** real email/SMS - they still send!

### Production Mode (ZTNA_DEMO=0)

**What Happens:**
1. ✅ **Real emails sent** to `manager@example.com` via Gmail SMTP
2. ✅ **Real SMS sent** to `+1234567890` via Twilio
3. ✅ **Alerts appear** in Manager Console GUI
4. ✅ **Webhooks work** (if configured)
5. ❌ **No console logging** (production = no debug output)

**Production Behavior:**
- Cleaner logs (no debug prints)
- Same alert delivery as demo
- Same code, same infrastructure
- Just different data directory and no demo prints

## Alert Delivery Flow (Both Modes)

```
MFA Event (e.g., 3 failed attempts)
   ↓
28b_mfa_alerts.py detects pattern
   ↓
alert_manager_immediately() called
   ↓
┌─────────────────────────────────────┐
│  1. Store in Database               │
│  2. Publish to GUI Event Bus        │
│  3. Queue Email Notification        │
│  4. Queue SMS Notification          │
│  5. Queue Webhook Notification      │
└─────────────────────────────────────┘
   ↓
┌─────────────┬──────────────┬──────────────┐
│             │              │              │
▼             ▼              ▼              ▼
Email Worker  SMS Worker    Webhook Worker GUI Event
   ↓             ↓              ↓            ↓
📧 Gmail      📱 Twilio     🔔 Slack     🖥️ Manager
   SMTP          SMS           Webhook      Console
   ↓             ↓              ↓            ↓
Your Email    Your Phone    Channel       Alerts Tab
manager@example.com   +1234567890              (Real-time)
gmail.com
```

## Testing Alerts in Both Modes

### Test in Demo Mode

1. **Launch Demo Mode:**
   ```bash
   cd c:\Users\<user>\Downloads\ZTNA\ztna_files
   python ztna.py
   # Select "Demo Mode"
   ```

2. **Trigger Alert:**
   - Launch Employee Portal
   - Login with any demo user
   - Request email MFA code
   - **Enter wrong code 3 times**

3. **What You'll See:**
   - ✅ **Email arrives** at `manager@example.com`
   - ✅ **SMS arrives** at `+1234567890`
   - ✅ **Manager Console** shows alert in Alerts tab
   - ✅ **Console prints** alert details (if `ZTNA_DEMO_OTP=1`)

### Test in Production Mode

1. **Launch Production Mode:**
   ```bash
   cd c:\Users\<user>\Downloads\ZTNA\ztna_files
   python ztna.py
   # Select "Production Mode"
   ```

2. **Add Test Employee:**
   - Manager Console → Users tab
   - Add employee with Email+TOTP+SMS MFA

3. **Trigger Alert:**
   - Launch Employee Portal (or use same GUI)
   - Login with test employee
   - Request email MFA code
   - **Enter wrong code 3 times**

4. **What You'll See:**
   - ✅ **Email arrives** at `manager@example.com`
   - ✅ **SMS arrives** at `+1234567890`
   - ✅ **Manager Console** shows alert in Alerts tab
   - ❌ **No console prints** (production mode)

## Key Differences Summary

| Feature | Demo Mode | Production Mode |
|---------|-----------|-----------------|
| **Email Alerts** | ✅ Real emails sent | ✅ Real emails sent |
| **SMS Alerts** | ✅ Real SMS sent | ✅ Real SMS sent |
| **Webhook Alerts** | ✅ Works | ✅ Works |
| **Manager Console** | ✅ Real-time | ✅ Real-time |
| **Console Logging** | ✅ Optional (debug) | ❌ No debug output |
| **Data Directory** | `desktop_data_gui/` | `production_data/` |
| **Config File** | `.env` | `.env.production` |
| **Demo Users** | ✅ 20 pre-created | ❌ Manager only |
| **Demo OTP Button** | ✅ Enabled | ❌ Disabled |

## Common Misconceptions

### ❌ WRONG: "Demo mode doesn't send real emails/SMS"
**✅ CORRECT:** Demo mode sends real emails and SMS just like production. The word "demo" refers to having pre-created users and demo OTP buttons, NOT fake alerts.

### ❌ WRONG: "I need different configurations for demo vs production alerts"
**✅ CORRECT:** Same alert code, same delivery system. You can use the same email/phone in both modes. Just configure `.env` and `.env.production` with your credentials.

### ❌ WRONG: "Console logging replaces email/SMS in demo mode"
**✅ CORRECT:** Console logging is ADDITIONAL debugging output. Email/SMS still send normally. You can disable console logging and still get alerts.

## Configuration Best Practices

### For Testing (Demo Mode)
```bash
# .env
ZTNA_DEMO=1
ZTNA_DEMO_OTP=1  # Enable console logging for debugging

# Real alerts still enabled
ZTNA_ALERT_EMAIL_ENABLED=1
ZTNA_ALERT_EMAILS=manager@example.com
ZTNA_ALERT_SMS_ENABLED=1
ZTNA_ALERT_PHONES=+1234567890
```

### For Production
```bash
# .env.production
ZTNA_DEMO=0
ZTNA_DEMO_OTP=0  # No debug output in production

# Same real alerts
ZTNA_ALERT_EMAIL_ENABLED=1
ZTNA_ALERT_EMAILS=manager@example.com
ZTNA_ALERT_SMS_ENABLED=1
ZTNA_ALERT_PHONES=+1234567890
```

### For Silent Testing (No Alerts)
If you want to test WITHOUT sending alerts:
```bash
# Temporarily disable alerts
ZTNA_ALERT_EMAIL_ENABLED=0
ZTNA_ALERT_SMS_ENABLED=0
# Alerts still stored in DB and shown in Manager Console
```

## Alert Types That Work in Both Modes

All 7 MFA alert types work identically in both modes:

**HIGH Severity:**
- ✅ MFA_REPEATED_FAILURES
- ✅ MFA_MAX_ATTEMPTS_EXCEEDED

**MEDIUM Severity:**
- ✅ MFA_METHOD_SWITCHING
- ✅ MFA_RATE_LIMITED
- ✅ MFA_UNUSUAL_HOUR

**LOW Severity:**
- ✅ MFA_FIRST_TIME_USE
- ✅ MFA_NEW_METHOD_USED

**Plus existing alerts from 30_enhanced_alerts.py:**
- ✅ OFF_HOURS_ACCESS
- ✅ IMPOSSIBLE_TRAVEL
- ✅ MULTIPLE_DEVICE_ACCESS
- ✅ PRIVILEGE_ESCALATION_ATTEMPT
- ✅ RAPID_RESOURCE_SCANNING

## Verification Checklist

### ✅ Email Alerts Configured
- [x] `ZTNA_ALERT_EMAIL_ENABLED=1` in `.env` (demo)
- [x] `ZTNA_ALERT_EMAIL_ENABLED=1` in `.env.production` (production)
- [x] `ZTNA_ALERT_EMAILS=manager@example.com` in both
- [x] SMTP settings configured with Gmail app password

### ✅ SMS Alerts Configured
- [x] `ZTNA_ALERT_SMS_ENABLED=1` in `.env` (demo)
- [x] `ZTNA_ALERT_SMS_ENABLED=1` in `.env.production` (production)
- [x] `ZTNA_ALERT_PHONES=+1234567890` in both
- [x] Twilio credentials configured

### ✅ Manager Console
- [x] Alerts tab available automatically
- [x] No configuration needed
- [x] Works in both demo and production

## Troubleshooting

### Alerts Not Received in Demo Mode

**Check:**
1. `ZTNA_ALERT_EMAIL_ENABLED=1` in `.env`?
2. `ZTNA_ALERT_SMS_ENABLED=1` in `.env`?
3. SMTP/Twilio credentials correct?
4. Check spam folder for emails?
5. Twilio account has credits?
6. Console shows alert was triggered?

### Alerts Not Received in Production Mode

**Check:**
1. `ZTNA_ALERT_EMAIL_ENABLED=1` in `.env.production`?
2. `ZTNA_ALERT_SMS_ENABLED=1` in `.env.production`?
3. SMTP/Twilio credentials in `.env.production`?
4. Launched with production mode selected?
5. Check Manager Console → Alerts tab (should still show)

### Console Logging Not Showing

**This is expected in production mode!**
- Production mode: `ZTNA_DEMO=0` → No console logging
- Demo mode: `ZTNA_DEMO_OTP=1` → Console logging enabled
- **Alerts still send** even without console logging

## Summary

**To answer your question directly:**

**Q: Do SMS and email work for both demo and production mode?**

**A: YES! ✅** SMS and email alerts work identically in both modes:

- **Demo Mode:** ✅ Real emails + Real SMS + Optional console logging + Manager Console
- **Production Mode:** ✅ Real emails + Real SMS + Manager Console (no console logging)

**Your configuration is now complete** for both modes:
- ✅ Email alerts: `manager@example.com`
- ✅ SMS alerts: `+1234567890`
- ✅ Works in BOTH demo and production mode
- ✅ Manager Console shows alerts in both modes
- ✅ Same code, same infrastructure, same reliability

**The only difference is:**
- Demo mode may print alert details to console for debugging
- Production mode has cleaner logs without debug prints
- **Both modes send real emails and SMS!**

You're all set! 🎉
