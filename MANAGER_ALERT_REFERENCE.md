# ZTNA Manager Console - Alert Reference Card

**Quick reference for reviewer (System Administrator)**

---

## 🎯 Manager Console Access

| Setting | Value |
|---------|-------|
| **URL** | https://localhost:8443 (or your server IP) |
| **Username** | Ztna |
| **Password** | Ztna123 |
| **Mode** | Production (no demo data) |
| **Tab** | Alerts (shows real-time events) |

---

## 📊 Alert Severity Levels

| Level | Icon | Color | Action | Examples |
|-------|------|-------|--------|----------|
| **CRITICAL** | 🚨 | RED | Immediate | Device blocked, audit tampering, audit failures |
| **HIGH** | 🔴 | RED | Within 1 hour | Failed login (3+), MFA failure, device posture violation |
| **MEDIUM** | 🟠 | ORANGE | Within 4 hours | Out-of-hours access, geographic anomaly, multi-device |
| **LOW** | 🟡 | YELLOW | Daily digest | Regular login, exceptions requested, manager actions |

---

## 📧 You'll Receive Alerts At

- **Email:** manager@example.com (once you add Gmail app password)
- **SMS:** +910000000000 (once you verify in Twilio)
- **Manager Console:** Always, in real-time

---

## 🔍 Common Alerts Explained

### 1. USER_LOGIN (LOW) 🟢
```
Time: 2024-12-17 09:15
User: Employee1
Device: LAPTOP-XYZ
IP: 192.168.1.50
Message: Successful authentication
Action: INFO - Normal activity
```
✅ **What to do:** Nothing - normal event logged

---

### 2. FAILED_LOGIN (HIGH) 🔴
```
Time: 2024-12-17 14:30
User: Employee1
Device: LAPTOP-ABC
IP: 192.168.1.100
Message: 3 failed attempts in 60 seconds
Action: Account temporarily locked
```
⚠️ **What to do:**
- Contact Employee1 - may have forgotten password
- Check if from known device/location
- If suspicious: Mark as "Confirm incident" to sign out user

---

### 3. OUT_OF_HOURS (MEDIUM) 🟠
```
Time: 2024-12-17 02:45
User: Employee1
Device: LAPTOP-XYZ
IP: 192.168.1.50
Message: Login at 2:45 AM (outside business hours)
Location: Home
Action: INFO - Unusual time window
```
⚠️ **What to do:**
- Check if Employee1 was on-call
- If unauthorized: Mark as "Confirm incident" + revoke sessions
- Or mark as "False alarm" if expected

---

### 4. GEOGRAPHIC_ANOMALY (MEDIUM) 🟠
```
Time: 2024-12-17 15:30
User: Employee1
Previous: New Delhi, India (15:00)
Current: London, UK (15:30)
Message: Impossible travel - 7,000 km in 30 min
Action: Geographic impossibility detected
```
🔴 **LIKELY COMPROMISED**
- **Immediate actions:**
  1. Click "Confirm incident" (signs out all sessions)
  2. SMS/email: "Your account was compromised. Contact admin."
  3. Force password reset
  4. Check access logs for suspicious activity
  5. Review MFA logs

---

### 5. MULTI_DEVICE (MEDIUM) 🟠
```
Time: 2024-12-17 10:15
User: Employee1
Device 1: LAPTOP-XYZ (192.168.1.50) - Logged in since 09:00
Device 2: PHONE-ABC (192.168.1.75) - Logged in now
Message: Concurrent sessions from 2 devices detected
Action: Both sessions active - policy allows up to 4
```
⚠️ **What to do:**
- Usually OK (user on laptop and phone)
- But if from different continents: suspicious
- If 5+ devices: likely compromised

---

### 6. MFA_STEP_UP (MEDIUM) 🟠
```
Time: 2024-12-17 11:00
User: Employee1
Resource: exec-reports (sensitive)
MFA Required: Yes
Message: MFA verification step-up required
Action: User must pass MFA to access resource
```
✅ **What to do:** Nothing - policy working as designed

---

### 7. DEVICE_POSTURE_VIOLATION (HIGH) 🔴
```
Time: 2024-12-17 13:45
User: Employee1
Device: LAPTOP-XYZ
Issue: BitLocker disabled, Defender off
Health Score: 25% (was 95%)
Message: Device security posture degraded
Action: User blocked from sensitive resources
```
🔴 **IMMEDIATE ACTION:**
1. Contact Employee1 immediately
2. Device needs security update
3. Require: Antivirus enabled + Full disk encryption
4. Only then can access sensitive resources

---

### 8. ACCESS_DENIED (LOW) 🟡
```
Time: 2024-12-17 12:00
User: Employee1
Resource: finance-database
Reason: Outside assigned business hours + not on approved devices
Message: Access blocked - policy violation
Action: User not granted access
```
✅ **What to do:** Nothing unless user complains (expected behavior)

