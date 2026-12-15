# Work Shifts and Time-Based Alerts

## Overview

The ZTNA system now supports **work shifts** with automatic manager alerts when employees log in outside their assigned shift hours.

## Features

✅ **Three Shift Types**
- Normal Shift (9 AM - 5 PM)
- Day Shift (6 AM - 2 PM)
- Night Shift (10 PM - 6 AM)

✅ **Automatic Alerts**
- Manager notified when employee logs in outside shift
- Alert includes employee name, time, and assigned shift
- Prevents alert spam (max once per 5 minutes per user)

✅ **Device Registration**
- Register device during user creation
- No empty device dropdown at login
- Device automatically owned by the user

---

## Work Shifts

### Shift Hours

| Shift | Hours | Use Case |
|-------|-------|----------|
| **Normal** | 9 AM - 5 PM | Standard office hours |
| **Day** | 6 AM - 2 PM | Early shift workers |
| **Night** | 10 PM - 6 AM | Overnight/security staff |

### How It Works

1. **User Created** with assigned shift
2. **Employee Logs In** at any time
3. **System Checks** current time vs shift hours
4. **Alert Sent** to manager if outside shift
5. **Login Continues** (not blocked, just alerted)

---

## Creating Users with Shifts

### Method 1: GUI (Recommended)

1. **Launch Manager Portal**:
```bash
set ZTNA_MODE=production
python ztna.py gui
```

2. **Go to User Management** tab

3. **Click "Add New Employee"**

4. **Fill in details**:
   - Username, Name, Email, Phone
   - Password (min 8 characters)
   - Role
   - MFA Methods
   - **Work Shift** ⭐ NEW
     - ○ Normal (9 AM - 5 PM)
     - ○ Day Shift (6 AM - 2 PM)
     - ○ Night Shift (10 PM - 6 AM)
   - **Register Device** ⭐ NEW
     - Device Name: laptop-john
     - Device Type: laptop/desktop/tablet/phone
     - ☑ Corporate Managed

5. **Click "Add User"**

**Result**: User created with shift and device registered

### Method 2: CLI

```bash
cd ztna_files
set ZTNA_MODE=production

# Create user with normal shift (default)
python ztna.py adduser john employee

# Create user with day shift
python ztna.py adduser alice employee day

# Create user with night shift
python ztna.py adduser bob employee night
```

**Note**: CLI creates user but device must be added separately via Manager Portal

---

## Shift Violation Alerts

### When Alerts Are Sent

**Example 1: Normal Shift Employee**
- Assigned: Normal (9 AM - 5 PM)
- Logs in at: 7:30 AM ⚠️
- **Alert**: "Employee John Doe is logging in at 07:30 AM, outside their assigned shift: Normal (9 AM - 5 PM)"

**Example 2: Day Shift Employee**
- Assigned: Day (6 AM - 2 PM)
- Logs in at: 3:00 PM ⚠️
- **Alert**: "Employee Alice Smith is logging in at 03:00 PM, outside their assigned shift: Day (6 AM - 2 PM)"

**Example 3: Night Shift Employee**
- Assigned: Night (10 PM - 6 AM)
- Logs in at: 2:00 PM ⚠️
- **Alert**: "Employee Bob Johnson is logging in at 02:00 PM, outside their assigned shift: Night (10 PM - 6 AM)"

### Alert Details

**Alert Level**: MEDIUM  
**Alert Type**: SHIFT_VIOLATION  
**Frequency**: Max once per 5 minutes per user (prevents spam)  
**Sent To**: Manager Portal (Alerts Dashboard)  
**Email**: Yes (if configured)  
**SMS**: Yes (if configured)

### What Happens

1. ✅ **Login is NOT blocked** - Employee can still log in
2. ⚠️ **Manager is alerted** - Shows in alerts dashboard
3. 📧 **Email sent** (if email alerts configured)
4. 📱 **SMS sent** (if SMS alerts configured)
5. 📝 **Logged in audit trail**

---

## Device Registration During User Creation

### Why It's Important

**Before**: 
- Create user ✅
- User tries to log in ❌
- Device dropdown empty ❌
- Must add device manually first ❌

**After**:
- Create user with device ✅
- User can log in immediately ✅
- Device dropdown populated ✅
- Ready to use ✅

### Device Fields

**Device Name** (required)
- Unique identifier
- Example: laptop-john, desktop-alice
- Must not already exist

**Device Type** (required)
- laptop
- desktop
- tablet
- phone

**Corporate Managed** (optional)
- ☑ Checked = Company-issued device
- ☐ Unchecked = Personal device (BYOD)

### Device Ownership

Devices are automatically assigned to the user:
```json
{
  "laptop-john": {
    "owner": "john",
    "type": "laptop",
    "corporate_managed": true,
    "registered_at": 1702654321.123
  }
}
```

---

## Manager Alert Dashboard

### Viewing Shift Violation Alerts

1. **Launch Manager Portal**
2. **Go to "Alerts" tab**
3. **See shift violations** in alert list

**Alert Format**:
```
⚠️ SHIFT_VIOLATION
Employee John Doe (john) is logging in at 07:30 AM, outside 
their assigned shift: Normal (9 AM - 5 PM)
Time: 2026-12-15 07:30:15
```

### Alert Actions

- ✅ **Review** - Check if legitimate
- ✅ **Acknowledge** - Mark as reviewed
- ✅ **Contact Employee** - Ask about unusual login
- ✅ **Investigate** - Check for security issues

---

## User Data Structure

### Complete User Record

```json
{
  "john": {
    "pw": {...},
    "role": "employee",
    "first_name": "John",
    "last_name": "Doe",
    "email": "john@company.com",
    "phone": "+11234567890",
    "mfa_methods": ["totp", "email"],
    "totp": "ABC123...",
    "face_enrolled": false,
    "shift": "normal"  ← NEW
  }
}
```

