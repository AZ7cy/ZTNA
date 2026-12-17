# ZTNA Production Alerts - Quick Start

## Status Summary

Your ZTNA production system is configured with **Email and SMS alerts** enabled. Two setup steps remain:

| Component | Status | Action Required | Time |
|-----------|--------|-----------------|------|
| **Email (Gmail)** | ⚠️ Pending Gmail App Password | Add app password to `.env.production` | 5 min |
| **SMS (Twilio)** | ⚠️ Trial Account - Phone Verification Needed | Verify phone in Twilio console | 2 min |
| **Manager Console** | ✅ Ready | View alerts in Manager Console | Now |

---

## STEP 1: Gmail App Password (5 minutes)

### Why?
Gmail requires a **16-character app password**, not your regular password.

### How:

1. Go to https://myaccount.google.com/security
2. Enable **2-Step Verification** (if not already enabled)
3. Go to https://myaccount.google.com/apppasswords
4. Select **Mail** and **Windows Computer**
5. Click **Generate**
6. Copy the 16-character password (remove spaces)

### Update Config:

Edit `.env.production` and find:
```ini
ZTNA_SMTP_PASS=
```

Replace with your app password:
```ini
ZTNA_SMTP_PASS=kqrywxyzabcdefgh
```

**Save the file. That's it!**

---

## STEP 2: Twilio Phone Verification (2 minutes)

### Why?
Twilio Trial accounts can only send SMS to **verified** phone numbers.

### How:

1. Go to https://www.twilio.com/console/
2. Click **Phone Numbers** → **Verified Caller IDs**
3. Click **Add a Caller ID**
4. Enter: `+910000000000`
5. Wait for verification SMS from Twilio
6. Enter the code in the console to confirm

### That's All!
Once verified, SMS alerts will work immediately. No code changes needed.

---

## Test Your Configuration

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

## View Alerts in Manager Console

1. Run: `START_PRODUCTION_GUI.bat`
2. Manager login: `Ztna / Ztna123`
3. Click **Alerts** tab
4. You'll see real-time security events:
   - User logins
   - Failed attempts
   - Out-of-hours access
   - Geographic anomalies
   - MFA step-ups
   - Device posture issues

---

## What You'll Receive

### Email Alerts
Detailed security reports sent to: `manager@example.com`

**Examples:**
- "Failed Login: 3 attempts from 192.168.1.100 in 60 seconds"
- "Out-of-Hours Access: Employee1 login at 2:45 AM (outside business hours)"
- "Geographic Anomaly: Login from India, then US in 20 minutes"

### SMS Alerts
Quick notifications to: `+910000000000`

**Examples:**
- "ZTNA: Employee1 failed login (3 attempts)"
- "ZTNA: Out-of-hours access detected"
- "ZTNA: Geographic anomaly - India to US in 20 min"

---

## Configuration Files (Already Set)

`.env.production` currently has:

```ini
# Email
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=manager@example.com
ZTNA_SMTP_PASS=                    # ← ADD YOUR APP PASSWORD HERE
ZTNA_EMAIL_FROM=manager@example.com
ZTNA_ALERT_EMAIL_ENABLED=1
ZTNA_ALERT_EMAILS=manager@example.com

# SMS
ZTNA_ALERT_SMS_ENABLED=1
TWILIO_ACCOUNT_SID=<twilio-account-sid>
TWILIO_AUTH_TOKEN=<twilio-auth-token>
TWILIO_FROM_NUMBER=+1234567890
ZTNA_ALERT_PHONES=+910000000000
```

---

## Troubleshooting

### "SMTP Authentication failed"
→ You didn't use an **App Password** (Gmail requires this)
→ Get one: https://myaccount.google.com/apppasswords

### "Twilio: Invalid template name"
→ Phone number not verified in Twilio
→ Verify here: https://www.twilio.com/console/phone-numbers/verified-callerids

### "No test emails received"
→ Check Gmail spam folder
→ Verify ZTNA_SMTP_PASS is correct (no spaces)
→ Run: `python test_production_alerts.py` to debug

### "No test SMS received"
→ Phone number not verified in Twilio
→ Or account might have expired trial credit
→ See verification step above

---

## Security Alerts Explained

| Alert Type | Severity | Trigger |
|------------|----------|---------|
| USER_LOGIN | LOW | Any successful login |
| FAILED_LOGIN | HIGH | 3+ failures in 60 sec |
| OUT_OF_HOURS | MEDIUM | Login outside 9 AM - 6 PM |
| GEO_ANOMALY | HIGH | Impossible travel (>800 km/h) |
| MULTI_DEVICE | MEDIUM | Same user on 2+ devices simultaneously |
| MFA_STEP_UP | MEDIUM | MFA verification required |
| DEVICE_POSTURE | CRITICAL | Device security degraded |
| ACCESS_DENIED | LOW | Policy blocked request |
| EXCEPTION_REQUESTED | MEDIUM | User requesting manual approval |

---

## Next Steps

1. ✅ Add Gmail app password to `.env.production` (STEP 1 above)
2. ✅ Verify phone in Twilio console (STEP 2 above)
3. ✅ Run `python test_production_alerts.py` to test both channels
4. ✅ Check Manager Console **Alerts** tab
5. ✅ Test by triggering events (failed login, etc.)

---

## Questions?

- **Gmail help:** https://support.google.com/accounts/answer/185833
- **Twilio help:** https://www.twilio.com/docs/sms
- **ZTNA alerts:** See `PRODUCTION_ALERTS_SETUP.md`
