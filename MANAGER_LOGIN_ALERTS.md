# Manager Console Login Alerts

## Overview

The ZTNA system now monitors ALL Manager Console login attempts and sends real-time alerts for both successful and failed logins. This provides critical visibility into who is accessing your administrative interface.

## Alert Types

### 🔴 CRITICAL Severity

#### MANAGER_BRUTE_FORCE
**Trigger:** 3+ failed login attempts in 5 minutes  
**Indicates:** Brute force attack on Manager Console  
**Sends:** ✅ Email + ✅ SMS + ✅ Webhook + ✅ GUI  

**Example:**
```
Manager Console brute force detected: 3 failed login attempts in 5 minutes.
Attempted usernames: admin, root, Ztna.
This may indicate an unauthorized access attempt.
```

**Immediate Actions Required:**
- Check if legitimate user having issues
- Block IP if external attack
- Review audit logs for attack pattern
- Consider changing manager credentials

### 🔴 HIGH Severity

#### MANAGER_LOGIN_FAILED
**Trigger:** Any failed login attempt  
**Indicates:** Invalid credentials entered  
**Sends:** ✅ Email + ✅ SMS + ✅ Webhook + ✅ GUI  

**Example:**
```
Failed login attempt to Manager Console with username 'admin'.
Invalid credentials provided.
```

**Actions:**
- Review if legitimate user forgot password
- Check for suspicious username attempts
- Monitor for repeated failures (brute force)

### 🟡 MEDIUM Severity

#### MANAGER_LOGIN_SUCCESS
**Trigger:** Successful login to Manager Console  
**Indicates:** Administrative access granted  
**Sends:** ✅ Email + ✅ SMS + ✅ Webhook + ✅ GUI  

**Example:**
```
Manager Console login successful for user 'Ztna'.
Full administrative access granted.
```

**Actions:**
- Verify authorized access
- Review time of login (unusual hours?)
- Monitor subsequent administrative actions

#### MANAGER_LOGIN_UNUSUAL_HOUR
**Trigger:** Successful login between midnight and 6 AM  
**Indicates:** Off-hours administrative access  
**Sends:** ✅ Email + ✅ SMS + ✅ Webhook + ✅ GUI  

**Example:**
```
Manager Console login at 02:00 by user 'Ztna'.
This is outside normal business hours (7 AM - 11 PM).
Verify this is authorized administrative access.
```

**Actions:**
- Confirm manager works night shift or is on-call
- Check if emergency maintenance required
- Verify no unauthorized access

## How It Works

### Every Manager Login Attempt

**Failed Login:**
```
1. User enters wrong credentials
   ↓
2. track_manager_login_attempt(username, False)
   ↓
3. detect_manager_brute_force() checks if 3+ failures in 5 min
   ├─ Yes → CRITICAL alert: MANAGER_BRUTE_FORCE
   └─ No → Continue
   ↓
4. alert_manager_immediately("HIGH", "MANAGER_LOGIN_FAILED", ...)
   ↓
5. Email + SMS + GUI + Webhook notifications sent
   ↓
6. Manager receives alerts on all channels
```

**Successful Login:**
```
1. User enters correct credentials
   ↓
2. track_manager_login_attempt(username, True)
   ↓
3. detect_manager_unusual_hour(username) checks time
   ├─ 00:00-06:00 → MEDIUM alert: MANAGER_LOGIN_UNUSUAL_HOUR
   └─ Other → Continue
   ↓
4. alert_manager_immediately("MEDIUM", "MANAGER_LOGIN_SUCCESS", ...)
   ↓
5. Email + SMS + GUI + Webhook notifications sent
   ↓
6. Manager receives alerts on all channels
```

## Configuration

### ✅ Already Configured!

Your alerts are already set up:
- **Email:** puja280106@gmail.com
- **SMS:** +1234567890
- **Demo Mode:** `.env` configured
- **Production Mode:** `.env.production` configured

No additional configuration needed!

## Alert Thresholds

You can customize in `ztna_lab/28b_mfa_alerts.py`:

```python
# Alert after N failed manager login attempts
MANAGER_FAILED_LOGIN_THRESHOLD = 3  # Default: 3

# Within X seconds
MANAGER_FAILED_LOGIN_WINDOW = 300  # Default: 300 (5 minutes)
```

## Testing

### Test Failed Login Alert

1. **Launch Demo or Production Mode:**
   ```bash
   cd c:\Users\Puja\Downloads\ZTNA\ztna_files
   python ztna.py
   ```

2. **Try Wrong Password:**
   - Manager Console opens automatically
   - Enter username: "admin" (wrong)
   - Enter password: anything
   - Click "Sign in to manager console"

