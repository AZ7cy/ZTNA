# Testing Email/SMS MFA - Quick Start Guide

## Prerequisites

✅ Twilio configured in `.env.production`:
   - TWILIO_ACCOUNT_SID=YOUR_TWILIO_ACCOUNT_SID
   - TWILIO_AUTH_TOKEN=YOUR_TWILIO_AUTH_TOKEN
   - TWILIO_FROM_PHONE=+1234567890

✅ Gmail SMTP configured:
   - smtp.gmail.com:587
   - manager@example.com

✅ Production mode initialized (run setup_production.py if not already done)

## Test Procedure

### Step 1: Launch Production Mode
```bash
cd c:\Users\<user>\Downloads\ZTNA\ztna_files
python ztna.py
```

**Expected:**
- Mode selector dialog appears
- Select "Production Mode"
- Click "Start ZTNA"

### Step 2: Add Test Employee

1. **Open Manager Console**
   - Manager GUI launches automatically
   - Login: **Ztna** / **Ztna123**

2. **Go to Users Tab**
   - Click "Users" tab in Manager Console

3. **Add New Employee**
   - Click "Add Employee" button
   - Fill in form:
     ```
     Username: testuser
     First Name: Test
     Last Name: User
     Email: YOUR_EMAIL_HERE (use your real email to test)
     Phone: YOUR_PHONE_HERE (use your real phone to test SMS)
     Password: Test123
     Role: analyst (from dropdown)
     ```
   - **Check all MFA methods:**
     - ☑ Email MFA
     - ☑ TOTP MFA  
     - ☑ SMS MFA
   - Click "Add User"

4. **Save TOTP Secret**
   - Dialog appears with TOTP secret (e.g., "ABCD1234EFGH5678...")
   - **IMPORTANT:** Copy this secret! You need it for the authenticator app
   - Click "OK"

5. **Setup Authenticator App**
   - Open Google Authenticator, Authy, or similar app
   - Add new account
   - Enter TOTP secret manually (or scan QR if available)
   - Account name: "ZTNA testuser"

### Step 3: Test Employee Login Flow

1. **Launch Employee Portal**
   - Close Manager Console
   - Run `python ztna.py` again
   - Select "Demo Mode" (Employee Portal shares same codebase)
   - **OR** wait for Employee Portal window to open

2. **Step 1 - Credentials**
   - Username: **testuser**
   - Password: **Test123**
   - Device: Select any device from dropdown
   - Connection: **office** or **home**
   - Click "Next: Verify Identity →"

3. **Step 2 - Email Verification**
   - You should see "📧 Email Verification" panel
   - Email shown: YOUR_EMAIL_HERE
   - Click "**Send Code to Email**" button
   - **Expected:** 
     - Message: "Verification code sent to your email"
     - Check your email inbox for 6-digit code
     - Subject: "ZTNA Login Verification Code"
   - Enter the 6-digit code from email
   - Click "**Verify**"
   - **Expected:** 
     - Success message: "✓ Email verification successful!"
     - Progress: "1/3 verification steps completed"

4. **Step 3 - TOTP Verification**
   - You should see "🔐 Authenticator App (TOTP)" panel
   - Open your authenticator app
   - Find "ZTNA testuser" entry
   - Copy the current 6-digit code (refreshes every 30 seconds)
   - Enter code in TOTP field
   - Click "**Verify**"
   - **Expected:**
     - Success message: "✓ Authenticator code verified!"
     - Progress: "2/3 verification steps completed"
   
   **OR in Demo Mode:**
   - Click "**Generate Demo Code**" button (if enabled)
   - Code auto-fills
   - Click "Verify"

5. **Step 4 - SMS Verification**
   - You should see "📱 SMS Verification" panel
   - Phone shown: YOUR_PHONE_HERE
   - Click "**Send Code to Phone**" button
   - **Expected:**
     - Message: "Verification code sent to your phone"
     - Check your phone for SMS message
     - Message: "Your ZTNA verification code is: 123456\n\nValid for 5 minutes."
   - Enter the 6-digit code from SMS
   - Click "**Verify**"
   - **Expected:**
     - Success message: "✓ SMS verification successful!"
     - Progress: "3/3 verification steps completed"

6. **Step 5 - Complete Sign-in**
   - All 3 MFA methods should be verified
   - Progress shows: "3/3 verification steps completed"
   - Click "**Complete Sign-in →**"
   - **Expected:**
     - Proceeds to "Waiting for manager approval" screen
     - Shows request ID, employee info, device, connection
     - Progress bar animates

