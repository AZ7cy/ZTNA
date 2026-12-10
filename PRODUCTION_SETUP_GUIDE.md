# 🚀 Production Mode Setup Guide

## Overview

Your ZTNA system is now configured for TRUE production mode:
- ✅ **NO employees pre-created** (clean slate)
- ✅ **Manager Console access only**
- ✅ **Employees must be added manually via Manager Console**
- ✅ **Email & SMS MFA ready for testing**

---

## 🎯 Production Mode Philosophy

**Production Mode = Secure from Day 1**

- **Demo Mode:** 20 test users, plaintext passwords, localhost only
- **Production Mode:** Zero employees, manager must provision each user manually

This ensures:
- No default accounts that could be forgotten
- Every employee is intentionally added
- Full audit trail of user creation
- Real MFA testing (email & SMS)

---

## 🚦 Step 1: Launch Production Mode

### Start the System

```bash
START_ZTNA_GUI.bat
```

### Select Production Mode

When the mode selector appears:
- Select: **🚀 Production Mode**
- Click: **Start ZTNA**

### Expected Result

You should see:
- ✅ ZTNA GUI launches successfully
- ✅ Manager Console and Employee Portal windows open
- ✅ **Employee Portal shows: "No credentials configured"** (this is correct!)

---

## 👨‍💼 Step 2: Access Manager Console

### Manager Login Credentials

```
URL: http://127.0.0.1:8443/manager
Username: Ztna
Password: Ztna123
```

**Note:** Manager credentials are the same for both demo and production modes.

### What You'll See

- System Dashboard
- User Management
- Access Policies
- Audit Logs
- **Currently 0 employees** ✅

---

## ➕ Step 3: Add Your First Employee

### Navigate to User Management

1. In Manager Console, click **"User Management"** or **"Users"**
2. Click **"Add New User"** or **"Create User"**

### Employee Details

Fill in the form:

```
Username: test_user
Email: puja280106@gmail.com (use your real email!)
Phone: +1234567890 (use your real phone!)
Role: employee (or admin if you want)
```

**Password:** Set a strong password
- Length: 12+ characters
- Include: Uppercase, lowercase, numbers, symbols
- Example: `TestUser@2026!`

### MFA Configuration

**Select MFA methods:**
- ✅ **TOTP** (Time-based One-Time Password - Google Authenticator)
- ✅ **Email** (Email verification codes)
- ✅ **SMS** (Optional - if Twilio is configured)

**TOTP Secret:**
- System will generate a TOTP secret automatically
- You'll see a QR code or secret string
- **Save this in Google Authenticator or Authy**

### Save the User

Click **"Create User"** or **"Save"**

**Expected Result:**
- ✅ User created successfully
- ✅ User appears in User Management list
- ✅ TOTP secret shown (save it!)

---

## 🧪 Step 4: Test Email MFA

### Trigger Email Verification

1. In **Employee Portal** window, click **"Sign In"**
2. Enter credentials:
   ```
   Username: test_user
   Password: (the password you set)
   ```
3. Click **"Login"**

### Expected Behavior

**If Email is configured correctly:**
- ✅ You'll receive an email at `puja280106@gmail.com`
- ✅ Email contains a 6-digit verification code
- ✅ Email is from your SMTP sender
- ✅ Subject: "ZTNA Login Verification Code" (or similar)

**If Email is NOT configured:**
- ⚠️ Console will print: `EMAIL CODE: 123456`
- ⚠️ Check terminal/logs for the code
- ⚠️ Configure SMTP to send real emails

### Enter Verification Code

1. Check your email for the 6-digit code
2. Enter the code in the Employee Portal
3. Click **"Verify"**

**Expected Result:**
- ✅ Email MFA verified
- ✅ Proceeds to TOTP verification (if enabled)
- ✅ Or logs in successfully (if only email MFA)

---

## 📱 Step 5: Test TOTP MFA

### Setup TOTP Authenticator

**If you haven't already:**
1. Install **Google Authenticator** or **Authy** on your phone
2. Open the app
3. Add new account:
   - **Account name:** ZTNA Production - test_user
   - **Secret:** (the TOTP secret from Step 3)
4. Save

### Trigger TOTP Verification

After email verification (or if TOTP is first):
1. Employee Portal shows: **"Enter TOTP Code"**
2. Open your authenticator app
3. Find **"ZTNA Production - test_user"**
4. Copy the 6-digit code (changes every 30 seconds)

### Enter TOTP Code

1. Enter the 6-digit code from authenticator
2. Click **"Verify"**

**Expected Result:**
- ✅ TOTP verified
- ✅ Login successful
- ✅ Employee Portal shows available resources

---

## 📧 Step 6: Configure Email (SMTP) for Real Testing

### Current Status