### Complete Device Record

```json
{
  "laptop-john": {
    "owner": "john",  ← Automatically set
    "type": "laptop",
    "corporate_managed": true,
    "registered_at": 1702654321.123,
    "os_updated": true,
    "disk_encrypted": true,
    "firewall": true,
    "antivirus": true,
    "last_report": 1702654321.123
  }
}
```

---

## Testing

### Test Shift Violations

**Setup**:
1. Create user with day shift (6 AM - 2 PM)
2. Wait until after 2 PM
3. Have user log in

**Expected**:
- Login succeeds ✅
- Manager receives alert ⚠️
- Alert shows in Manager Portal
- Audit log records violation

**Manual Test**:
```python
# Quick test script
import datetime

shift = "day"
current_hour = 15  # 3 PM

shift_hours = {
    "normal": (9, 17),
    "day": (6, 14),
    "night": (22, 6)
}

start, end = shift_hours[shift]
violation = not (start <= current_hour < end)
print(f"Shift: {shift}, Hour: {current_hour}, Violation: {violation}")
```

### Test Device Registration

1. Create new user with device
2. Log in as that user
3. Check device dropdown
4. Device should appear ✅

---

## Configuration

### Customizing Shift Hours

Edit `13_desktop_engine.py`, find `_check_shift_violation`:

```python
shift_hours = {
    "normal": (9, 17),   # Change to (8, 16) for 8 AM - 4 PM
    "day": (6, 14),      # Change to (5, 13) for 5 AM - 1 PM
    "night": (22, 6)     # Change to (23, 7) for 11 PM - 7 AM
}
```

### Alert Frequency

Change alert spam prevention:

```python
db_alert_once(
    "MEDIUM",
    "SHIFT_VIOLATION",
    user,
    "",
    message,
    window=300.0  # Change to 600.0 for 10 minutes
)
```

### Adding More Shifts

```python
shift_hours = {
    "normal": (9, 17),
    "day": (6, 14),
    "night": (22, 6),
    "evening": (14, 22),  # NEW: 2 PM - 10 PM
    "split": (6, 10)       # NEW: 6 AM - 10 AM (half day)
}
```

Then update user creation UI to include new options.

---

## For Existing Users

### Add Shift to Existing Users

**Manual Update**:

Edit `production_data/users.json`:
```json
{
  "alice": {
    "pw": {...},
    "role": "employee",
    "totp": "...",
    "shift": "normal"  ← Add this line
  }
}
```

**Default Shift**: If not specified, system assumes "normal"

### Add Device for Existing Users

**Via Manager Portal**:
1. Device Management tab
2. Add Device
3. Set owner to user
4. Device appears in login dropdown

---

## Audit Trail

All shift violations are logged:

```json
{
  "ts": 1702654321.123,
  "event": "shift_violation",
  "user": "john",
  "device": "",
  "resource": "login",
  "decision": "ALLOW",
  "reasons": [
    "Login at 07:30 AM outside shift: Normal (9 AM - 5 PM)"
  ]
}
```

---

## Security Considerations

### Why Not Block?

**Design Decision**: Shift violations generate alerts but do NOT block login

**Reasons**:
1. ✅ **Emergency Access** - Critical situations require flexibility
2. ✅ **Overtime** - Employees may need to work outside hours
3. ✅ **Flexibility** - Manager can review and approve
4. ✅ **Audit Trail** - Everything is logged
5. ⚠️ **Alert** - Manager is notified immediately

### When to Investigate

🔴 **High Priority**:
- Multiple shift violations
- Unusual patterns (always at same odd hour)
- After-hours access to sensitive resources
- Night shift employee logging in during day

🟡 **Medium Priority**:
- Occasional overtime
- End-of-month/quarter activity
- Known project deadlines

🟢 **Low Priority**:
- Single occurrence
- Explained by manager
- Legitimate business need

---

## Best Practices

### For Administrators

1. ✅ **Assign correct shifts** during user creation
2. ✅ **Register devices** immediately
3. ✅ **Monitor alerts** regularly
4. ✅ **Investigate patterns** of violations
5. ✅ **Update shifts** when employee roles change

### For Managers

1. ✅ **Review alerts daily**
2. ✅ **Contact employees** about violations
3. ✅ **Approve legitimate** after-hours work
4. ✅ **Escalate suspicious** activity
5. ✅ **Document patterns** for HR/Security

### For Employees

1. ✅ **Log in during** assigned shift hours when possible
2. ✅ **Notify manager** if overtime needed
3. ✅ **Understand** that after-hours logins are monitored
4. ✅ **Report** if you see alerts you didn't trigger

---

## Troubleshooting

### "Shift not specified" error

**Solution**: Add shift to user record
```json
"shift": "normal"
```

### Alerts not appearing

**Check**:
1. Manager Portal → Alerts tab
2. Email alerts configured? (ZTNA_SMTP_HOST)
3. SMS alerts configured? (TWILIO_ACCOUNT_SID)
4. Check logs: Look for "Shift violation" messages

### Device dropdown empty

**Solution**:
1. Manager Portal → Device Management
2. Add device for user
3. Or recreate user with device registration

### Wrong shift hours

**Solution**: Edit user record
```json
"shift": "day"  // Change to correct shift
```

---

## Summary

✅ **Work Shifts** - Normal, Day, Night  
✅ **Time-Based Alerts** - Manager notified of violations  
✅ **Device Registration** - Add device during user creation  
✅ **No Login Blocking** - Violations alerted, not blocked  
✅ **Complete Audit Trail** - Everything logged  
✅ **Flexible & Secure** - Balance between security and usability  

Your ZTNA system now has intelligent shift management! 🎉
