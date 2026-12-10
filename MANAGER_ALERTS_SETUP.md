# Manager Alerts Setup Guide

## Overview
The ZTNA system now includes comprehensive security alerts for managers, including MFA-specific alerts. Managers can receive alerts via:

- 📧 **Email** - Detailed HTML alerts with color-coded severity
- 📱 **SMS** - Short text alerts via Twilio
- 🔔 **Webhooks** - Slack/Teams/Discord notifications
- 🖥️ **Manager Console** - Real-time alerts in the GUI

## MFA Alert Types

### 🔴 HIGH Severity Alerts

#### MFA_REPEATED_FAILURES
**Trigger:** User fails MFA verification 3+ times in 5 minutes
**Indicates:** Possible brute force attack or account compromise
**Example:**
```
User failed EMAIL verification 3 times in 5 minutes.
This may indicate a brute force attack or account compromise.
```

#### MFA_MAX_ATTEMPTS_EXCEEDED
**Trigger:** User exceeds 3 verification attempts for a code
**Indicates:** Incorrect code entry, compromise, or technical issues
**Example:**
```
User exceeded maximum verification attempts for SMS.
Code has been invalidated.
This may indicate incorrect code, account compromise, or technical issues.
```

### 🟡 MEDIUM Severity Alerts

#### MFA_METHOD_SWITCHING
**Trigger:** User attempts 2+ different MFA methods within 60 seconds
**Indicates:** Possible MFA bypass attempt
**Example:**
```
User attempted 2 different MFA methods (email, sms) within 60 seconds.
This may indicate an MFA bypass attempt.
```

#### MFA_RATE_LIMITED
**Trigger:** User requests multiple codes in short time (hit rate limit)
**Indicates:** Automated attack or user confusion
**Example:**
```
User was rate limited on EMAIL code requests.
Multiple codes requested in short time.
This may indicate an automated attack or user confusion.
```

#### MFA_UNUSUAL_HOUR
**Trigger:** MFA verification completed between 1 AM - 5 AM
**Indicates:** Access outside normal hours (may be legitimate)
**Example:**
```
User completed TOTP verification at 03:00, which is outside normal business hours.
Verify this is legitimate access.
```

### 🔵 LOW Severity Alerts (Informational)

#### MFA_FIRST_TIME_USE
**Trigger:** User's first ever MFA verification
**Indicates:** New user onboarding
**Example:**
```
User completed their first EMAIL verification.
This is informational - verify user was onboarded correctly.
```

#### MFA_NEW_METHOD_USED
**Trigger:** User uses a new MFA method for the first time
**Indicates:** User configured new MFA method
**Example:**
```
User completed SMS verification for the first time.
Previously used methods: email, totp.
Verify this is expected.
```

## Configuration

### 1. Email Alerts

Add to `.env.production`:

```bash
# Enable email alerts
ZTNA_ALERT_EMAIL_ENABLED=1

# Email recipients (comma-separated)
ZTNA_ALERT_EMAILS=manager@company.com,security@company.com

# SMTP settings (already configured for MFA)
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=puja280106@gmail.com
ZTNA_SMTP_PASS=your_app_password

# From address
ZTNA_EMAIL_FROM=ztna-alerts@company.com
```

**Email Features:**
- ✅ HTML formatted with color-coded severity
- ✅ Detailed alert information in a table
- ✅ Emoji indicators (🚨 CRITICAL, 🔴 HIGH, ⚠️ MEDIUM, ℹ️ LOW)
- ✅ Responsive design
- ✅ Plain text fallback

### 2. SMS Alerts

Add to `.env.production`:

```bash
# Enable SMS alerts
ZTNA_ALERT_SMS_ENABLED=1

# Phone numbers to alert (comma-separated with country codes)
ZTNA_ALERT_PHONES=+1234567890,+9876543210

# Twilio settings (already configured for MFA)
TWILIO_ACCOUNT_SID=YOUR_TWILIO_ACCOUNT_SID
TWILIO_AUTH_TOKEN=YOUR_TWILIO_AUTH_TOKEN
TWILIO_FROM_NUMBER=+1234567890
```