Check `.env.production` for SMTP settings:

```ini
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=puja280106@gmail.com
ZTNA_SMTP_PASS=(your Gmail app password)
ZTNA_EMAIL_FROM=puja280106@gmail.com
```

### If Not Configured

**Gmail Setup (Recommended):**

1. **Create App Password:**
   - Go to: https://myaccount.google.com/apppasswords
   - Sign in with your Gmail account
   - Click: **"Create"**
   - Name: **"ZTNA Production"**
   - Copy the 16-character password

2. **Update .env.production:**
   ```ini
   ZTNA_SMTP_HOST=smtp.gmail.com
   ZTNA_SMTP_PORT=587
   ZTNA_SMTP_USER=puja280106@gmail.com
   ZTNA_SMTP_PASS=your-16-char-app-password
   ZTNA_EMAIL_FROM=puja280106@gmail.com
   ZTNA_ALERT_EMAIL_ENABLED=1
   ZTNA_ALERT_EMAILS=puja280106@gmail.com
   ```

3. **Restart Production Mode:**
   - Close ZTNA GUI
   - Run `START_ZTNA_GUI.bat`
   - Select Production Mode

4. **Test Email:**
   - Login as employee
   - Check email for verification code
   - Should receive real email! ✅

---

## 📱 Step 7: Configure SMS (Twilio) for Real Testing

### Current Status

Check `.env.production` for Twilio settings:

```ini
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_FROM_NUMBER=+1234567890
ZTNA_ALERT_PHONES=+1234567890
```

### If Not Configured

**Twilio Setup:**

1. **Get Twilio Credentials:**
   - Go to: https://console.twilio.com/
   - Find: **Account SID** and **Auth Token**
   - Note: **Phone Number** (must have SMS capability)

2. **Update .env.production:**
   ```ini
   TWILIO_ACCOUNT_SID=your_account_sid
   TWILIO_AUTH_TOKEN=your_auth_token
   TWILIO_FROM_NUMBER=+1234567890
   ZTNA_ALERT_SMS_ENABLED=1
   ZTNA_ALERT_PHONES=+1234567890
   ```

3. **Restart Production Mode**

4. **Test SMS:**
   - Trigger a security alert (e.g., failed login attempts)
   - Check your phone for SMS
   - Should receive real SMS! ✅

---

## 🧪 Step 8: Test SMS MFA (Optional)

### Enable SMS MFA for User

1. In **Manager Console** > **User Management**
2. Find your test user
3. Click **"Edit"**
4. Under **MFA Methods**, enable:
   - ✅ **SMS** (in addition to TOTP and Email)
5. Add phone number: `+1234567890`
6. Save

### Test SMS Login

1. Logout from Employee Portal
2. Login again with username/password
3. System sends SMS with verification code
4. Check your phone for SMS
5. Enter the 6-digit code
6. Verify

**Expected Result:**
- ✅ SMS received on your phone
- ✅ Code valid for verification
- ✅ Login successful after SMS verification

---

## 🔔 Step 9: Test Security Alerts (Email & SMS)

### Trigger Alerts

**Security alerts are automatically sent when:**

| Event | Trigger | Alert Level |
|-------|---------|-------------|
| **Brute Force** | 3+ failed login attempts | HIGH |
| **Off Hours Access** | Access outside allowed hours | HIGH |
| **Impossible Travel** | Location change > 800 km/h | CRITICAL |
| **Multiple Devices** | 3+ devices in 5 minutes | MEDIUM |
| **Privilege Escalation** | Admin access after normal use | HIGH |
| **High Risk Denied** | Very high-risk access denied | CRITICAL |

### Test: Brute Force Alert

1. In Employee Portal, try to login with **wrong password** 3 times
2. Check your:
   - **Email:** Should receive alert email
   - **Phone:** Should receive alert SMS (if configured)

**Expected Alert Content:**

**Email:**
```
Subject: [ZTNA ALERT] BRUTE_FORCE Detected
Body: User 'test_user' has 3 failed login attempts in 5 minutes
```

**SMS:**
```
ZTNA HIGH!!: BRUTE_FORCE | User:test_user | 3 failed attempts
```

### Verify Alerts Work

- ✅ Email alerts received
- ✅ SMS alerts received (if Twilio configured)
- ✅ Manager Console shows alert in dashboard
- ✅ Audit log records the event

---

## 📊 Step 10: Verify Everything Works

### Checklist

**Production Mode:**
- [ ] Launches with NO employees (clean slate)
- [ ] Manager Console accessible (Ztna/Ztna123)
- [ ] Employee Portal shows "No credentials configured"

**User Management:**
- [ ] Can add employees via Manager Console
- [ ] Can set email and phone for each employee
- [ ] Can configure MFA methods (TOTP, Email, SMS)
- [ ] TOTP secret generated and QR code shown

