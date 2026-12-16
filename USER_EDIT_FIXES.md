# Edit User Dialog Fixes - Production Mode

## Issues Fixed

### 1. Critical Data Loss Bug ✅ FIXED
**File:** `ztna_lab/03_users_and_devices.py` - `load_users()` function

**Problem:**
```python
# OLD CODE (lines 273-278)
out[u]={"pw":v["pw"],"role":v["role"],"totp":v["totp"]}
```

The production user loader was **throwing away every field except pw, role, and totp**. This meant:
- `first_name`, `last_name`, `email`, `phone` → lost on load
- `shift`, `mfa_methods` → lost on load
- `face_enrolled`, `face_enrolled_at` → lost on load
- `biometric_consent_given`, `biometric_consent_at` → lost on load

Worse: `_persist_users()` writes the in-memory `USERS` dict back to `users.json`. So **any edit, add, or delete permanently erased these fields from disk**.

**Solution:**
```python
# NEW CODE
# Preserve ALL fields from file, validate required ones
record = dict(v)  # Keep everything
record["pw"] = v["pw"]  # Ensure required
record["role"] = v["role"]  # Ensure required
record["totp"] = v["totp"]  # Ensure required

# Sanitize optional fields with safe defaults
record["first_name"] = str(v.get("first_name", ""))
record["last_name"] = str(v.get("last_name", ""))
record["email"] = str(v.get("email", ""))
record["phone"] = str(v.get("phone", ""))
record["shift"] = str(v.get("shift", "normal"))

# MFA methods: validate and default to ["totp"]
mfa = v.get("mfa_methods", ["totp"])
if isinstance(mfa, list):
    record["mfa_methods"] = [m for m in mfa if m in {"totp", "email", "sms"}] or ["totp"]
else:
    record["mfa_methods"] = ["totp"]

# Boolean biometric fields
record["face_enrolled"] = bool(v.get("face_enrolled", False))
record["biometric_consent_given"] = bool(v.get("biometric_consent_given", False))

# Timestamps (float or absent)
if "face_enrolled_at" in v and isinstance(v["face_enrolled_at"], (int, float)):
    record["face_enrolled_at"] = float(v["face_enrolled_at"])
if "biometric_consent_at" in v and isinstance(v["biometric_consent_at"], (int, float)):
    record["biometric_consent_at"] = float(v["biometric_consent_at"])

out[u] = record
```

**Backup Created:**
`production_data/users.json.bak-20261216-204342` - Your data before the fix was applied.

**Recovery Note:**
If you had already lost data by editing users before this fix, you may need to manually restore fields from the backup or re-enter them in the Edit User dialog.

---

### 2. Face Enrollment NameError ✅ FIXED
**File:** `ztna_lab/31_facial_recognition.py`

**Problem:**
```python
def save_face_enrollment(username):
    ...
    _save_users()  # ❌ NameError: _save_users() doesn't exist

def delete_face_enrollment(username):
    ...
    _save_users()  # ❌ Same bug
```

The `except Exception` swallowed the error, so face enrollment always reported "Failed to save enrollment data" instead of the real error.

**Solution:**
```python
_persist_users()  # ✅ Correct function name
```

---

### 3. Missing Consent in Edit Enrollment ✅ FIXED
**File:** `ztna_lab/25a_gui_user_management.py` - `_enroll_face_for_user()`

**Problem:**
```python
# OLD CODE
success, message = enroll_face_interactive(username)  # ❌ Missing consent_given
```

The function immediately returned `(False, "Biometric data consent required before enrollment")`, so the "Enroll Face Now" button in Edit User never worked.

**Solution:**
```python
# NEW CODE
success, message = enroll_face_interactive(username, consent_given=True)  # ✅
```

But wait - this is **too permissive**. We need proper consent tracking. So the Edit dialog was completely rewritten (see Features Added below).

---

### 4. Duplicate Facial Recognition Block ✅ FIXED
**File:** `ztna_lab/25a_gui_user_management.py` - `_add_user_dialog_impl()`

**Problem:**
The Add User dialog had **two identical copies** of the Facial Recognition block:
1. Lines 115-170 (before Work Shift) ✅ This one was correct
2. Lines 230-285 (after Device Registration) ❌ Duplicate

The second copy overwrote the variables (`v_biometric_consent`, `v_enroll_face`, `enroll_check`), making the first block non-functional.

**Solution:**
Removed the duplicate. Kept single block before Work Shift (more visible, no scrolling needed).

---

## Features Added

### Complete Edit User Dialog Rewrite
**File:** `ztna_lab/25a_gui_user_management.py` - `_edit_user_dialog_impl()`