**SMS Features:**
- ✅ Short messages (160 char limit)
- ✅ Severity indicators (!, !!, !!!)
- ✅ Essential information only
- ✅ Immediate delivery

**SMS Format:**
```
ZTNA HIGH!!: MFA REPEATED FAILURES | User:alice | User failed EMAIL verification 3 times...
```

### 3. Webhook Alerts (Slack/Teams/Discord)

Add to `.env.production`:

```bash
# Webhook URL for alerts
ZTNA_ALERT_WEBHOOK=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

**Supported Platforms:**
- Slack (native format)
- Microsoft Teams
- Discord
- Any webhook-compatible service

**Webhook Payload:**
```json
{
  "severity": "HIGH",
  "kind": "MFA_REPEATED_FAILURES",
  "user": "alice",
  "device": "alice-laptop",
  "details": "User failed EMAIL verification 3 times...",
  "timestamp": 1234567890,
  "time_formatted": "2024-12-10 14:30:00",
  "text": "🚨 ZTNA HIGH Alert: MFA Repeated Failures - User: alice",
  "attachments": [...]
}
```

### 4. Manager Console Alerts

Alerts automatically appear in Manager Console:

1. **Alerts Tab** - Real-time alert feed
2. **Alert Badge** - Unread count indicator
3. **Alert Details** - Click to view full details
4. **Alert Actions** - Mark as read, investigate, dismiss

**No configuration needed** - works automatically!

## Alert Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│  MFA EVENT (e.g., 3 failed email verifications)                 │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  28b_mfa_alerts.py detects pattern                              │
│  - Tracks attempt history                                       │
│  - Checks thresholds                                           │
│  - Determines severity                                         │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  alert_manager_immediately() called                             │
│  1. Stores alert in database                                   │
│  2. Publishes to GUI event bus                                 │
│  3. Queues notifications                                       │
└───────────────────────────┬─────────────────────────────────────┘
                            │
              ┌─────────────┼─────────────┐
              │             │             │
              ▼             ▼             ▼
     ┌────────────┐  ┌──────────┐  ┌───────────┐
     │   Email    │  │   SMS    │  │  Webhook  │
     │  Worker    │  │  Worker  │  │  Worker   │
     └────────────┘  └──────────┘  └───────────┘
              │             │             │
              ▼             ▼             ▼
     ┌────────────┐  ┌──────────┐  ┌───────────┐
     │  Manager   │  │ Manager  │  │   Slack   │
     │   Email    │  │  Phone   │  │  Channel  │
     └────────────┘  └──────────┘  └───────────┘
                            │
                            ▼
              ┌─────────────────────────┐
              │  Manager Console GUI    │
              │  - Alert appears        │
              │  - Badge updates        │
              │  - Sound/notification   │
              └─────────────────────────┘
```

## Testing Alert Configuration

### Test Email Alerts

1. **Enable email alerts** in `.env.production`:
   ```bash
   ZTNA_ALERT_EMAIL_ENABLED=1
   ZTNA_ALERT_EMAILS=your_email@example.com
   ```

2. **Trigger a test alert** by failing MFA 3 times:
   - Launch Employee Portal
   - Enter username/password
   - Request email code
   - Enter wrong code 3 times
   - Manager receives HIGH severity alert

3. **Check email** for:
   - Subject: "🔴 ZTNA HIGH Alert: Mfa Repeated Failures"
   - HTML formatted message
   - Alert details in table

### Test SMS Alerts

1. **Enable SMS alerts** in `.env.production`:
   ```bash
   ZTNA_ALERT_SMS_ENABLED=1
   ZTNA_ALERT_PHONES=+1234567890
   ```

2. **Trigger a test alert** (same as email test)

3. **Check phone** for SMS:
   - "ZTNA HIGH!!: MFA REPEATED FAILURES | User:testuser | ..."

### Test Webhook Alerts

1. **Create a Slack webhook**:
   - Go to Slack → Apps → Incoming Webhooks
   - Create new webhook
   - Copy webhook URL

2. **Add to `.env.production`**:
   ```bash
   ZTNA_ALERT_WEBHOOK=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
   ```

3. **Trigger test alert**

4. **Check Slack channel** for formatted message

