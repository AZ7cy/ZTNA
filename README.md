<p align="center">
  <img src="assets/ztna_gui_logo.png" alt="ZTNA Logo" width="400"/>
</p>

# ZTNA Access Workspace - Native Desktop GUI

This package integrates the employee portal and ZTNA manager console into the main `ztna.py` application as a **native Tkinter desktop GUI**. It supports both demo mode (testing/learning) and production mode (real deployments).

## 🚀 Quick Start

```batch
python ztna.py
```

A **mode selection window** opens first: choose **Demo** or **Production** and click **Start ZTNA** (Cancel exits without touching any data). It works from any folder: configuration and data are always read next to `ztna.py`. If the production files are missing, the Production option is disabled and the window names the missing file.

### Demo Mode (Testing & Learning)
```batch
# Windows: Double-click this file (skips the mode window and creates new demo passwords on every launch)
START_DEMO.bat
```

Demo mode includes:
- 20 pre-made users, with their passwords shown in the **Demo credentials** window on every launch
- Simple sign-in: password, then manager approval (the demo users are fake, so there is no email, SMS, authenticator or face step)
- Localhost-only binding (127.0.0.1)
- Instant setup, no configuration

### Production Mode (Real Deployment)
```batch
# Step 1: Run the interactive setup wizard (creates .env.production and production_data/users.json on this computer)
python setup_production.py

# Step 2: Test locally with production config (or choose Production in the mode window)
START_PRODUCTION_GUI.bat

# Step 3: Deploy the production server
START_PRODUCTION.bat
```

See **[PRODUCTION_SETUP.md](PRODUCTION_SETUP.md)** for the step-by-step production setup guide for new managers.

## Installation

1. Install Python 3.10 or newer from python.org. Make sure the standard Tk/Tcl component is included.
2. Install all dependencies: `python -m pip install -r requirements-enterprise.txt`
   The desktop GUI needs them too: `cryptography` (encrypted authenticator secrets), `pillow` (logo), `opencv-python` and `mediapipe>=0.10.33` (face recognition with liveness checks), `twilio` (SMS) and `websockets` (live updates between windows). MediaPipe 0.10.30 does not work on Windows.
3. The face models are included in `models/` (YuNet face detector, SFace face recognizer, MediaPipe face landmarker).
4. Choose your mode (demo or production) and launch.

## Two Operating Modes

### 🧪 Demo Mode
- **Purpose:** Testing, learning, demonstrations
- **Users:** 20 pre-made users (alice, bob, carol, etc.)
- **Passwords:** Shown in the Demo credentials window on every launch; `START_DEMO.bat` creates new ones each time
- **Sign-in:** Password, then manager approval
- **Network:** Localhost only (127.0.0.1:8443)
- **Data:** Stored in `desktop_data_gui/`
- **Setup:** None required, works out-of-box

