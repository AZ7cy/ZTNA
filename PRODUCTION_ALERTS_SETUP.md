# ZTNA Production Alerts Setup Guide

## Overview
ZTNA has a comprehensive security alert system that sends real-time notifications via email and SMS when security events occur. The system monitors:

- ✅ **User Logins** - All successful authentication events
- ✅ **Failed Attempts** - Multiple failed login attempts
- ✅ **Out-of-Hours Access** - Logins outside business hours
- ✅ **Geographic Anomalies** - Login from impossible locations (travel speed)
- ✅ **Multi-Device Access** - Concurrent sessions from different devices
- ✅ **MFA Events** - Step-up MFA required, biometric failures
- ✅ **Device Posture** - Security posture violations
- ✅ **Access Exceptions** - Request approval/denial
- ✅ **Audit Integrity** - Tamper detection

## Configuration Status

| Channel | Status | Issue |
|---------|--------|-------|
| Email (Gmail) | ⚠️ Needs Password | ZTNA_SMTP_PASS is empty |
| SMS (Twilio) | ⚠️ Trial Account | Need to verify recipient phone number |

---

## STEP 1: Configure Gmail App Password (for Email Alerts)

### Why App Password?
Gmail no longer allows regular passwords for SMTP. You must generate a unique 16-character app password.

### Steps:

