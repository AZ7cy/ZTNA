# Testing Facial Recognition Setup

## What Was Fixed

### Issue 1: Device Dropdown ✅
The device dropdown was already working correctly - it shows only devices owned by the selected user.

### Issue 2: Facial Recognition Fields Missing ✅
**Problem**: When creating new users (via `adduser` command or GUI), the `face_enrolled` field wasn't being initialized.

**Solution**: Added `face_enrolled: False` to user creation in:
- `18_server_runners_and_adduser.py` - CLI user creation
- `25a_gui_user_management.py` - GUI user creation

## How to Test

### Test 1: Create New User (CLI)

```bash
cd ztna_files
set ZTNA_MODE=production
python ztna.py adduser testuser employee
```

Enter a password when prompted.

**Expected Output**:
```json
{
  "user": "testuser",
  "role": "employee",
  "totp_secret": "...",
  "users_file": "..."
}
```

**Check User Data**:
```bash
# Windows
type production_data\users.json
```

You should see:
```json
{
  "testuser": {
    "pw": {...},
    "role": "employee",
    "totp": "...",
    "face_enrolled": false  ← NEW FIELD
  }
}
```

### Test 2: Create New User (GUI)

1. Launch manager portal:
```bash
set ZTNA_MODE=production
python ztna.py gui
```

2. Click **"Manager Portal"**
3. Login as manager
4. Go to **"User Management"** tab
5. Click **"Add New Employee"**
6. Fill in details:
   - Username: testuser2
   - First Name: Test
   - Last Name: User
   - Email: test@example.com
   - Phone: +11234567890
   - Password: (minimum 8 chars)
   - Role: employee
   - MFA: Check TOTP and Email
7. Click **"Add User"**

**Result**: User created with `face_enrolled: false` field

### Test 3: Employee Login with Facial Recognition (Production Mode)

1. Launch employee portal:
```bash
set ZTNA_MODE=production
python ztna.py employee
```

2. **Select User**: testuser (the new user)
3. **Device**: Select registered device
4. **Password**: Enter password
5. **Click**: "Next: Verify Identity →"

**Expected Flow**:
1. ✅ OTP Delivery Choice screen appears (Email or SMS)
2. ✅ MFA Verification screen (enter code)
3. ✅ **Facial Recognition Enrollment** appears (first time)
   - Windows Hello enrollment dialog
   - Follow camera instructions
   - Face enrolled successfully
4. ✅ Sign-in complete

### Test 4: Subsequent Login (Verification)

After enrolling once, next login:

1. Launch employee portal again
2. Login with same user
3. Go through password → OTP → MFA
4. ✅ **Facial Recognition Verification** appears
   - Windows Hello verification dialog
   - Look at camera
   - Face verified successfully
5. ✅ Sign-in complete

### Test 5: Demo Mode (No Facial Recognition)

```bash
set ZTNA_MODE=demo
python ztna.py employee
```

**Expected**:
1. ✅ Login screen
2. ✅ MFA verification ("Generate Demo Code" button)
3. ✅ Sign-in complete
4. ✅ **Facial recognition completely skipped**

## Checking User Data

### After Enrollment

Check the users file to see enrollment status:

**Production**:
```bash
type production_data\users.json
```

**Demo**:
```bash
type desktop_data_gui\demo_users.json
```

Look for:
```json
{
  "testuser": {
    "pw": {...},
    "role": "employee",
    "totp": "...",
    "face_enrolled": true,  ← Changed to true after enrollment
    "face_enrolled_at": 1702654321.123
  }
}
```

## Verification Script

Create a quick Python script to check user data:

```python
# check_users.py
import json
import os

# Production users
prod_file = "production_data/users.json"
if os.path.exists(prod_file):
    with open(prod_file) as f:
        users = json.load(f)
    
    print("Production Users:")
    for username, data in users.items():
        enrolled = data.get('face_enrolled', False)
        status = "✅ Enrolled" if enrolled else "❌ Not enrolled"
        print(f"  {username}: {status}")
        if enrolled:
            enrolled_at = data.get('face_enrolled_at', 'unknown')
            print(f"    Enrolled at: {enrolled_at}")

# Demo users
demo_file = "desktop_data_gui/demo_users.json"
if os.path.exists(demo_file):
    with open(demo_file) as f:
        users = json.load(f)
    
    print("\nDemo Users:")
    for username, data in users.items():
        enrolled = data.get('face_enrolled', False)
        status = "✅ Enrolled" if enrolled else "❌ Not enrolled"
        print(f"  {username}: {status}")
```

Run it:
```bash
cd ztna_files
python check_users.py
```

## Common Issues

### "Device dropdown is empty"

**Cause**: User has no registered devices

**Solution**:
1. Open Manager Portal
2. Go to "Device Management" tab
3. Add a device for the user

### "Facial recognition not appearing"

**Check**:
1. Mode is set to production: `set ZTNA_MODE=production`
2. User has `face_enrolled: false` in users.json
3. Camera is detected: Run `Get-WmiObject Win32_PnPEntity | Where-Object {$_.Name -like "*camera*"}`

### "face_enrolled field missing for existing users"

**Solution**: Add it manually to users.json:
```json
{
  "alice": {
    "pw": {...},
    "role": "employee",
    "totp": "...",
    "face_enrolled": false  ← Add this line
  }
}
```

Or create users again using the updated system.

## Summary

✅ **Fixed**: User creation now includes `face_enrolled: false` field  
✅ **CLI**: `python ztna.py adduser` creates users with facial recognition support  
✅ **GUI**: "Add New Employee" creates users with facial recognition support  
✅ **Production**: Facial recognition enrollment/verification works  
✅ **Demo**: Facial recognition still skipped (by design)  

All new users will now support facial recognition in production mode!
