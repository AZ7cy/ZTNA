# Employee MFA Quick Reference Guide

## For Employees Using ZTNA

---

## Login Flow

### Step 1: Initial Login
- Enter your **username** and **password**
- Click **Sign In**

### Step 2: Multi-Factor Authentication (MFA)

You'll see one or more of these options depending on your configuration:

#### Option A: TOTP (Authenticator App)
- Open your authenticator app (Google Authenticator, Authy, etc.)
- Enter the 6-digit code shown
- Click **Verify**

#### Option B: Email Verification ✅ ENABLED
1. Click **"Send Code to Email"**
2. Check your email (usually arrives in 5-10 seconds)
3. Look for subject: **"ZTNA Login Verification Code"**
4. Copy the **6-digit code** (e.g., 483726)
5. Paste into the verification box
6. Click **Verify**

**Email Code Details:**
- Valid for: **5 minutes**
- Can request new code every: **60 seconds**
- Maximum attempts: **3 tries per code**

#### Option C: SMS Verification (if enabled)
- Similar to email, but code sent via text message
- Currently requires Twilio upgrade (coming in 4 days)

### Step 3: Facial Recognition (Production Mode Only)

#### First Time (Enrollment):

**You'll see:**
```
⚠️ BIOMETRIC DATA CONSENT REQUIRED

Before enrolling your face, please read and consent to the following:
• Your facial biometric data will be collected and stored securely
• Data is encrypted and stored in Windows TPM
• Used ONLY for identity verification
• NOT shared with third parties
...

✓ I consent to biometric data collection and storage

[Skip for Now]  [Start Enrollment]
```

**What to do:**
1. **Read the consent terms**
2. **Check the consent box** if you agree
3. **Options:**
   - **Have a camera?** Click **"Start Enrollment"**
   - **No camera?** Click **"Skip for Now"** (can enroll later)

**Enrollment Process** (if you have a camera):
1. Camera window opens automatically
2. Instruction panel shows steps with checkmarks:
   ```
   [  ] Position face in center
   [  ] Look straight ahead (5 sec)
   [  ] Turn head LEFT slowly
   [  ] Turn head RIGHT slowly
   [  ] Tilt UP then DOWN
   [  ] Blink naturally
   ```
3. Each step turns to `[OK]` in green as captured
4. Total time: ~15 seconds
5. Click "Complete Enrollment"

#### Subsequent Logins (Verification):

**What happens:**
1. Camera opens for face verification
2. Look at the camera
3. System verifies your identity (8 seconds)
4. Automatic liveness detection (blinks, 3D depth)
5. Access granted if match

**Can skip?** Yes! Click **"Skip Face Verification"** to proceed without face scan

---

## Email Not Arriving?

### Check These:
1. **Spam/Junk folder** - Code might be filtered
2. **Wait 15-30 seconds** - Sometimes delayed
3. **Request new code** - Wait 60 seconds, then click "Send Code to Email" again
4. **Contact admin** - Email might not be configured for your account

### Email Configuration
If you're not receiving codes, ask your administrator to:
- Verify your email is set in User Management
- Check SMTP settings are correct
- Test with a different email address

---

## Camera Issues?

### "Camera Not Detected" Warning?

**Try these:**
1. **Connect webcam** - Plug in USB webcam
2. **Enable built-in camera** - Check Device Manager
3. **Update drivers** - Windows Update → Check for updates
4. **Check permissions** - Settings → Privacy → Camera → Allow apps
5. **Restart app** - Close and reopen ZTNA

### Can't Enroll Now?
No problem! Click **"Skip for Now"** and you can:
- Enroll later from **Settings → MFA Configuration**
- Use ZTNA without facial recognition (email/TOTP still required)

---

## Security Tips

### Email Verification Codes
✅ **DO:**
- Check sender is legitimate
- Use code immediately (expires in 5 minutes)
- Request new code if expired
- Keep code confidential

❌ **DON'T:**
- Share code with anyone (including admins!)
- Reuse old codes (they expire)
- Ignore unexpected codes (contact admin)

### Facial Recognition
✅ **DO:**
- Ensure good lighting during enrollment
- Look directly at camera
- Blink naturally during verification
- Keep face visible (remove sunglasses/masks)

❌ **DON'T:**
- Let others use your face enrollment
- Share your device during verification
- Try to trick liveness detection

---

## Troubleshooting

### "Invalid verification code"
- Code might be expired (5 minutes max)
- Typo in code entry
- Too many attempts (3 max) - request new code

### "Please wait X seconds before requesting a new code"
- Rate limiting protection (60 seconds between requests)
- Wait for countdown to finish

### "Email MFA not enabled for this user"
- Contact your administrator
- They need to enable email MFA for your account
- Go to: Manager Console → User Management → Edit User → Enable Email MFA

### Face enrollment fails
- Camera might be in use by another app
- Insufficient lighting
- Face not centered
- Try again or skip for now

---

## Settings & Configuration

### Where to Manage MFA?
Once logged in:
1. Click **Settings** (or your name)
2. Go to **MFA Configuration**
3. Options:
   - Enroll face (if skipped earlier)
   - Change MFA methods
   - View MFA status

---

## Contact Support

If you continue having issues:
- **Manager Console**: Ask admin to check User Management
- **Email Issues**: Verify email configured correctly
- **Camera Issues**: IT support for hardware/drivers
- **Account Locked**: Contact administrator

---

## Quick Reference Card

| MFA Method | Setup Time | Requires | Notes |
|------------|------------|----------|-------|
| **TOTP** | 2 min | Authenticator app | Most secure, offline |
| **Email** | 1 min | Valid email | Easy, 6-digit codes |
| **SMS** | 1 min | Phone number | Coming soon (Twilio upgrade) |
| **Face** | 15 sec | Webcam | Optional, production only |

**Recommended Setup:**
1. ✅ Enable Email MFA (easiest)
2. ✅ Enable TOTP (most secure)
3. ✅ Enroll face (extra security, optional)

---

**Last Updated**: December 15, 2026  
**Version**: Production 1.0