---

### 9. EXCEPTION_REQUESTED (MEDIUM) 🟠
```
Time: 2024-12-17 14:00
User: Employee1
Resource: exec-reports
Reason: "Emergency - quarterly report needed now"
Requested By: Employee1
Requested Until: 2024-12-17 15:00 (1 hour)
Action: Waiting for manager approval
```
❓ **What to do:**
- Review the request (is it legitimate?)
- **Approve** = Employee1 gets access for 1 hour
- **Deny** = Employee1 stays blocked
- Each approval is audited with your name

---

### 10. EXCEPTION_APPROVED (LOW) 🟡
```
Time: 2024-12-17 14:05
User: Employee1
Resource: exec-reports
Duration: 1 hour (expires 15:05)
Approved By: Ztna (you)
Message: Temporary access granted
Action: Access enabled until 15:05
```
✅ **What to do:** Confirm access is used as expected

---

## 🎮 Manager Console Actions

### In Alerts Tab

**Button: "Confirm incident + sign out"**
- Signs out user from ALL sessions
- Marks alert as security incident
- Useful for: Compromised account, geographic anomaly, failed MFA
- ⚠️ User must re-authenticate

**Button: "False alarm"**
- Marks alert as false positive
- Useful for: Expected out-of-hours, testing, known VPN use
- Helps train alert system

**Button: "Mark reviewed"**
- Just acknowledges the alert
- Useful for: INFO level alerts, expected activity
- Doesn't take action

---

## 📋 Alert Response Checklist

### For Failed Login Alert (HIGH)
- [ ] Check IP address - is it known?
- [ ] Check device - is it known?
- [ ] Contact user - did they forget password?
- [ ] If suspicious: "Confirm incident" + mark false alarm
- [ ] If legitimate: Mark "reviewed"

### For Geographic Anomaly (MEDIUM)
- [ ] Check time gap - is instant travel possible?
- [ ] Check locations - are they believable?
- [ ] If suspicious: "Confirm incident" (immediate sign out)
- [ ] If legitimate (VPN, delayed logging): Mark "false alarm"

### For Device Posture Violation (HIGH)
- [ ] Contact user immediately
- [ ] Ask: "Why is antivirus disabled?"
- [ ] Require security update before access
- [ ] Don't approve exceptions until fixed

### For Exception Request (MEDIUM)
- [ ] Is the user authorized for this resource?
- [ ] Is the reason legitimate?
- [ ] Is the duration reasonable?
- [ ] Approve or deny

---

## 🔐 Security Best Practices

1. **Review alerts daily** - especially HIGH/CRITICAL
2. **Act on geographic anomalies immediately** - signs of compromise
3. **Don't approve unlimited exceptions** - set time limits
4. **Document decisions** - audit trail is complete
5. **Contact users for posture issues** - don't block silently
6. **Watch for patterns** - repeated failures from same IP is suspicious

---

## 📞 Quick Reference - What Each Column Means

| Column | Meaning | Example |
|--------|---------|---------|
| **Time** | When the event happened | 2024-12-17 14:30 |
| **Severity** | How urgent | HIGH |
| **Type** | What kind of alert | FAILED_LOGIN |
| **User** | Who was involved | Employee1 |
| **Device** | Which device | LAPTOP-XYZ |
| **State** | Current status | Acknowledged |
| **Details** | Full explanation | "3 failed attempts from 192.168.1.100" |

---

## 🚨 When to Take Immediate Action

| Alert | Action | Time |
|-------|--------|------|
| CRITICAL | IMMEDIATE | Now |
| HIGH + Geographic | IMMEDIATE | <5 min |
| HIGH + Device Posture | IMMEDIATE | <15 min |
| HIGH + Failed Login | URGENT | <30 min |
| MEDIUM + Suspicious Pattern | SOON | <1 hour |
| MEDIUM + Routine | REVIEW | <4 hours |
| LOW | DOCUMENT | <1 day |

---

## 💡 Pro Tips

- **Sort by Severity** = See most important first
- **Filter by User** = Monitor specific users
- **Filter by Device** = Track device issues
- **Export** = Download alert log for audits
- **Search Details** = Find specific IP addresses or resources

---

## 📞 Support

**Questions about:**
- **Email alerts** → Check PRODUCTION_ALERTS_QUICK_START.md
- **Alert types** → Check PRODUCTION_ALERTS_SETUP.md
- **Twilio SMS** → Run setup_twilio_verification.py
- **Test alerts** → Run test_production_alerts.py

---

**Last Updated:** December 17, 2024
**Mode:** Production
**Alerts:** Email + SMS enabled (requires setup)