### Test Manager Console

1. **Launch Manager Console**
   - Run `python ztna.py` → Production Mode
   - Login: Ztna / Ztna123

2. **Go to Alerts tab**
   - Should see real-time alerts

3. **Trigger test alert** (fail MFA 3 times in Employee Portal)

4. **Verify in Manager Console**:
   - Alert appears immediately
   - Badge shows "1" unread
   - Alert details visible

## Demo Mode Testing

For testing without real email/SMS delivery:

```bash
# .env.production
DEMO=1
# or
ZTNA_DEMO_OTP=1
```

**What happens:**
- Alerts still stored in database
- Alerts appear in Manager Console
- Email/SMS printed to console instead of sent
- Webhook still fires (if configured)

**Console output example:**
```
==================================================================
🚨 SECURITY ALERT - EMAIL NOTIFICATION
==================================================================
To: manager@company.com
Severity: HIGH
Type: MFA_REPEATED_FAILURES
User: alice
Device: alice-laptop
Details: User failed EMAIL verification 3 times in 5 minutes...
Time: 2024-12-10 14:30:00
==================================================================
```

## Alert Statistics

View MFA statistics in Python console or via Manager Console:

```python
# Get stats for specific user
stats = get_mfa_stats_for_user("alice")
# Returns:
# {
#   "total_attempts": 15,
#   "successful": 12,
#   "failed": 3,
#   "methods_used": {"email", "totp", "sms"},
#   "last_attempt": 1234567890,
#   "last_attempt_formatted": "2024-12-10 14:30:00"
# }

# Get overall MFA summary
summary = get_mfa_stats_summary()
# Returns:
# {
#   "total_users": 10,
#   "total_attempts": 150,
#   "successful": 145,
#   "failed": 5,
#   "success_rate": 96.67,
#   "recent_attempts_1h": 25,
#   "active_users": 8
# }
```

## Alert Thresholds (Customizable)

Edit `ztna_lab/28b_mfa_alerts.py` to customize:

```python
# Alert after N failed attempts
MFA_FAILED_ATTEMPTS_THRESHOLD = 3  # Default: 3

# Within X seconds
MFA_FAILED_ATTEMPTS_WINDOW = 300  # Default: 300 (5 minutes)

# Rapid method switching window
MFA_MULTIPLE_METHODS_WINDOW = 60  # Default: 60 (1 minute)
```

## Notification Delivery Status

Check alert delivery status:

```python
from ztna import ALERT_STATS

print(ALERT_STATS)
# {
#   "sent": 45,
#   "failed": 2,
#   "last_error": "SMTP connection timeout"
# }
```

## Troubleshooting

### Emails Not Received

✅ **Check SMTP configuration**:
   ```bash
   # Verify settings in .env.production
   ZTNA_SMTP_HOST=smtp.gmail.com
   ZTNA_SMTP_PORT=587
   ZTNA_SMTP_USER=puja280106@gmail.com
   ZTNA_SMTP_PASS=your_app_password
   ```

✅ **Check email recipients**:
   ```bash
   ZTNA_ALERT_EMAILS=your_email@example.com
   ```

✅ **Check spam folder**

✅ **Enable email alerts**:
   ```bash
   ZTNA_ALERT_EMAIL_ENABLED=1
   ```

✅ **Check console logs** for errors

### SMS Not Received

✅ **Check Twilio configuration**:
   ```bash
   TWILIO_ACCOUNT_SID=YOUR_TWILIO_ACCOUNT_SID
   TWILIO_AUTH_TOKEN=YOUR_TWILIO_AUTH_TOKEN
   TWILIO_FROM_NUMBER=+1234567890
   ```

✅ **Check phone numbers** (must include country code):
   ```bash
   ZTNA_ALERT_PHONES=+1234567890
   ```

✅ **Enable SMS alerts**:
   ```bash
   ZTNA_ALERT_SMS_ENABLED=1
   ```

✅ **Verify Twilio account has credits**

✅ **Check Twilio dashboard** for delivery status

### Webhooks Not Firing

✅ **Check webhook URL**:
   ```bash
   ZTNA_ALERT_WEBHOOK=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
   ```

