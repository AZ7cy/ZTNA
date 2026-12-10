# ✅ Your ZTNA Configuration

## 📱 Twilio SMS Alerts - CONFIGURED & TESTED

**Status:** ✅ **Connected Successfully**

### Your Twilio Account
- **Account Type:** Trial (perfect for testing!)
- **Account Name:** My First Twilio Account
- **Account Status:** Active
- **Phone Number:** +1234567890

### Configuration
```ini
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_FROM_NUMBER=+1234567890
ZTNA_ALERT_PHONES=+1234567890
```

✅ **SMS alerts will be sent to your phone (+1234567890)**

---

## 📧 Email Configuration - NOT CONFIGURED YET

**Status:** ⏳ Pending

Email MFA and email alerts will print codes/alerts to console until you configure SMTP.

### To Configure Email (Optional):

**Option 1: Gmail (Recommended)**
1. Go to https://myaccount.google.com/apppasswords
2. Create app password for "ZTNA"
3. Add to `.env`:
```ini
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=your.email@gmail.com
ZTNA_SMTP_PASS=your-16-char-app-password
ZTNA_EMAIL_FROM=your.email@gmail.com
ZTNA_ALERT_EMAIL_ENABLED=1
ZTNA_ALERT_EMAILS=manager@company.com
```

**Option 2: Use Without Email**
- System works perfectly without email configured
- MFA codes print to console
- Alerts print to console
- SMS alerts still work!

---

## 🚀 How to Launch

### Option 1: With .env Configuration (Recommended)
```bash
START_ZTNA_WITH_CONFIG.bat
```
This loads your Twilio credentials from `.env` file.

### Option 2: Regular Launch
```bash
START_ZTNA_GUI.bat
```
But you'll need to set environment variables manually.

---

## 🧪 Test Your Setup

### Test Twilio Connection
```bash
python test_twilio.py
```
This will:
1. Load credentials from `.env`
2. Connect to Twilio
3. Show account status
4. Optionally send test SMS

### Test ZTNA GUI
1. Run `START_ZTNA_WITH_CONFIG.bat`
2. Sign in as any user (alice, bob, etc.)
3. Access resources to trigger alerts
4. Check your phone for SMS notifications!

---

## 📊 What Triggers SMS Alerts

| Alert Type | When It Triggers |
|------------|------------------|
| **OFF_HOURS_ACCESS** | Resource accessed outside allowed hours |
| **IMPOSSIBLE_TRAVEL** | Location change > 800 km/h |
| **MULTIPLE_DEVICE_ACCESS** | 3+ devices in 5 minutes |
| **PRIVILEGE_ESCALATION** | Admin access attempt after normal use |
| **BRUTE_FORCE** | 3+ failed login attempts |
| **HIGH_RISK_DENIED** | Very high-risk access denied |

**SMS Example:**
```
ZTNA HIGH!!: OFF_HOURS_ACCESS | User:alice | Accessed admin-panel at 23:00 (allowed: 09:00-18:00)
```

---

## 🔒 Security Notes

### ⚠️ Twilio Trial Account Limitations
- Can only send SMS to **verified numbers**
- To verify more numbers: Twilio Console > Phone Numbers > Verified Caller IDs
- Upgrade account to send to any number

### ✅ Your .env File Security
- **Never commit to Git** (already in `.gitignore`)
- **Don't share** your Auth Token
- **Keep it local** to your machine only

### 🔄 To Add More Alert Recipients
Edit `.env`:
```ini
# Add multiple numbers (comma-separated)
ZTNA_ALERT_PHONES=+1234567890,+911234567890,+919876543210
```

**Remember:** Trial accounts need each number verified in Twilio!

---

## 📞 Twilio Trial Account Tips

### Add More Phone Numbers (Free)
1. Go to https://console.twilio.com/
2. Phone Numbers > Manage > Verified Caller IDs
3. Click "+" to add number
4. Enter phone number
5. Enter verification code you receive
6. Add to `.env` ZTNA_ALERT_PHONES

### Upgrade Account (If Needed)
- Go to Twilio Console > Billing
- Add credit card
- Now can send to any number (not just verified)
- Pay-as-you-go: ~$0.0075 per SMS in India

---

## 🎯 Next Steps

1. ✅ **Twilio configured** - You're done!
2. ⏳ **Test SMS alerts** - Launch ZTNA and trigger an alert
3. ⏳ **Configure email** (optional) - Add SMTP credentials
4. ⏳ **Add more recipients** (optional) - Verify numbers in Twilio

---

## 🆘 Troubleshooting

### SMS Not Received?

**Check 1:** Trial Account Restrictions
- Trial can only send to verified numbers
- Verify number in Twilio Console

**Check 2:** Phone Number Format
- Must include country code: `+1234567890`
- No spaces, dashes, or parentheses

**Check 3:** Twilio Balance
- Trial account has $15.50 credit
- Check balance in Twilio Console

**Check 4:** Test Connection
```bash
python test_twilio.py
```

### "Authentication Error"?
- Check TWILIO_AUTH_TOKEN in `.env`
- Regenerate token in Twilio Console if needed

---

## 📝 Your Current Settings Summary

```ini
# SMS Alerts
ZTNA_ALERT_SMS_ENABLED=1
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_FROM_NUMBER=+1234567890
ZTNA_ALERT_PHONES=+1234567890

# Email Alerts  
ZTNA_ALERT_EMAIL_ENABLED=0  (not configured yet)

# MFA Methods
ZTNA_MFA_METHODS=totp,email  (email prints to console)

# Demo Mode
ZTNA_DEMO=1
ZTNA_DEMO_OTP=1
ZTNA_DEMO_ROTATE_PASSWORDS=1
```

---

**✅ You're all set! Launch ZTNA and you'll receive SMS alerts on your phone!** 🎉