### 🚀 Production Mode
- **Purpose:** Real-world deployments
- **Users:** Real accounts created with `python setup_production.py` (and the manager console's Users tab)
- **Sign-in:** Password, a one-time code by email, SMS or WhatsApp (or an authenticator app), face recognition with liveness checks, then manager approval
- **Network:** Network-ready (configurable binding)
- **Data:** Stored in `production_data/`
- **Setup:** Run `python setup_production.py` wizard

Features:
- ✅ Multi-factor authentication in production (email/SMS/WhatsApp one-time codes, authenticator app, face recognition with liveness)
- ✅ Real-time security alerts (30 alert types, see below)
- ✅ Email/SMS/Webhook notifications
- ✅ Zero Trust access control
- ✅ Tamper-evident audit chain
- ✅ SIEM dashboard

## Your data stays on your computer

`.env`, `.env.production`, `production_data/` and `desktop_data_gui/` are ignored by git and never committed. The repository contains no accounts, passwords, keys, email addresses or phone numbers. A new manager runs `python setup_production.py` on their own computer to create their own settings and accounts.

## Manager credentials

**Demo mode** has built-in manager credentials:

- Username: `Ztna`
- Password: `Ztna123`

These are for the isolated desktop demonstration only. **Production mode has no built-in manager password:** set `ZTNA_MANAGER_USER` and `ZTNA_MANAGER_PASSWORD` in your local `.env.production`; the web manager login also needs `ZTNA_MANAGER_LOGIN_ENABLED=1` and refuses every attempt while no credentials are configured.

## What's new: employee + manager consoles

- The launcher opens **separate Employee and Manager windows** that share the same in-process policy engine and audit chain.
- An employee's sign-in appears in the manager's **Sign-in requests** tab. Approval opens one session; denial and manager notes are shown to the employee. Requests expire after 10 minutes, approvals after 5.
- An in-process event queue wakes the manager UI quickly when sign-ins, session controls, or temporary app exceptions change; a slower refresh remains as a recovery/safety net.
- Manager session controls include **revoke session**, **sign user out everywhere**, **require fresh MFA on the next app request**, and **block a device** (including ending sessions on that device for the running lab).
- The sign-in request context includes recent failed logins, device management/health, recent location signal and the last approved sign-in. A deliberate bulk-approval action is limited to pending office requests from managed devices scoring 90+ health; the manager must confirm it.
- Employees can request a **temporary app exception** with a business justification when role/segment assignment excludes an application. Manager approval grants only that application for one hour and does not bypass device, MFA, location, time, risk or audit checks.
- Employee workspace includes **My activity**, a session-expiry warning with optional fresh-MFA extension, and remembers the last username/device/location (never the password or OTP).
- Manager Events, Audit and Sign-in requests support text filtering. Sign-in requests can be exported to CSV; Audit has a daily summary. Alert actions distinguish reviewed, false alarm, and incident confirmed (which signs the user out everywhere).
- All windows must run in the **same process** (one launcher): the audit chain is single-writer, so separate program instances cannot safely share this local state.

## Employee sign-in

**Demo mode:** pick the user and device, enter the password from the Demo credentials window, and the request goes straight to the manager for approval.

**Production mode:**

1. Username, password and registered device.
2. Choose how to receive the code: **Email**, **SMS** or **WhatsApp**. WhatsApp is offered only when a Twilio WhatsApp sender is configured and the account has a phone number; it delivers the phone (SMS) code.
3. Enter the 6-digit one-time code (valid 5 minutes, single use, 3 attempts; **Resend Code** after 60 seconds) or a code from the authenticator app. `ZTNA_MFA_REQUIRED_COUNT` sets how many of the account's methods must be verified (unset = all of them).
4. Face recognition. The first time, the employee gives consent and enrolls: look straight, turn the head left, turn it right, then blink. Later sign-ins check the face and two random liveness challenges (blink, turn left or turn right). With `ZTNA_FACE_REQUIRED=0` the employee may skip this step; the skip is recorded in the audit log.
5. The manager approves the request and the workspace opens.

An account marked `"verification_exempt": true` in your local `production_data/users.json` skips steps 2-4 (password and manager approval still apply). Use it only for test accounts; every other account keeps the full verification.

The demo roster includes engineering, DevOps, security, HR, finance, sales, support, legal, executive and admin roles. The available resource catalogue includes the wiki, HR database, admin panel, source code, CI/CD, CRM, finance ledger, support desk, legal vault, SIEM console and executive reports.

## Employee workspace

The employee UI shows identity/session context, device trust score, and role-eligible resources. Clicking **Request access** invokes the same policy engine used by the main application. A resource request evaluates role-based access, micro-segmentation, device posture, location, allowed hours, MFA freshness, risk, and audit availability. A successful decision displays synthetic sample content; blocked requests do not return resource content. Step-up MFA can be verified and then the request retried; in demo mode **Generate code** fills in the code.

## Manager console

The manager view contains:

- Overview and recent decisions
- Sign-in approval queue with context and CSV export
- Temporary application exception queue (one-hour scoped grants)
- Access event log with search/filter
- Active sessions, session revocation, sign-out-everywhere, forced step-up MFA, and device blocking
- Identity and micro-segmentation eligibility
- Devices: register devices and change device health
- Users: add and edit employee accounts
- Resource policy editor
- Security alerts with reviewed / false-alarm / incident-confirmed outcomes
- Audit log view, integrity verification, JSONL export, search/filter, and daily summary

Alert acknowledgement means “reviewed/seen”; it does not approve access or resolve an incident. The audit chain is intended as tamper-evident lab evidence. If verification fails, preserve the original log and anchor files; do not edit hashes to force a pass.

## Manager console: Dashboard tab (SIEM view)

The first tab of the manager console, driven by the real audit chain, alert table, sessions and device blocks:

- **Security metrics** - denied requests, failed sign-ins, open alerts, active sessions, and an event-volume chart. Windows: 15 min / 1 h / 6 h / 24 h.
- **Event stream** - newest first, severity colour-coded, with pause/resume.
- **Threat monitoring** - a 0-100 threat level with every point explained, highest-risk identities, and active containment.
- **Alerts** - open-alert queue with Reviewed / False alarm / Confirm incident.
- **Audit integrity** - background chain verification (on open, on demand, every 5 min), anchors, a linked-block ribbon, and a red banner on failure.

Data-layer tests: `python tests/test_siem_dashboard.py`.

## Manager console: Devices tab

Lists **every** employee in the directory with the devices enrolled to them (employees with no device are shown as "No device enrolled"; devices whose owner is not in the directory are grouped separately). Each device shows health score, the five posture checks and a status (Healthy / Below score 70 / Report is stale / No report yet / Blocked). Use the search box to find an employee or device.

- **Register a device:** enter a device ID (lowercase letters, numbers and hyphens), choose the employee, tick **Company-managed** if it applies, and click **Register device**. An employee can have two or more devices; new devices appear in the employee sign-in list. A new device starts with every check at FAIL until you set its health or the employee signs in from it.
- **Change device health:** click a PASS/FAIL cell to change that check. Every change is audited; in production it is also saved to `production_data/devices.json`.

## Security alerts

Alerts go to the manager console and, when enabled, to email and SMS. Configure them in your local `.env.production`:

- Email: `ZTNA_ALERT_EMAIL_ENABLED=1`, `ZTNA_SMTP_HOST`, `ZTNA_SMTP_PORT`, `ZTNA_SMTP_USER`, `ZTNA_SMTP_PASS`, `ZTNA_EMAIL_FROM`, `ZTNA_ALERT_EMAILS`
- SMS (Twilio): `ZTNA_ALERT_SMS_ENABLED=1`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER` (a number you own in Twilio), `ZTNA_ALERT_PHONES`
- Second Twilio account (optional): `TWILIO_SECONDARY_ACCOUNT_SID`, `TWILIO_SECONDARY_AUTH_TOKEN`, `TWILIO_SECONDARY_FROM_NUMBER`. When set, it is tried first and the first account is the fallback, for alerts and for employee sign-in codes.
- WhatsApp sign-in codes (optional): `TWILIO_WHATSAPP_FROM` and/or `TWILIO_SECONDARY_WHATSAPP_FROM` (`+14155238886` is the Twilio sandbox), and `TWILIO_WHATSAPP_CONTENT_SID` for an approved authentication template outside the sandbox
- `ZTNA_DEFAULT_COUNTRY_CODE` (e.g. `+91`) is added to phone numbers typed without `+`
- `ZTNA_ALERT_IP_LOOKUP=0` turns off the online lookup of this computer's public IP and city
- Webhook (optional): `ZTNA_ALERT_WEBHOOK`

`.env.example` lists every setting with placeholder values.

Each email shows the alert type, severity and time; the user, their role and name; the device; the IP address and location; recent failed sign-ins; the password status; and the details. Device, IP and sign-in zone are captured when the alert fires (from the alert, the user's session, the sign-in in progress, or the user's registered device). For desktop sign-ins the IP is this computer's LAN and public address, and the location is the city of the public IP (looked up online, approximate). Untrusted text is escaped.

Each SMS is one 160-character message: severity, alert type and who triggered it (with their role), plus the device, IP and city while they fit. The full details are in the email.

The same alert for the same user and severity is sent at most once a minute; repeats still appear in the console.

**Sent by email and SMS (21):** MANAGER_LOGIN_FAILED, MANAGER_LOGIN / MANAGER_LOGIN_SUCCESS, MANAGER_BRUTE_FORCE, MANAGER_LOGIN_UNUSUAL_HOUR, FAILED_LOGIN, MFA_FAILURE (web and desktop step-up), MFA_REPEATED_FAILURES, MFA_MAX_ATTEMPTS_EXCEEDED, MFA_METHOD_SWITCHING, MFA_RATE_LIMITED, MFA_UNUSUAL_HOUR, FACE_VERIFY_FAILED, USER_ROLE_CHANGED, MULTIPLE_DEVICE_ACCESS, RAPID_DEVICE_SWITCH, PRIVILEGE_ESCALATION_ATTEMPT, REPEATED_ACCESS_ATTEMPTS, ADMIN_ACCESS_ATTEMPT, RAPID_RESOURCE_SCANNING, FIRST_TIME_SENSITIVE_ACCESS, OFF_HOURS_ACCESS.

**Manager console only (9):** HIGH_RISK_ACCESS_DENIED, ELEVATED_RISK_REQUEST, SEGMENT_VIOLATION, REPEATED_DENIALS, BRUTE_FORCE_SUSPECTED, SHIFT_VIOLATION, IMPOSSIBLE_TRAVEL, EXTRA_ACCESS_REQUEST, EXTRA_ACCESS_PATTERN.

## Sign-in requests: history, logging and live counters

- **Every outcome is closed out in the audit chain.** Besides PENDING / approved / denied, a request that is superseded by a newer one, cancelled by the employee, left unanswered (10 min) or approved but never used (5 min) now writes a closing `REVOKE` entry, so nothing stays "PENDING" in the log forever.
- **Persistence.** `signin_requests` gained `closed_at` and `closed_reason` (existing databases are migrated automatically). An unused approval stays recorded as "approved by X, not used". The old behaviour of deleting all requests older than 7 days at every start is replaced by `ZTNA_SIGNIN_HISTORY_DAYS` (default 90; only closed requests are ever pruned, never pending ones). The audit chain remains the permanent record.
- **Approval history.** The Sign-in requests tab has a Waiting / History / All switch, shows the outcome, who decided, when it was decided or closed, and the reason, and a timeline line for the selected request. Export CSV includes the new columns and a readable outcome.
- **Live counters.** Tab headings show `Sign-in requests (n)`, `App exceptions (n)` and `Alerts (n · m high)`; the header band summarises them; the Dashboard's Alerts heading shows the open count. They refresh immediately on sign-in, exception and alert events.

## Extra-access alerts

Employee requests for access beyond their role raise a tracked alert (HIGH for sensitive apps, unmanaged or weak devices, or a pattern of requests), closed automatically by the manager's decision, with expiry and a timeline on the App-exceptions tab. New settings: `ZTNA_EXCEPTION_REQUEST_TTL` (seconds an unanswered request stays open, default 86400). The history retention setting `ZTNA_SIGNIN_HISTORY_DAYS` now also applies to extra-access requests.

## Security and demo limitations

This is a **desktop lab/simulation**, not a production-ready remote access gateway. The policy and audit logic is exercised locally, while resource previews are synthetic data. Device health set in the Devices tab (in either mode) is a manager-entered record, not genuine endpoint attestation. Production requires a real identity provider, managed-device attestation, secure deployment, key management, TLS, centralized monitoring and operational incident response. Face recognition needs a camera and currently runs on Windows only.

Because the desktop GUI is standalone and intentionally does not run a network service, windows opened from one launcher share live state, but a separate launcher on another laptop does not. Cross-laptop live operation requires a shared authenticated backend over the LAN or a central service; it cannot be achieved by a standalone GUI alone.

This package does **not** yet implement cross-laptop synchronization or a persistent manager account store with mandatory manager TOTP: the manager console signs in with a username and password only. Device blocks are in-memory for the current process; use the database-backed enterprise/admin control plane for persistent production enforcement.

## Source layout

`ztna.py` is the entry point and import name, as before. The code itself is split into 34 ordered parts in
[`ztna_lab/`](ztna_lab/README.md) (configuration, crypto, audit chain, policy engine, HTTP gateway, enterprise API,
DNS, GUI portals, MFA, alerts, facial recognition, ...). The entry point runs them in order in one shared namespace, so the program behaves exactly
like the former single file. Keep the `ztna_lab` folder next to `ztna.py`. `face_worker.py` runs the camera checks in a separate process and reads the models from `models/`.

## Desktop app (optional)

Builds `ZTNA.exe` with the ZTNA logo as its icon and adds a desktop shortcut (PowerShell, run in this folder):

```powershell
python -m pip install --upgrade pyinstaller pillow
python -c "from PIL import Image; im=Image.open('assets/ztna_gui_logo.png').convert('RGBA'); s=max(im.size); sq=Image.new('RGBA',(s,s),(0,0,0,0)); sq.paste(im,((s-im.width)//2,(s-im.height)//2)); sq.save(r'$env:TEMP\ztna.ico', sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])"
@'
import os, shutil, subprocess, sys
here = os.path.dirname(sys.executable)
py = shutil.which("pythonw") or shutil.which("python")
subprocess.Popen([py, os.path.join(here, "ztna.py"), "gui"], cwd=here)
'@ | Set-Content -Encoding utf8 "$env:TEMP\ztna_launcher.py"
python -m PyInstaller --noconfirm --onefile --windowed --name ZTNA --icon "$env:TEMP\ztna.ico" --distpath . --workpath "$env:TEMP\ztna_build" --specpath "$env:TEMP\ztna_build" "$env:TEMP\ztna_launcher.py"
$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'ZTNA.lnk')); $s.TargetPath = "$PWD\ZTNA.exe"; $s.WorkingDirectory = "$PWD"; $s.Save()
```

`ZTNA.exe` starts `ztna.py`, so it always uses your current `.env.production` (no rebuild after changing settings such as SMS). Keep it in this folder; the computer needs Python and the requirements installed. Do not commit `ZTNA.exe`.

## Tests

```powershell
python tests/run_suite.py
python ztna.py selftest
```

Latest local run on Windows: the suite ran 149 tests with 3 failures, all in the systemd unit test (Windows paths cannot be quoted for systemd); the built-in self-test reported 7 passed, 7 skipped, 0 failed.