7. **Step 6 - Manager Approval**
   - Open Manager Console (run `python ztna.py` → Production Mode → Ztna/Ztna123)
   - Go to "Sign-in Requests" tab
   - See testuser's pending request
   - Click "Approve"
   - **Expected:**
     - Employee Portal automatically updates
     - Shows workspace with applications

## Testing Error Conditions

### Test Invalid Codes

1. **Invalid Email Code**
   - Send email code
   - Enter wrong 6-digit code (e.g., "000000")
   - Click "Verify"
   - **Expected:** Error "Invalid code. 2 attempts remaining."

2. **Invalid TOTP Code**
   - Enter wrong 6-digit code
   - Click "Verify"
   - **Expected:** Error "Invalid authenticator code"

3. **Invalid SMS Code**
   - Send SMS code
   - Enter wrong 6-digit code
   - Click "Verify"
   - **Expected:** Error "Invalid code. 2 attempts remaining."

### Test Expiry

1. **Expired Code**
   - Send email or SMS code
   - Wait 6 minutes (codes expire after 5 minutes)
   - Try to verify code
   - **Expected:** Error "Code expired. Please request a new code."

### Test Rate Limiting

1. **Multiple Code Requests**
   - Click "Send Code to Email"
   - Immediately click "Send Code to Email" again
   - **Expected:** Error "Please wait X seconds before requesting a new code"

### Test Max Attempts

1. **Too Many Failed Attempts**
   - Send email code
   - Enter wrong code 3 times
   - **Expected:** 
     - After 3rd attempt: "Invalid code. Maximum attempts exceeded. Please request a new code."
     - Code is deleted (must request new one)

### Test Incomplete MFA

1. **Try to Complete Without All Steps**
   - Verify only Email (1/3)
   - Skip TOTP and SMS
   - Click "Complete Sign-in →"
   - **Expected:** Error "Please complete TOTP verification before continuing"

## Troubleshooting

### Email Not Received
- Check spam/junk folder
- Verify Gmail SMTP credentials in `.env.production`
- Check console logs for email errors
- Try with different email address

### SMS Not Received
- Verify Twilio credentials in `.env.production`
- Check phone number format (should include country code, e.g., +1234567890)
- Verify Twilio account has SMS credits
- Check Twilio dashboard for delivery status
- Try with different phone number

### TOTP Code Invalid
- Verify TOTP secret was entered correctly in authenticator app
- Check device time is synchronized (TOTP depends on accurate time)
- Try Generate Demo Code button (if in demo mode)
- Code changes every 30 seconds - enter fresh code

### No MFA Panels Showing
- Verify user has mfa_methods configured: ["email", "totp", "sms"]
- Check production_data/users.json
- User should have "mfa_methods": ["email", "totp", "sms"]

### Code Not Logged in Demo Mode
- Set ZTNA_DEMO_OTP=1 in `.env.production`
- Or set DEMO=1
- Codes will appear in console: `[DEMO] EMAIL MFA code for testuser: 123456`

## Success Indicators

✅ Email received with 6-digit code
✅ SMS received with 6-digit code
✅ TOTP code from authenticator app works
✅ Progress indicator updates after each verification
✅ All 3 MFA methods must be completed before sign-in
✅ Error messages display for invalid/expired codes
✅ Rate limiting prevents code spam
✅ Sign-in proceeds to manager approval after all MFA complete

## Demo Mode Shortcuts

If testing without real email/SMS:

1. **Set Demo Mode:**
   ```bash
   # In .env.production or .env
   ZTNA_DEMO_OTP=1
   ```

2. **Check Console for Codes:**
   - After clicking "Send Code to Email", check console:
     ```
     [DEMO] EMAIL MFA code for testuser: 123456
     ```
   - After clicking "Send Code to Phone", check console:
     ```
     [DEMO] SMS MFA code for testuser: 654321
     ```

3. **Use Generate Demo Code for TOTP:**
   - "Generate Demo Code" button will be enabled
   - Click to auto-fill TOTP code

## Notes

- Codes are **single-use** - each code can only be verified once
- Codes **expire after 5 minutes**
- Maximum **3 failed verification attempts** per code
- Must wait **60 seconds** between code requests (rate limiting)
- All MFA methods configured for user **must be completed**
- MFA verification happens **before** manager approval request

## Clean Up After Testing

```bash
# To remove test user and start fresh:
cd c:\Users\<user>\Downloads\ZTNA\ztna_files

# Delete test user from production_data/users.json
# (Edit file manually or use Manager Console to delete user)

# Or reset entire production data:
rmdir /s /q production_data
python setup_production.py
```

## Support

If you encounter issues:
1. Check console logs for error messages
2. Verify .env.production configuration
3. Test Twilio credentials with test_twilio.py
4. Verify email/phone numbers are correct
5. Check audit.jsonl for MFA events
