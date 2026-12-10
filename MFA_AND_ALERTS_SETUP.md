# ZTNA - Extended MFA & Alert Notifications Setup Guide

## 🎯 New Features

This enhanced ZTNA system includes:

### Multi-Factor Authentication (MFA)
- **Email Verification** - 6-digit codes sent via email
- **Biometric Authentication** - Fingerprint/Windows Hello/Touch ID
- **TOTP** - Time-based one-time passwords (existing feature)

### Alert Notifications
- **Email Alerts** - Security alerts sent to managers via email
- **SMS Alerts** - Critical alerts via Twilio SMS
- **Webhook Alerts** - Integration with Slack, Teams, Discord

### Enhanced Alert Detection
- **Off-Hours Access** - Detect access outside allowed hours
- **Impossible Travel** - Location changes faster than possible
- **Multiple Device Access** - Same user, different devices rapidly
- **Privilege Escalation** - Attempts to access higher privilege resources
- **Brute Force** - Multiple failed login attempts (enhanced)
- **Lateral Movement** - Cross-segment access attempts (enhanced)

---

## 📦 Installation

### 1. Install Required Packages

```bash
pip install -r requirements-enterprise.txt
```

This installs:
- `twilio` - For SMS alerts
- `pillow` - For image processing (GUI logos)
- All existing dependencies

### 2. Copy Configuration Template

```bash
copy .env.example .env
```

Or create `.env` manually in the `ztna_files` directory.

---

## 🔧 Configuration

### Email MFA & Alerts (SMTP)

#### Gmail Setup

1. **Enable 2-Step Verification** in your Google Account
2. **Generate App Password:**
   - Go to https://myaccount.google.com/apppasswords
   - Create a new app password for "ZTNA"
   - Copy the 16-character password

3. **Configure `.env`:**
```ini
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=your.email@gmail.com
ZTNA_SMTP_PASS=abcd efgh ijkl mnop
ZTNA_EMAIL_FROM=your.email@gmail.com

ZTNA_ALERT_EMAIL_ENABLED=1
ZTNA_ALERT_EMAILS=manager@company.com,security@company.com
```

#### Outlook/Office 365 Setup

```ini
ZTNA_SMTP_HOST=smtp-mail.outlook.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=your.email@outlook.com
ZTNA_SMTP_PASS=your_password
ZTNA_EMAIL_FROM=your.email@outlook.com
```

#### Other SMTP Servers

```ini
ZTNA_SMTP_HOST=mail.yourcompany.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=alerts@yourcompany.com
ZTNA_SMTP_PASS=your_password
```

### SMS Alerts (Twilio)

1. **Sign up for Twilio:** https://www.twilio.com/try-twilio
2. **Get Your Credentials:**
   - Account SID: From Twilio Console > Account > Settings
   - Auth Token: From Twilio Console > Account > API credentials
   - Phone Number: Buy a number or use trial number

3. **Configure `.env`:**
```ini
ZTNA_ALERT_SMS_ENABLED=1

TWILIO_ACCOUNT_SID=your_account_sid_here
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_FROM_NUMBER=+1234567890

ZTNA_ALERT_PHONES=+1234567890,+0987654321
```

**Note:** Trial accounts can only send to verified numbers.

### Webhook Alerts (Slack/Teams/Discord)

#### Slack Setup

1. **Create Incoming Webhook:**
   - Go to https://api.slack.com/apps
   - Create a new app > Incoming Webhooks
   - Activate and create webhook URL

