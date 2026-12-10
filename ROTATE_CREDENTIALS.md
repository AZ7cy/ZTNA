# 🔄 Credential Rotation Guide

## ⚠️ IMPORTANT: Rotate Your Twilio Credentials Now

Your Twilio credentials were mentioned in our conversation and may have been visible. As a security best practice, **you should rotate them immediately**.

## 🔐 Step 1: Rotate Twilio Credentials

### Option A: Regenerate Auth Token (Recommended)
1. Go to https://console.twilio.com/
2. Navigate to **Account > API keys & tokens**
3. Find your **Auth Token** section
4. Click **Show** then click **Hide** (or **Regenerate**)
5. If there's a "Create new token" or "Regenerate" button, click it
6. Copy the new auth token

### Option B: Create New API Key (More Secure)
1. Go to https://console.twilio.com/
2. Navigate to **Account > API keys & tokens**
3. Click **Create API Key**
4. Give it a name (e.g., "ZTNA Production")
5. Select **Standard** key type
6. Click **Create API Key**
7. **Important**: Copy both the SID and Secret immediately (you won't see the secret again!)

**Using API Keys in .env:**
```ini
# Instead of using Account SID + Auth Token
TWILIO_ACCOUNT_SID=SKxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_api_key_secret_here
TWILIO_FROM_NUMBER=+1234567890
```

## 📧 Step 2: Update Your .env File

After rotating, update your local `.env` file:

```bash
c:\Users\<user>\Downloads\ZTNA\ztna_files\.env
```

Replace the old credentials:
```ini
# OLD - REPLACE THESE (your current credentials)
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# NEW - USE YOUR ROTATED CREDENTIALS
TWILIO_ACCOUNT_SID=your_new_sid_here
TWILIO_AUTH_TOKEN=your_new_token_here
```

## 🔐 Step 3: Update Production Config

If you're using production mode, update `.env.production` too:

```bash
c:\Users\<user>\Downloads\ZTNA\ztna_files\.env.production
```

Update the same Twilio credentials there.

## ✅ Step 4: Test New Credentials

Run the test script to verify everything works:

```bash
cd c:\Users\<user>\Downloads\ZTNA\ztna_files
python test_twilio.py
```

It should:
- ✅ Connect to Twilio successfully
- ✅ Show your account status
- ✅ Optionally send a test SMS

## 🛡️ Step 5: Revoke Old Credentials (If Using API Keys)

If you created a new API key:
1. Go back to Twilio Console
2. Navigate to **Account > API keys & tokens**
3. Find your old API key
4. Click **Delete** or **Revoke**

This ensures the old key can't be used even if someone has it.

## 📋 Verification Checklist

After rotation:
- [ ] New Twilio Auth Token generated
- [ ] `.env` file updated with new credentials
- [ ] `.env.production` updated (if using production mode)
- [ ] `test_twilio.py` runs successfully
- [ ] ZTNA system launches without errors
- [ ] SMS alerts still work (test by triggering an alert)
- [ ] Old credentials revoked (if using API keys)

## 🎯 Why Rotate?

Your Twilio credentials were:
- ✅ **Never committed to Git** - Good!
- ✅ **Not in public GitHub repo** - Safe!
- ⚠️ **Mentioned in our conversation** - Potentially visible

Even though they weren't publicly exposed in Git, rotating them is a **security best practice** to ensure they remain private.

## 🔒 Going Forward

### For .env Files
- ✅ Already in `.gitignore` - Won't be committed
- ✅ Local to your machine only
- ✅ Not synced to GitHub

### For Gmail App Passwords
Your Gmail app password (if configured) is also safe:
- ✅ Not in Git history
- ✅ Protected by `.gitignore`
- ⚠️ Consider rotating it too if you want maximum security

To rotate Gmail app password:
1. Go to https://myaccount.google.com/apppasswords
2. Remove the old "ZTNA" app password
3. Create a new one
4. Update `ZTNA_SMTP_PASS` in `.env` and `.env.production`

## 🆘 If You Have Issues

### "Authentication Failed" After Rotation
- Double-check you copied the full token (no spaces/newlines)
- Verify the SID and Token match (SID starts with `AC` or `SK`)
- Make sure `.env` file has no quotes around values

### "Cannot Connect to Twilio"
- Check your internet connection
- Verify the credentials in Twilio Console
- Run `python test_twilio.py` for detailed error messages

### Still Not Working?
- Regenerate the credentials again
- Try creating an API Key instead of using Auth Token
- Check Twilio account status (not suspended/locked)

---

## ✅ Summary

**What We Fixed:**
1. ✅ Enhanced `.gitignore` to block all sensitive files
2. ✅ Removed `test_twilio.py` from Git tracking
3. ✅ Added `SECURITY_NOTICE.md` with safety guidelines
4. ✅ Verified no credentials in Git history

**What You Need to Do:**
1. 🔄 **Rotate Twilio credentials** (Auth Token or create API Key)
2. 📝 **Update `.env` file** with new credentials
3. 📝 **Update `.env.production`** (if using production)
4. ✅ **Test with** `python test_twilio.py`

**Takes only 5 minutes and ensures your credentials are 100% secure!**