✅ **Verify webhook is active** in Slack/Teams/Discord

✅ **Check console logs** for HTTP errors

✅ **Test webhook manually**:
   ```bash
   curl -X POST -H 'Content-Type: application/json' \
        -d '{"text":"Test alert"}' \
        YOUR_WEBHOOK_URL
   ```

### No Alerts in Manager Console

✅ **Restart Manager Console** after configuration changes

✅ **Check Alerts tab** (not Sign-in Requests tab)

✅ **Trigger test alert** (fail MFA 3 times)

✅ **Check database** for stored alerts:
   ```bash
   sqlite3 production_data/ztna_lab.sqlite3
   SELECT * FROM alerts ORDER BY ts DESC LIMIT 10;
   ```

## Best Practices

### 📧 Email Alerts
- **Who:** Security team, IT managers
- **Severity:** All levels (LOW, MEDIUM, HIGH, CRITICAL)
- **Response time:** Within 1 hour for HIGH, immediate for CRITICAL

### 📱 SMS Alerts
- **Who:** On-call security personnel only
- **Severity:** HIGH and CRITICAL only (avoid alert fatigue)
- **Response time:** Immediate

### 🔔 Webhook Alerts
- **Who:** Security team Slack/Teams channel
- **Severity:** MEDIUM, HIGH, CRITICAL
- **Response time:** As monitored by team

### 🖥️ Manager Console
- **Who:** All managers with console access
- **Severity:** All levels
- **Response time:** Reviewed during normal work hours

## Example Alert Scenarios

### Scenario 1: Brute Force Attack
**Trigger:** User "alice" fails EMAIL verification 5 times in 3 minutes

**Alerts Generated:**
1. **HIGH**: MFA_REPEATED_FAILURES (after 3 failures)
2. Email sent to security team
3. SMS sent to on-call manager
4. Alert appears in Manager Console

**Manager Action:**
1. Review alert in Manager Console
2. Check if Alice is experiencing issues (call/email)
3. If suspicious, disable account temporarily
4. Review audit log for other anomalies

### Scenario 2: MFA Bypass Attempt
**Trigger:** User "bob" tries EMAIL, then SMS, then TOTP within 60 seconds

**Alerts Generated:**
1. **MEDIUM**: MFA_METHOD_SWITCHING
2. Email sent to security team
3. Alert appears in Manager Console

**Manager Action:**
1. Review user's recent activity
2. Check if Bob recently changed MFA settings
3. Contact Bob to verify legitimate activity
4. Monitor for continued suspicious behavior

### Scenario 3: Off-Hours Access
**Trigger:** User "charlie" completes TOTP verification at 2:30 AM

**Alerts Generated:**
1. **MEDIUM**: MFA_UNUSUAL_HOUR
2. Email sent to security team
3. Alert appears in Manager Console

**Manager Action:**
1. Check if Charlie works night shifts
2. Verify no other suspicious activity
3. If unexpected, contact Charlie
4. Consider implementing time-based access rules

## Security Recommendations

1. **Enable all alert channels** for redundancy
2. **Monitor alerts daily** in Manager Console
3. **Review alert statistics** weekly
4. **Adjust thresholds** based on false positive rate
5. **Document alert responses** for audit trail
6. **Test alert system** monthly
7. **Keep contact information** up to date
8. **Train managers** on alert triage
9. **Integrate with SIEM** via webhook if available
10. **Review and update** alert rules quarterly

## Summary

✅ **MFA alerts implemented** - 7 alert types covering security scenarios
✅ **Multi-channel delivery** - Email, SMS, Webhook, GUI
✅ **Configurable thresholds** - Customize for your environment
✅ **Real-time monitoring** - Immediate alert generation
✅ **Detailed logging** - All MFA events tracked
✅ **Statistics available** - User and system-wide metrics
✅ **Demo mode support** - Test without real delivery
✅ **Production ready** - Integrated with existing alert system

**Next Steps:**
1. Configure email recipients in `.env.production`
2. Enable alerts: `ZTNA_ALERT_EMAIL_ENABLED=1`
3. Test with failed MFA attempts
4. Monitor Manager Console Alerts tab
5. Adjust thresholds as needed
