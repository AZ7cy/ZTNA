# Production Setup Guide

Step-by-step setup of ZTNA production mode for a new manager. Everything you create here (settings, keys, accounts, devices) stays on your computer: `.env.production` and `production_data/` are ignored by git and must never be shared or committed.

## 1. Requirements

- Windows 10/11 with a webcam (face recognition runs on Windows only)
- Python 3.10 or newer from python.org, with the Tk/Tcl component
- In this folder: `python -m pip install -r requirements-enterprise.txt`
  (MediaPipe must be 0.10.33 or newer; the face models are already in `models/`)
- Optional: a Gmail account for email codes and alerts, and a Twilio account (or two) for SMS and WhatsApp

## 2. Run the setup wizard

```batch
python setup_production.py
```

(or double-click `RUN_PRODUCTION_SETUP.bat`). The wizard asks for:

| Step | What it asks | Notes |
|---|---|---|
| First account | Username, password (8+ characters), email | Created with role `admin` and sign-in methods authenticator app + email. The wizard prints the account's **TOTP secret** once: add it to Google Authenticator or Authy ("Enter a setup key"). |
| Keys | Nothing | Generates the JWT, admin, session-wrap and audit-anchor keys. |
| Email (optional) | SMTP host, port, username, password, from address, manager email(s) for alerts | See section 3. |
| SMS (optional) | Twilio Account SID, Auth Token, From number, manager phone(s) for alerts | See section 3. |
| Webhook (optional) | Slack/Teams/Discord webhook URL | |
| Network | Bind address, port, allowed hosts, office/home network ranges | Defaults are fine for testing on one computer. |

It writes `.env.production` and `production_data/users.json` next to `ztna.py`. Running it again asks before overwriting an existing `.env.production`.

## 3. Finish `.env.production`

Open `.env.production` in a text editor and check these settings.

**Manager console login (required).** Production has no built-in manager password; without these lines nobody can open the manager console:

```
ZTNA_MANAGER_USER=choose-a-username
ZTNA_MANAGER_PASSWORD=choose-a-strong-password
ZTNA_MANAGER_LOGIN_ENABLED=1
```

Do not reuse the demo manager password from the README: it is public, so anyone who has read it could open your manager console.

**Email (codes and alerts).** For Gmail: turn on 2-Step Verification for the Google account, create an **App password** (Google Account > Security > App passwords) and paste the 16 characters without spaces:

```
ZTNA_SMTP_HOST=smtp.gmail.com
ZTNA_SMTP_PORT=587
ZTNA_SMTP_USER=your-address@gmail.com
ZTNA_SMTP_PASS=your-16-character-app-password
ZTNA_EMAIL_FROM=your-address@gmail.com
ZTNA_ALERT_EMAIL_ENABLED=1
ZTNA_ALERT_EMAILS=manager@your-company.com
```

**SMS (codes and alerts).** `TWILIO_FROM_NUMBER` must be a phone number you own in your Twilio account. Trial accounts can only send to numbers listed under Verified Caller IDs. Write phone numbers with the country code, for example `+911234567890`:

```
ZTNA_ALERT_SMS_ENABLED=1
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_FROM_NUMBER=+1XXXXXXXXXX
ZTNA_ALERT_PHONES=+911234567890
```

`python check_twilio_account.py` shows what your Twilio account still needs.

Employee phone numbers typed without `+` (for example `9876543210`) get the default country code:

```
ZTNA_DEFAULT_COUNTRY_CODE=+91
```

**Second Twilio account (optional).** When all three lines are set, this account is tried first for alerts and sign-in codes; the account above becomes the fallback:

```
TWILIO_SECONDARY_ACCOUNT_SID=your-second-account-sid
TWILIO_SECONDARY_AUTH_TOKEN=your-second-auth-token
TWILIO_SECONDARY_FROM_NUMBER=+1XXXXXXXXXX
```

**WhatsApp codes (optional).** Employees can then choose WhatsApp for their sign-in code. For testing, use the Twilio sandbox sender: each employee first sends the sandbox join code (shown in Twilio Console > Messaging > Try it out > Send a WhatsApp message) from their WhatsApp to +1 415 523 8886. For real use, register your own WhatsApp sender and get an authentication template approved, then put its Content SID (`HX...`) here:

```
TWILIO_WHATSAPP_FROM=+14155238886
TWILIO_SECONDARY_WHATSAPP_FROM=+14155238886
TWILIO_WHATSAPP_CONTENT_SID=
```

**Alert IP and location.** Alert emails and SMS show this computer's public IP and its city, looked up online (ipify, ipapi.co, ipwho.is). To turn the lookup off:

```
ZTNA_ALERT_IP_LOOKUP=0
```

`.env.example` lists all of these settings.

**Sign-in strictness.**

```
# How many of an account's methods must be verified (remove the line to require all of them)
ZTNA_MFA_REQUIRED_COUNT=1
# 1 = face check required; 0 = employees may skip it (the skip is audited)
ZTNA_FACE_REQUIRED=1
ZTNA_FACE_SIMILARITY_THRESHOLD=0.363
```

Keep comments on their own lines: text after a value on the same line becomes part of the value.

Restart the program after every change to `.env.production`.

## 4. Start production mode