The Edit dialog now includes:

#### 1. Pre-filled Fields
- First Name, Last Name, Email, Phone → loaded from `user_data.get("field", "")`
- Work Shift → shows saved value ("normal", "day", "night")
- MFA Methods → checkboxes reflect saved `mfa_methods` list
- Role → shows current role

**How it works:**
```python
v_first.set(user_data.get("first_name", ""))  # Set AFTER widget creation
v_last.set(user_data.get("last_name", ""))
v_email.set(user_data.get("email", ""))
v_phone.set(user_data.get("phone", ""))
v_shift = tk.StringVar(value=user_data.get("shift", "normal"))
current_mfa = user_data.get("mfa_methods", ["totp"])
v_totp = tk.BooleanVar(value="totp" in current_mfa)
```

#### 2. Biometric Consent Section (Production Only)
Skipped in `DEMO` mode (keeps current behavior).

**Status Display (Read-only):**
- **Facial Recognition:** ✅ Enrolled on 2026-12-15 20:30:00 / ❌ Not Enrolled
- **Biometric Consent:** ✅ Given on 2026-12-15 20:29:00 / ❌ Not given

**Consent Input Box (shown when consent NOT recorded):**
```
⚠️ Biometric Data Collection Notice

Facial biometric data will be:
• Stored securely in Windows TPM (Trusted Platform Module)
• Used only for identity verification and authentication
• Never shared with third parties
• Protected by enterprise-grade encryption

Consent can be revoked by a manager at any time.

☐ User has consented to biometric data collection

Confirm the user has agreed (in person or in writing) before enrolling.
```

**Enrollment Button:**
- Text: "Enroll Face Now" (not enrolled) or "Re-enroll Face" (already enrolled)
- **Disabled** until consent is recorded (either already in DB or checkbox ticked)
- On click:
  1. Records consent if newly given (sets `biometric_consent_given=True`, `biometric_consent_at=timestamp`)
  2. Calls `enroll_face_interactive(username, consent_given=True)`
  3. On success: sets `face_enrolled=True`, `face_enrolled_at=timestamp`
  4. Writes audit entry: `resource="biometric-consent"`, reason includes manager name
  5. Saves with `_save_users_file()`
  6. Closes dialog, refreshes Users table

**Revoke Button (shown only when consent or enrollment exists):**
- Text: "Revoke Consent & Remove Face Data"
- Shows confirmation dialog first
- On confirm:
  1. Calls `delete_face_enrollment(username)`
  2. Sets `biometric_consent_given=False`
  3. Removes `biometric_consent_at` key
  4. Writes audit entry with `decision="DENY"`
  5. Saves and refreshes

**save_changes() Preservation:**
```python
# Update profile fields
USERS[username]["first_name"] = new_data["first_name"]
USERS[username]["last_name"] = new_data["last_name"]
USERS[username]["email"] = new_data["email"]
USERS[username]["phone"] = new_data["phone"]
USERS[username]["role"] = new_data["role"]
USERS[username]["shift"] = new_data["shift"]
USERS[username]["mfa_methods"] = new_data["mfa_methods"]

# Do NOT touch these (handled by enrollment/revoke buttons):
# - face_enrolled
# - face_enrolled_at
# - biometric_consent_given
# - biometric_consent_at
```

---

## Cleanup & Improvements

### 1. Device Name Validation
**File:** `ztna_lab/25a_gui_user_management.py` - `_add_user_dialog_impl()`

```python
device_name = v_device_name.get().strip().lower()  # Normalize to lowercase

# Validate format
if not re.fullmatch(r"[a-z0-9-]{1,64}", device_name):
    messagebox.showerror("Error", 
        "Device name must contain only lowercase letters, numbers, and hyphens (1-64 chars)")
    return
```

Matches the validation in TASK 3 (device "Acer" → "acer").

### 2. Consent Persistence in Add User
Even if "Enroll face now" is unchecked, if the consent checkbox is ticked, the new user record stores:
```python
if v_biometric_consent.get():
    user_data["biometric_consent_given"] = True
    user_data["biometric_consent_at"] = time.time()
```

This way, consent is **not lost** if enrollment is skipped.

---

## Test Added

**File:** `tests/test_user_data_roundtrip.py`

Validates that **all optional fields** survive a load → modify → save → reload cycle:
- Creates a temporary `users.json` with every field
- Reads it back
- Modifies one field (`first_name`)
- Writes it back
- Reloads and verifies **all other fields unchanged**

**Run the test:**
```bash
cd ztna_files
python tests/test_user_data_roundtrip.py
```

**Expected output:**
```
✅ TEST PASSED: All user fields survive load/save/reload
```