2. **Configure `.env`:**
```ini
ZTNA_ALERT_WEBHOOK=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

#### Microsoft Teams Setup

1. **Add Incoming Webhook connector** to your Teams channel
2. Copy the webhook URL

```ini
ZTNA_ALERT_WEBHOOK=https://your-domain.webhook.office.com/webhookb2/...
```

#### Discord Setup

1. **Server Settings > Integrations > Webhooks**
2. Create webhook and copy URL

```ini
ZTNA_ALERT_WEBHOOK=https://discord.com/api/webhooks/...
```

### Biometric Authentication

**Windows Hello (Windows 10/11):**
- Automatically detected if Windows Hello is configured
- No additional setup required
- Users can enable it in their ZTNA profile

**Touch ID (macOS):**
- Automatically detected on MacBooks with Touch ID
- No additional setup required

**Fingerprint Scanners (Linux):**
- Currently not supported in this release
- Coming in future updates

---

## 🚀 Usage

### For Employees

#### Email MFA

1. Sign in with username and password
2. Choose "Email Verification" from MFA method dropdown
3. Click "Send Code"
4. Check your email (username@company.local)
5. Enter the 6-digit code
6. Code expires in 10 minutes

#### Biometric MFA

1. Sign in with username and password
2. Choose "Biometric" from MFA method dropdown
3. Windows Hello / Touch ID prompt appears
4. Verify with fingerprint or face
5. Access granted immediately

#### TOTP MFA (Existing)

1. Sign in with username and password
2. Enter TOTP code from authenticator app
3. Access granted

### For Managers

#### Viewing Alerts

1. Open Manager Console
2. Go to "SIEM Dashboard" tab
3. View all security alerts in real-time
4. Alerts are color-coded by severity:
   - 🔴 **CRITICAL** - Red
   - 🟠 **HIGH** - Orange
   - 🟡 **MEDIUM** - Yellow
   - 🔵 **LOW** - Blue

#### Email/SMS Notifications

- Managers receive instant notifications for:
  - **CRITICAL** alerts - Always notified
  - **HIGH** alerts - Always notified
  - **MEDIUM** alerts - If configured
  - **LOW** alerts - Logged only (no notification)

#### Alert Types

| Alert Type | Severity | Description |
|------------|----------|-------------|
| **OFF_HOURS_ACCESS** | MEDIUM | Access outside allowed hours |
| **IMPOSSIBLE_TRAVEL** | CRITICAL | Location change too fast |
| **RAPID_LOCATION_CHANGE** | HIGH | Location change < 1 hour |
| **MULTIPLE_DEVICE_ACCESS** | HIGH | 3+ devices in 5 minutes |
| **RAPID_DEVICE_SWITCH** | MEDIUM | Different device < 1 minute |
| **PRIVILEGE_ESCALATION_ATTEMPT** | HIGH | Admin access after grant |
| **REPEATED_ACCESS_ATTEMPTS** | MEDIUM | 3+ denials in 5 minutes |
| **ADMIN_ACCESS_ATTEMPT** | MEDIUM | Admin resource attempt |
| **BRUTE_FORCE_SUSPECTED** | HIGH | 3+ failed logins |
| **SEGMENT_VIOLATION** | MEDIUM | Cross-segment access |

---

## 🧪 Testing

### Test Email MFA (Without SMTP)

If SMTP is not configured, codes are printed to console:

```
==================================================================
📧 EMAIL VERIFICATION CODE (SMTP not configured)
==================================================================
User: alice
Email: alice@company.local
Code: 123456
Valid for: 10 minutes
==================================================================
```

### Test SMS Alerts (Without Twilio)

If Twilio is not configured, messages are printed to console:

```
======================================================================
📱 SECURITY ALERT - SMS NOTIFICATION
======================================================================
To: +1234567890
Message: ZTNA HIGH Alert: OFF_HOURS_ACCESS - User: alice, Device: laptop-alice
======================================================================
```

### Test Email Alerts (Without SMTP)

```
======================================================================
🚨 SECURITY ALERT - EMAIL NOTIFICATION
======================================================================
To: manager@company.com
Severity: HIGH
Type: IMPOSSIBLE_TRAVEL
User: alice
Device: laptop-alice
Details: Location changed from office to home in 0.1h (requires 300 km/h)
Time: 2024-12-08 15:30:45
======================================================================
```

### Trigger Test Alerts

#### Off-Hours Access
1. Access a resource outside allowed hours
2. Example: Access `admin-panel` at 11 PM (allowed 9 AM - 6 PM)

#### Impossible Travel
1. Login from "office" location
2. Within 1 hour, login from "home" location
3. Alert triggers if distance/time ratio > 800 km/h

#### Multiple Device Access
1. Login from `laptop-alice`
2. Within 5 minutes, login from `byod-alice`
3. Within 5 minutes, login from third device

#### Privilege Escalation
1. Access a normal resource (e.g., `wiki`)
2. Immediately try to access admin resource (e.g., `admin-panel`)
3. Alert triggers if attempted within 2 minutes

---

## 🔒 Security Best Practices

### Production Deployment

1. **Never use demo mode in production**
   ```ini
   ZTNA_DEMO=0
   ```

2. **Use strong SMTP passwords**
   - Use app-specific passwords
   - Never share SMTP credentials

3. **Secure Twilio credentials**
   - Rotate Auth Token regularly
   - Use environment variables, not `.env` file in production

4. **Limit alert recipients**
   - Only send to authorized managers
   - Use role-based email groups

5. **Monitor alert volume**
   - Too many alerts = alert fatigue
   - Tune detection thresholds

### Email Security

- **Use TLS/STARTTLS** (port 587, not 25)
- **Enable 2FA** on email account
- **Use app-specific passwords**
- **Monitor for breaches**

### SMS Security

- **Verify phone numbers** before adding
- **Use Twilio's fraud detection**
- **Set spending limits** in Twilio console
- **Monitor SMS usage**

---

## ❓ Troubleshooting

### Email MFA Not Working

**Problem:** "SMTP not configured" message

**Solution:**
- Check `.env` file exists in `ztna_files` directory
- Verify SMTP credentials are correct
- Test SMTP with:
  ```python
  python -c "import smtplib; smtplib.SMTP('smtp.gmail.com', 587)"
  ```

**Problem:** "Authentication failed"

**Solution:**
- Use app-specific password, not regular password
- Enable "Less secure app access" (not recommended)
- Check firewall/antivirus blocking SMTP

### SMS Alerts Not Working

**Problem:** "Twilio library not installed"

**Solution:**
```bash
pip install twilio
```

**Problem:** "Invalid Auth Token"

**Solution:**
- Verify `TWILIO_AUTH_TOKEN` in `.env`
- Check Twilio console for correct token
- Regenerate token if compromised

**Problem:** "Unable to send SMS"

**Solution:**
- Verify phone number format: `+1234567890`
- Check Twilio account balance
- Verify number is not blocked

### Biometric Not Working

**Problem:** "Biometric authentication not available"

**Solution (Windows):**
- Open Settings > Accounts > Sign-in options
- Set up Windows Hello
- Configure PIN first, then fingerprint/face

**Solution (macOS):**
- Open System Preferences > Touch ID
- Add fingerprint
- Ensure Terminal has permission

**Problem:** "Biometric verification failed"

**Solution:**
- Try again (may be sensor issue)
- Re-enroll biometric
- Check system biometric settings

### Alerts Not Triggering

**Problem:** No alerts in Manager Console

**Solution:**
- Check alert detection is enabled
- Verify actions trigger alert conditions
- Check database: `select * from security_alerts;`
- Review logs for errors

**Problem:** Email alerts not received

**Solution:**
- Check spam/junk folder
- Verify `ZTNA_ALERT_EMAIL_ENABLED=1`
- Check `ZTNA_ALERT_EMAILS` is set
- Test SMTP configuration

---

## 📊 Monitoring

### Check Alert Statistics

```python
# In Python console
import ztna
print(ztna.ALERT_STATS)
# Output: {'sent': 42, 'failed': 3, 'last_error': 'SMTP timeout'}
```

### View Recent Alerts

```sql
-- In SQLite console
SELECT datetime(ts, 'unixepoch') as time, severity, kind, user, details 
FROM security_alerts 
ORDER BY ts DESC 
LIMIT 10;
```

### Monitor Email Queue

```python
# In Python console
import ztna
print(f"Queue size: {ztna.ALERT_NOTIFICATION_QUEUE.qsize()}")
print(f"Worker alive: {ztna._alert_worker_thread.is_alive()}")
```

---

## 🔄 Updates & Maintenance

### Rotate Credentials

**SMTP Password:**
1. Generate new app password
2. Update `.env` with new password
3. Restart ZTNA

**Twilio Auth Token:**
1. Go to Twilio Console > Settings > API Credentials
2. Rotate Auth Token
3. Update `.env`
4. Restart ZTNA

### Update Email Recipients

Edit `.env`:
```ini
ZTNA_ALERT_EMAILS=new-manager@company.com,security-team@company.com
```

Restart ZTNA for changes to take effect.

### Disable Alerts Temporarily

```ini
ZTNA_ALERT_EMAIL_ENABLED=0
ZTNA_ALERT_SMS_ENABLED=0
```

---

## 🆘 Support

For issues or questions:

1. Check this documentation first
2. Review logs in console output
3. Check `.env` configuration
4. Test with demo mode (without credentials)
5. Review ZTNA documentation

---

## 📝 Changelog

**Version 2.0 - MFA & Alerts Update**
- ✅ Added email verification MFA
- ✅ Added biometric authentication (Windows Hello/Touch ID)
- ✅ Added email alert notifications
- ✅ Added SMS alert notifications (Twilio)
- ✅ Added webhook alert notifications
- ✅ Added off-hours access detection
- ✅ Added impossible travel detection
- ✅ Added multiple device access detection
- ✅ Added privilege escalation detection
- ✅ Enhanced brute force detection
- ✅ User data now includes email addresses
- ✅ Automatic password rotation (demo mode)

---

**Last Updated:** December 2024