```batch
python ztna.py
```

Choose **Production** in the mode window and click **Start ZTNA** (or double-click `START_PRODUCTION_GUI.bat`). If Production is greyed out, the window names the missing file; run the wizard again.

## 5. Add employees and devices (manager console)

1. Open the manager console from the launcher and sign in with `ZTNA_MANAGER_USER` / `ZTNA_MANAGER_PASSWORD`.
2. **Users** tab > **Add User**: username, name, email, phone (with country code), password, role, shift, sign-in methods, and the employee's first device. After saving, copy the shown **TOTP secret** to the employee for their authenticator app.
3. **Devices** tab:
   - **Register a device** adds more devices for any employee (an employee can have two or more). The account created by the wizard has no device yet: register one for it before it can sign in.
   - Click a PASS/FAIL cell to set a device's health checks (OS up to date, disk encrypted, firewall, antivirus, company-managed). Changes are audited and saved.
4. **Policies** tab: adjust each application's minimum device health, hours and MFA age if needed.

Roles decide which applications an employee can request: wiki (all roles), HR database (hr, admin), finance ledger (finance, executive, admin), legal vault (legal, executive, admin), executive reports (executive, finance, admin), and so on.

## 6. Employee sign-in

1. Choose the account and device, then enter the password.
2. Choose **Email**, **SMS** or **WhatsApp** for the one-time code (WhatsApp appears only when it is configured and the account has a phone number).
3. Enter the 6-digit code (valid 5 minutes, single use, 3 attempts; **Resend Code** after 60 seconds) or the current code from the authenticator app, tick the method(s) and click **Complete Sign-in**.
4. Face recognition. The first time, the employee gives consent and enrolls: look straight, turn the head to their left, turn it to their right, then blink. Each step must be done within 20 seconds, or enrollment fails and can be retried. Later sign-ins check the face plus two random liveness challenges (blink, turn left, turn right). Press ESC in the camera window to cancel.
5. The request appears in the manager's **Sign-in requests** tab; after approval the employee's workspace opens.

For a test account only, add `"verification_exempt": true` to that account in `production_data/users.json` (with the program closed). It then skips steps 2 to 4; the password and manager approval still apply.

## 7. Alerts

With email/SMS enabled, the manager receives 21 alert types by email and SMS (failed and successful manager logins, brute force, failed employee sign-ins, MFA failures, face failures, role changes, multi-device use, privilege escalation, scanning, first access to sensitive apps, off-hours access). Nine more appear only in the manager console's Alerts tab. The same alert for the same user is sent at most once a minute. See the README for the full list.

- **Email:** alert type, severity and time; the user, role and name; device; IP address and location; recent failed sign-ins; password status; and the details.
- **SMS:** one 160-character message with the severity, alert type and who triggered it, plus the device, IP and city while they fit.

## 8. Server mode (optional)

`START_PRODUCTION.bat` runs `python ztna.py server`, the network gateway with the web portal. For use beyond one computer it also needs TLS certificates (`ZTNA_CERT`, `ZTNA_KEY`) and a correct `ZTNA_ALLOWED_HOSTS`; the list of required settings is at the top of `ztna.py`.

## 9. Keep it safe

- Back up `.env.production` and `production_data/` together, somewhere private. Losing `ZTNA_SESSION_WRAP_KEY` makes the stored authenticator secrets unreadable.
- Never commit or share these files, and never paste passwords or keys into documents.
- If a password, app password or token was exposed, revoke it at its provider and create a new one.

## Troubleshooting

| Problem | Fix |
|---|---|
| Production is greyed out in the mode window | `.env.production` or `production_data/users.json` is missing next to `ztna.py`: run `python setup_production.py`. |
| Manager console login fails | Set `ZTNA_MANAGER_USER`, `ZTNA_MANAGER_PASSWORD` and `ZTNA_MANAGER_LOGIN_ENABLED=1` in `.env.production`, then restart. |
| "Choose an employee account that has a registered device" | Register a device for that employee in the Devices tab. |
| Code says invalid or expired | Codes last 5 minutes and work once; click **Resend Code** (after 60 seconds) and use the newest code. Authenticator codes need the phone's clock to be correct. |
| No email arrives | Check the Gmail app password (no spaces), `ZTNA_SMTP_HOST=smtp.gmail.com`, port 587, and the spam folder. |
| No SMS arrives | `TWILIO_FROM_NUMBER` must be your Twilio number; trial accounts only reach verified numbers. Choose Email meanwhile. |
| SMS shows "delivered" in Twilio but is not in the inbox | Phones often file messages from foreign numbers as spam: check the spam/blocked folder, mark it "Not spam" and save the sender as a contact. |
| Twilio error 20003 ("not active" or "compliance profile is not approved") | The Twilio account is suspended or its identity check is unfinished: contact Twilio support, or complete the KYC in Console > Trust Hub. |
| WhatsApp code fails with Twilio error 63015 | The employee has not joined the sandbox: send the join code from their WhatsApp to +1 415 523 8886 (it lasts 72 hours). |
| Camera not available | Close other apps using the camera, check `pip show mediapipe` is 0.10.33 or newer, and that `models/` contains the three model files. With `ZTNA_FACE_REQUIRED=0` employees can skip the face step. |