---

## Verification Steps

### 1. Check Backup
```bash
ls -lh production_data/users.json.bak-*
```

If you lost data before this fix, the backup contains your original fields.

### 2. Run Test
```bash
python tests/test_user_data_roundtrip.py
```

Should print `✅ TEST PASSED`.

### 3. Launch Production Mode
```bash
cd ztna_files
python -B ztna.py gui
```

Select **Production Mode**.

### 4. Edit Existing User
**Manager Console → Users tab → Select "Employee1" → Edit Selected**

**Expected:**
- First name: `Employee1`
- Last name: `Employee1`
- Email: `employee1@example.com`
- Phone: `+910000000000`
- Role: `devops`
- Work Shift: (whatever was saved)
- MFA Methods: (checkboxes match saved list)

**If fields are BLANK:**
- The file was already corrupted by a previous save with the old code
- Restore from backup: `cp production_data/users.json.bak-20261216-204342 production_data/users.json`
- Or re-enter data manually

### 5. Test Biometric Consent (Production Only)
**Edit User for Employee1 → Scroll to Biometric Authentication section**

**If consent not recorded:**
- Should see consent notice box
- Checkbox: "User has consented to biometric data collection"
- Enroll button: **disabled** until checkbox ticked

**Tick checkbox:**
- Enroll button: **enabled**

**Click "Enroll Face Now":**
- Windows Hello launches (camera window + instructions)
- On success: consent + enrollment status update
- Dialog closes, Users table refreshes
- **Face enrolled** column: `Yes`
- **Biometric consent** column: `Yes`

**Re-open Edit User:**
- Status shows: ✅ Enrolled on [timestamp]
- Consent shows: ✅ Given on [timestamp]
- Button text: "Re-enroll Face"
- "Revoke Consent & Remove Face Data" button visible

**Click "Revoke Consent & Remove Face Data":**
- Confirmation dialog
- On confirm: face data deleted, consent removed
- Users table refreshes: both columns → `No`

### 6. Test Save Changes
**Edit Employee1 → Change email → Save Changes**

**Restart app, re-open Edit Employee1:**
- Email: new value ✅
- All other fields: unchanged ✅
- Face enrolled status: unchanged ✅
- Biometric consent status: unchanged ✅

### 7. Test Add User
**Manager Console → Add User**

**Expected:**
- Facial Recognition block appears **once** (before Work Shift)
- Consent checkbox: **required** to enable enrollment
- If consent ticked but "Enroll face now" unchecked: consent still recorded in user record

---

## Users Table Columns

**Manager Console → Users tab**

Expected columns (from previous fix):
1. Username
2. First Name
3. Last Name
4. Email
5. Phone
6. Role
7. MFA Methods
8. **Face enrolled** (Yes/No)
9. **Biometric consent** (Yes/No)

If a user has consent but no face enrolled: consent=Yes, face=No
If consent revoked: both=No

---

## Breaking Change Warning

**If you edited any user BEFORE applying this fix**, the following fields were **permanently deleted** from `users.json`:
- `first_name`, `last_name`, `email`, `phone`
- `shift`, `mfa_methods`
- `face_enrolled`, `face_enrolled_at`
- `biometric_consent_given`, `biometric_consent_at`

**Recovery options:**
1. Restore from backup: `production_data/users.json.bak-20261216-204342`
2. Re-enter data manually in Edit User dialog
3. If you have another backup (e.g., from git history or external backups), use that

**Going forward:** All fields are now preserved on every save.

---

## Commit

```
71208d4 - Fix Edit User data loss and add biometric consent support in production mode
```

**Files changed:**
- `ztna_lab/03_users_and_devices.py` (data loader fix)
- `ztna_lab/31_facial_recognition.py` (_save_users → _persist_users)
- `ztna_lab/25a_gui_user_management.py` (complete rewrite of Edit dialog, removed duplicate block in Add)
- `tests/test_user_data_roundtrip.py` (new test)

---

## Summary

✅ **Fixed critical data loss bug** - all user fields now preserved
✅ **Fixed NameError in face enrollment save**
✅ **Fixed missing consent parameter**
✅ **Removed duplicate Facial Recognition block**
✅ **Added complete biometric consent UI in Edit User**
✅ **Added device name validation (lowercase)**
✅ **Added round-trip test**
✅ **Backed up production users.json before changes**

**Edit User dialog now:**
- Shows all saved fields (no more blanks)
- Supports biometric consent workflow
- Preserves biometric data on save
- Logs consent grant/revoke to audit
- Updates Users table on close

**Production mode is now fully functional for user management with biometric authentication.**