**Email MFA:**
- [ ] Email verification codes sent to real email
- [ ] Codes arrive within 30 seconds
- [ ] Codes are valid and accepted
- [ ] Email from configured SMTP sender

**TOTP MFA:**
- [ ] Authenticator app works (Google Authenticator/Authy)
- [ ] 6-digit codes valid every 30 seconds
- [ ] Codes accepted by Employee Portal

**SMS MFA (if configured):**
- [ ] SMS verification codes sent to phone
- [ ] SMS arrives within 30 seconds
- [ ] Codes are valid and accepted

**Security Alerts:**
- [ ] Email alerts sent for security events
- [ ] SMS alerts sent for security events
- [ ] Alerts show in Manager Console dashboard
- [ ] Audit log records all events

---

## 🎯 Production Workflow

### For Each New Employee

1. **Manager adds user:**
   - Manager Console > User Management > Add User
   - Fill in: username, email, phone, role
   - Set strong password
   - Enable MFA methods (TOTP, Email, SMS)
   - Save

2. **Employee receives credentials:**
   - Manager sends username and temporary password (securely!)
   - Manager sends TOTP secret or QR code
   - Employee saves TOTP in authenticator app

3. **Employee first login:**
   - Login with username/password
   - Verify email (if enabled)
   - Enter TOTP code from authenticator
   - Verify SMS (if enabled)
   - Change password on first login (optional policy)

4. **Employee regular use:**
   - Login with username/password
   - MFA verification (email/TOTP/SMS)
   - Access approved resources

5. **Security monitoring:**
   - Manager receives alerts via email/SMS
   - Manager checks audit logs
   - Manager reviews access patterns

---

## 🔧 Troubleshooting

### "No credentials configured" in Employee Portal

**This is correct!** Production mode has NO pre-created employees.

**Solution:**
- Login to Manager Console
- Add employees manually

### Email verification codes not arriving

**Check SMTP configuration:**
```bash
# Check .env.production has:
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_USER=your@gmail.com
ZTNA_SMTP_PASS=your-app-password
```

**Test SMTP:**
1. Check terminal/logs for errors
2. Verify Gmail app password is correct
3. Check spam/junk folder for emails

### SMS not working

**Check Twilio configuration:**
```bash
# Check .env.production has:
TWILIO_ACCOUNT_SID=ACxxxxxxxx
TWILIO_AUTH_TOKEN=your-token
TWILIO_FROM_NUMBER=+1234567890
```

**Test Twilio:**
```bash
python test_twilio.py
```

**Common issues:**
- Trial account: Can only send to verified numbers
- Invalid phone format: Must include country code (+91...)
- Balance: Check Twilio account has credit

### TOTP codes not working

**Check authenticator app:**
- Secret entered correctly (case-sensitive)
- Phone time is synced (Settings > Date & Time > Auto)
- Code entered within 30-second window

**Regenerate TOTP:**
- Delete user from Manager Console
- Create user again with new TOTP secret
- Add new secret to authenticator app

### "Cannot connect to database" error

**Reset audit chain:**
```bash
reset_production_audit.bat
```

Or manually delete:
```bash
del production_data\audit.*
```

---

## 📚 Reference

### Important Files

```
Production Configuration:
  .env.production - Production environment variables

Production Data:
  production_data/users.json - Employee accounts (initially empty)
  production_data/ztna_lab.sqlite3 - Production database
  production_data/audit.jsonl - Audit logs

Launchers:
  START_ZTNA_GUI.bat - Start with mode selector
```

### Manager Credentials

```
Production & Demo (same):
  Username: Ztna
  Password: Ztna123
  URL: http://127.0.0.1:8443/manager
```

### Employee Access

```
Production:
  - NO default employees
  - Manager must add each employee manually
  - Each employee gets unique credentials
  - MFA required (TOTP, Email, or SMS)

Demo:
  - 20 pre-created test users
  - Plaintext passwords shown in popup
  - MFA optional (demo OTP helper available)
```

---

## ✅ Summary

**You've successfully configured TRUE production mode:**

✅ **Zero default employees** - Clean slate, secure from day 1  
✅ **Manager-only access** - Ztna/Ztna123 credentials  
✅ **Manual employee provisioning** - Each user added intentionally  
✅ **Real MFA testing** - Email, TOTP, and SMS verification  
✅ **Security alerts** - Email and SMS notifications  
✅ **Full audit trail** - Every action logged  

**Next steps:**
1. Launch production mode: `START_ZTNA_GUI.bat`
2. Login to Manager Console
3. Add your first employee
4. Test email and SMS MFA
5. Verify security alerts work

**You're ready for production! 🚀**