3. **Check Your Alerts:**
   - 📧 Email: "🔴 ZTNA HIGH Alert: Manager Login Failed"
   - 📱 SMS: "ZTNA HIGH!!: MANAGER LOGIN FAILED | User:admin | ..."
   - 🖥️ Manager Console: (Can't see since login failed, but stored in DB)

### Test Successful Login Alert

1. **Launch Mode:**
   ```bash
   python ztna.py
   ```

2. **Login Correctly:**
   - Username: **Ztna**
   - Password: **Ztna123**
   - Click "Sign in to manager console"

3. **Check Your Alerts:**
   - 📧 Email: "🟡 ZTNA MEDIUM Alert: Manager Login Success"
   - 📱 SMS: "ZTNA MEDIUM!: MANAGER LOGIN SUCCESS | User:Ztna | ..."
   - 🖥️ Manager Console → Alerts tab: See the alert

### Test Brute Force Alert

1. **Try Wrong Password 3 Times:**
   - Launch Manager Console
   - Enter wrong credentials
   - Click sign in → Failed
   - Enter wrong credentials again
   - Click sign in → Failed
   - Enter wrong credentials third time
   - Click sign in → Failed

2. **Check Your Alerts:**
   - 📧 Email: "🚨 ZTNA CRITICAL Alert: Manager Brute Force"
   - 📱 SMS: "ZTNA CRITICAL!!!: MANAGER BRUTE FORCE | ..."
   - Alert: "Manager Console brute force detected: 3 failed login attempts..."

### Test Unusual Hour Alert

1. **Login at 2 AM** (or change system clock)
2. **Check Alert:**
   - 🟡 MEDIUM: MANAGER_LOGIN_UNUSUAL_HOUR
   - "Manager Console login at 02:00..."

## Alert Examples

### Email Example (Failed Login)

```
Subject: 🔴 ZTNA HIGH Alert: Manager Login Failed

ZTNA Security Alert
════════════════════════════════════════════════════════

Severity:    HIGH
Alert Type:  Manager Login Failed
User:        admin
Device:      manager-desktop
Time:        2024-12-10 14:30:00

Details:
Failed login attempt to Manager Console with username 'admin'.
Invalid credentials provided.

Please review this alert immediately in the ZTNA Manager Console.
════════════════════════════════════════════════════════
```

### SMS Example (Successful Login)

```
ZTNA MEDIUM!: MANAGER LOGIN SUCCESS | User:Ztna | 
Manager Console login successful for user 'Ztna'. Full administrative access granted.
```

### Email Example (Brute Force)

```
Subject: 🚨 ZTNA CRITICAL Alert: Manager Brute Force

ZTNA Security Alert
════════════════════════════════════════════════════════

Severity:    CRITICAL
Alert Type:  Manager Brute Force
User:        admin, root, manager
Device:      manager-desktop
Time:        2024-12-10 14:35:00

Details:
Manager Console brute force detected: 5 failed login attempts in 5 minutes.
Attempted usernames: admin, root, manager.
This may indicate an unauthorized access attempt.

🚨 IMMEDIATE ACTION REQUIRED 🚨
════════════════════════════════════════════════════════
```

## Statistics

Get manager login statistics:

```python
from ztna import get_manager_login_stats

stats = get_manager_login_stats()
# Returns:
# {
#   "total_attempts": 25,
#   "successful": 20,
#   "failed": 5,
#   "success_rate": 80.0,
#   "recent_attempts_1h": 3
# }
```

## Security Benefits

### 1. Immediate Threat Detection
- ✅ Know instantly when someone tries to access Manager Console
- ✅ Detect brute force attacks in real-time
- ✅ Monitor successful logins for verification

### 2. Forensic Trail
- ✅ All login attempts logged in audit trail
- ✅ Email/SMS records provide external audit
- ✅ Timeline of access attempts available

### 3. Off-Hours Monitoring
- ✅ Alerted to unusual hour access
- ✅ Verify night/weekend administrative work
- ✅ Catch unauthorized access during off-hours

### 4. Multi-Channel Redundancy
- ✅ Email + SMS + GUI + Webhook
- ✅ Can't miss critical admin access events
- ✅ Alerts persist even if one channel fails

## Response Procedures

### CRITICAL: MANAGER_BRUTE_FORCE

**Immediate Actions:**
1. ✅ Check if legitimate manager forgot password
2. ✅ Review attempted usernames (admin, root = suspicious)
3. ✅ Check source IP if available
4. ✅ Consider blocking IP temporarily
5. ✅ Change manager credentials if confirmed attack
6. ✅ Review audit logs for other suspicious activity

**Follow-up:**
- Document the incident
- Review security policies
- Consider adding rate limiting to GUI
- Train team on strong passwords

### HIGH: MANAGER_LOGIN_FAILED

**Immediate Actions:**
1. ✅ Check if expected (legitimate user typo)
2. ✅ Monitor for repeated failures
3. ✅ Note username attempted
4. ✅ Check time of attempt

**Follow-up:**
- If legitimate user: assist with password reset
- If suspicious: monitor for escalation

### MEDIUM: MANAGER_LOGIN_SUCCESS

**Immediate Actions:**
1. ✅ Verify login was by authorized manager
2. ✅ Check time of login (unusual hours?)
3. ✅ Monitor subsequent administrative actions
4. ✅ Confirm expected activity

**Follow-up:**
- Normal administrative work: no action needed
- Unexpected login: investigate further
- Off-hours: verify authorized

### MEDIUM: MANAGER_LOGIN_UNUSUAL_HOUR

**Immediate Actions:**
1. ✅ Contact manager to verify legitimate access
2. ✅ Check if emergency maintenance scheduled
3. ✅ Verify no suspicious administrative actions
4. ✅ Confirm manager works off-hours

**Follow-up:**
- If legitimate: document reason
- If suspicious: investigate and potentially revoke session

## Integration with Existing Alerts

Manager login alerts work seamlessly with:

**MFA Alerts (7):**
- MFA_REPEATED_FAILURES
- MFA_MAX_ATTEMPTS_EXCEEDED
- MFA_METHOD_SWITCHING
- MFA_RATE_LIMITED
- MFA_UNUSUAL_HOUR
- MFA_FIRST_TIME_USE
- MFA_NEW_METHOD_USED

**Enhanced Security Alerts (10):**
- IMPOSSIBLE_TRAVEL
- MULTIPLE_DEVICE_ACCESS
- RAPID_LOCATION_CHANGE
- PRIVILEGE_ESCALATION_ATTEMPT
- OFF_HOURS_ACCESS
- RAPID_DEVICE_SWITCH
- REPEATED_ACCESS_ATTEMPTS
- ADMIN_ACCESS_ATTEMPT
- RAPID_RESOURCE_SCANNING
- FIRST_TIME_SENSITIVE_ACCESS

**Manager Alerts (4):** ← NEW!
- MANAGER_BRUTE_FORCE (CRITICAL)
- MANAGER_LOGIN_FAILED (HIGH)
- MANAGER_LOGIN_SUCCESS (MEDIUM)
- MANAGER_LOGIN_UNUSUAL_HOUR (MEDIUM)

**Total:** 21 alert types, all with Email + SMS + GUI + Webhook

## Files Modified

- ✅ `ztna_lab/25_gui_manager.py` - Added alerts to _signin() method
- ✅ `ztna_lab/28b_mfa_alerts.py` - Added manager login tracking and detection

## Demo vs Production

**Both modes send real alerts!**

- **Demo Mode:**
  - Manager credentials: Ztna / Ztna123
  - Alerts sent to: puja280106@gmail.com + +1234567890
  - Console logging enabled (optional debug)

- **Production Mode:**
  - Manager credentials: Ztna / Ztna123 (change in production!)
  - Alerts sent to: puja280106@gmail.com + +1234567890
  - No console logging

## Best Practices

### 1. Monitor All Manager Logins
- ✅ Review successful login alerts
- ✅ Verify expected administrative access
- ✅ Investigate unexpected logins immediately

### 2. Respond to Failed Attempts Quickly
- ✅ 1 failure: Note and monitor
- ✅ 2 failures: Check if legitimate user needs help
- ✅ 3+ failures: Potential attack - investigate immediately

### 3. Document Off-Hours Access
- ✅ Maintain schedule of on-call managers
- ✅ Document emergency maintenance windows
- ✅ Verify all off-hours access

### 4. Regular Security Reviews
- ✅ Review manager login statistics weekly
- ✅ Check for unusual patterns
- ✅ Update manager credentials periodically

### 5. Test Alert Delivery
- ✅ Test monthly with intentional failed login
- ✅ Verify email and SMS delivery
- ✅ Confirm Manager Console displays alerts

## Troubleshooting

### Not Receiving Alerts

**Check Configuration:**
```bash
# In .env or .env.production
ZTNA_ALERT_EMAIL_ENABLED=1
ZTNA_ALERT_EMAILS=puja280106@gmail.com
ZTNA_ALERT_SMS_ENABLED=1
ZTNA_ALERT_PHONES=+1234567890
```

**Check SMTP/Twilio:**
- Gmail credentials correct?
- Twilio account active?
- Check spam folder for emails

**Check Logs:**
```bash
# Look for alert messages in console
# "Manager Console login failed: username=..."
# "Manager Console login successful: username=..."
```

### Alerts Not in Manager Console

- Restart Manager Console
- Go to Alerts tab (not Sign-in Requests)
- Alerts stored in database even if GUI not open

## Summary

✅ **ALL Manager Console access attempts now generate alerts**

**Every login attempt triggers:**
- ✅ Email notification to puja280106@gmail.com
- ✅ SMS notification to +1234567890
- ✅ Real-time alert in Manager Console GUI
- ✅ Webhook to Slack/Teams (if configured)
- ✅ Audit log entry
- ✅ Brute force detection

**Security Coverage:**
- ✅ Failed login attempts (HIGH)
- ✅ Successful logins (MEDIUM)
- ✅ Brute force attacks (CRITICAL)
- ✅ Off-hours access (MEDIUM)

**You now have complete visibility into all Manager Console access!** 🎉