1. **Enable 2-Step Verification** (required for app passwords)
   - Go to [myaccount.google.com](https://myaccount.google.com)
   - Click **Security** (left sidebar)
   - Scroll to "How you sign in to Google" → **2-Step Verification**
   - Follow prompts to enable 2FA

2. **Generate App Password**
   - Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
   - Select **Mail** and **Windows Computer**
   - Click **Generate**
   - Google will show a 16-character password (spaces will be included)

3. **Copy the Password** (without spaces)
   - Example: `kqry wxyz abcd efgh` → `kqrywxyzabcdefgh`

4. **Update `.env.production`**
   ```ini
   ZTNA_SMTP_HOST=smtp.gmail.com
   ZTNA_SMTP_PORT=587
   ZTNA_SMTP_USER=manager@example.com
   ZTNA_SMTP_PASS=kqrywxyzabcdefgh
   ZTNA_EMAIL_FROM=manager@example.com
   ZTNA_ALERT_EMAIL_ENABLED=1
   ZTNA_ALERT_EMAILS=manager@example.com
   ```

5. **Test Email Alerts**
   ```bash
   python test_production_alerts.py
   ```

---

## STEP 2: Configure Twilio SMS Alerts

### Current Issue
Your Twilio account is in **Trial mode**, which restricts SMS delivery to:
- ✅ Verified sender phone numbers
- ❌ Arbitrary recipient numbers (unless verified)

### Option A: Verify Phone Number in Twilio (Recommended for Testing)

1. Go to [twilio.com/console](https://www.twilio.com/console)
2. Navigate to **Phone Numbers** → **Verified Caller IDs**
3. Add your alert phone number: `+910000000000`
4. Twilio will send a verification code via SMS
5. Confirm the code in the console

**After verification, SMS will work to that number.**

### Option B: Upgrade to Production Account

1. Go to [twilio.com/console/account/settings](https://www.twilio.com/console/account/settings)
2. Click **Upgrade** (bottom of page)
3. Complete account upgrade (requires credit card)
4. No phone verification needed after upgrade

### Option C: Configure a Twilio Sender ID (from Your Credentials)

The Twilio credentials you provided include a **Kiro API key**. This is separate from your SMS account:

```
SID for Kiro: <twilio-api-key-sid>
Client Secret: <twilio-api-key-secret>
```

This appears to be for Kiro's platform, not Twilio SMS. For SMS alerts, verify the recipient phone.

---

## Verifying Phone Number for Trial Account

### Quick Path:
1. Keep your current Twilio credentials (already valid)
2. Add `+910000000000` to Verified Caller IDs in Twilio console
3. Confirm SMS code when Twilio sends it
4. Update `.env.production`:
   ```ini
   ZTNA_ALERT_SMS_ENABLED=1
   TWILIO_ACCOUNT_SID=<twilio-account-sid>
   TWILIO_AUTH_TOKEN=<twilio-auth-token>
   TWILIO_FROM_NUMBER=+1234567890
   ZTNA_ALERT_PHONES=+910000000000
   ```
5. Test SMS:
   ```bash
   python test_production_alerts.py
   ```

---

## STEP 3: Testing Alert Delivery

Run the test script to verify everything is working:

```bash
cd c:\Users\<user>\Downloads\ZTNA\ZTNA\ztna_files
python test_production_alerts.py
```

Expected output:
```
✅ Email delivery: WORKING
✅ SMS delivery: WORKING
```

---

## STEP 4: Enable Alerts in Manager Console

Once configured, the **Alerts** tab in the Manager Console will show:

1. **Alert Dashboard**
   - Real-time security alerts
   - Severity classification (LOW, MEDIUM, HIGH, CRITICAL)
   - User, device, and event details
   - Timeline view

2. **Actions**
   - Mark as reviewed
   - Report as false alarm
   - Confirm as incident (auto sign-out user)

3. **Email/SMS Delivery**
   - Critical and High severity alerts sent immediately
   - Medium/Low sent periodically in digest
   - Customizable recipients

---

## Security Alert Types

### Authentication Events
- 🟢 **USER_LOGIN**: Successful authentication
- 🔴 **FAILED_LOGIN**: N failed attempts (N = 1, 2, 3+)
- 🟠 **OUT_OF_HOURS**: Login outside business hours
- 🟠 **GEOGRAPHIC_ANOMALY**: Impossible travel detected
- 🟠 **MULTI_DEVICE**: Concurrent sessions detected

### MFA Events
- 🔴 **MFA_STEP_UP**: MFA verification required
- 🔴 **BIOMETRIC_FAILURE**: Face/biometric verification failed
- 🟡 **TOTP_EXPIRED**: TOTP backup codes running low

### Device & Posture
- 🔴 **DEVICE_POSTURE_VIOLATION**: Security posture degraded
- 🔴 **DEVICE_BLOCKED**: Device revoked/blocked
- 🟡 **HEALTH_SCORE_LOW**: Device health below threshold

### Access Control
- 🔴 **ACCESS_DENIED**: Policy-based access denial
- 🟡 **EXCEPTION_REQUESTED**: User requesting access exception
- 🟡 **EXCEPTION_APPROVED**: Manager approved exception
- 🟡 **EXCEPTION_DENIED**: Manager denied exception

### Audit & Integrity
- 🔴 **AUDIT_ANOMALY**: Unusual audit pattern
- 🔴 **CLOCK_SKEW**: System time changed suspiciously
- 🔴 **TAMPER_DETECTED**: Audit log inconsistency

---

## Configuration Reference

### Email Settings (.env.production)
```ini
ZTNA_SMTP_HOST=smtp.gmail.com          # Gmail SMTP server
ZTNA_SMTP_PORT=587                     # Gmail TLS port
ZTNA_SMTP_USER=manager@example.com    # Gmail address
ZTNA_SMTP_PASS=YOUR_APP_PASSWORD       # 16-char app password (NOT your Gmail password!)
ZTNA_EMAIL_FROM=manager@example.com   # Sender address
ZTNA_ALERT_EMAIL_ENABLED=1             # 1=enabled, 0=disabled
ZTNA_ALERT_EMAILS=manager@example.com # Comma-separated recipients
```

### SMS Settings (.env.production)
```ini
ZTNA_ALERT_SMS_ENABLED=1                           # 1=enabled, 0=disabled
TWILIO_ACCOUNT_SID=<twilio-account-sid>
TWILIO_AUTH_TOKEN=<twilio-auth-token>
TWILIO_FROM_NUMBER=+1234567890                      # Your Twilio number
ZTNA_ALERT_PHONES=+910000000000                     # Comma-separated recipients
```

### Alert Tuning
```ini
ZTNA_MAX_TRAVEL_SPEED=800              # km/h - triggers geographic anomaly
ZTNA_MULTI_DEVICE_WINDOW=300           # seconds - concurrent session detection
```

---

## Viewing Alerts in Manager Console

1. Start production mode: `START_PRODUCTION_GUI.bat`
2. Manager login: **Ztna / Ztna123**
3. Click **Alerts** tab
4. See real-time security events with:
   - Severity indicators
   - User and device context
   - Detailed explanation
   - Action buttons (Confirm, Mark Reviewed, etc.)

---

## Troubleshooting

### "SMTP Authentication failed"
- Verify you're using an **App Password**, not your Gmail password
- Check for spaces in the password (remove them)
- Ensure 2FA is enabled on Gmail account

### "Twilio: Invalid template name"
- Trial account SMS restrictions
- Verify your phone number in Twilio console
- Or upgrade account to production

### Alerts not appearing
- Check `.env.production` is loaded (not `.env`)
- Verify `ZTNA_ALERT_EMAIL_ENABLED=1` and/or `ZTNA_ALERT_SMS_ENABLED=1`
- Run `test_production_alerts.py` to verify delivery
- Check Manager Console **Alerts** tab

### No test emails received
- Check Gmail spam folder
- Whitelist `manager@example.com` if behind corporate email
- Verify recipient address in `ZTNA_ALERT_EMAILS`

---

## Next Steps

1. ✅ Update `.env.production` with Gmail app password
2. ✅ Verify phone number in Twilio (or upgrade account)
3. ✅ Run `test_production_alerts.py`
4. ✅ Check alerts in Manager Console
5. ✅ Test by triggering events (failed login, etc.)
