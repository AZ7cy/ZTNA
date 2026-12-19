# Part 29 of ztna.py - Alert notifications: Email, SMS, and webhook delivery.
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

# =====================================================================================================
#  Alert Notification System
#  Delivers security alerts via email, SMS (Twilio), and webhooks
# =====================================================================================================

ALERT_NOTIFICATION_QUEUE = queue.Queue(maxsize=500)
ALERT_STATS = {"sent": 0, "failed": 0, "last_error": None}
_alert_worker_thread = None  # Background worker thread for sending alerts
ALERT_NOTIFY_DEDUPE_SECONDS = 60  # one email/SMS per (kind, user, severity) per minute; repeats stay in the console
_ALERT_NOTIFY_LAST = {}
_ALERT_NOTIFY_LOCK = threading.Lock()

# ---- Alert context: who, which device, which IP and where, collected when the alert fires ----------------------------
_LOCAL_IP_MARKERS = {"", "desktop", "localhost", "127.0.0.1", "::1", "0.0.0.0", "unknown"}
_LOGIN_FAIL_KINDS = {"FAILED_LOGIN", "MANAGER_LOGIN_FAILED", "MANAGER_BRUTE_FORCE", "BRUTE_FORCE_SUSPECTED"}
_LOGIN_OK_KINDS = {"MANAGER_LOGIN", "MANAGER_LOGIN_SUCCESS", "MANAGER_LOGIN_UNUSUAL_HOUR"}
_NET_CACHE = {"at": 0.0, "lan": None, "public": None}
_GEO_CACHE = {}
_NET_LOCK = threading.Lock()


def _alert_snapshot(kind, user, device, details):
    """Context for an alert, taken at the moment it fires (no network calls). Device and sign-in zone come from, in
    order: the alert itself, the user's newest live session, the desktop sign-in in progress, the user's newest
    sign-in request, then the user's registered device. The IP comes from the alert text or the session; when neither
    has one, the event happened in the desktop app on this computer."""
    import re
    text = str(details or "")
    snap = {"device": device or None, "device_note": "", "ip": None, "zone": None, "fails": None,
            "signed_in": False, "this_computer": False}
    m = (re.search(r'\bIP(?:\s+Address)?:\s*(\S+)', text)
         or re.search(r'\bfrom\s+(\d{1,3}(?:\.\d{1,3}){3})\b', text))
    if m:
        candidate = m.group(1).strip("()[],;.")
        try:
            ipaddress.ip_address(candidate); snap["ip"] = candidate
        except ValueError:
            pass                                    # e.g. "IP: desktop" -> the desktop app on this computer
    sess = None
    try:
        now = time.time()
        live = [s for s in list(SESSIONS.values()) if s.get("user") == user and s.get("exp", 0) > now]
        sess = max(live, key=lambda s: s.get("created", 0), default=None)
    except Exception:
        pass
    if sess:
        snap["signed_in"] = True
        snap["device"] = snap["device"] or sess.get("device")
        snap["zone"] = sess.get("location")
        if not snap["ip"] and str(sess.get("auth_ip", "")).lower() not in _LOCAL_IP_MARKERS:
            snap["ip"] = sess.get("auth_ip")
    if not (snap["device"] and snap["zone"]):
        try:
            prefs = _load_gui_preferences()
            if user and prefs.get("username") == user:
                snap["device"] = snap["device"] or prefs.get("device") or None
                snap["zone"] = snap["zone"] or prefs.get("location") or None
        except Exception:
            pass
    if user and not (snap["device"] and snap["zone"]):
        try:
            rows = _state_read("SELECT device,location FROM signin_requests WHERE user=? AND ts>? ORDER BY ts DESC LIMIT 1",
                               (user, time.time() - 3600))
            if rows:
                snap["device"] = snap["device"] or rows[0][0]
                snap["zone"] = snap["zone"] or rows[0][1]
        except Exception:
            pass
    if user and not snap["device"]:
        try:
            owned = sorted(d for d, v in DEVICES.items() if v.get("owner") == user)
            if owned:
                snap["device"], snap["device_note"] = owned[0], " (registered device)"
        except Exception:
            pass
    if not snap["ip"] or snap["ip"].lower() in _LOCAL_IP_MARKERS:
        snap["ip"], snap["this_computer"] = None, True
    try:
        snap["fails"] = recent_fails(user) if user in USERS else None
    except Exception:
        pass
    return snap


def _this_computer_ips():
    """(LAN IP, public IP) of this computer, cached for 10 minutes. The LAN IP needs no network traffic; the public IP
    is looked up online unless ZTNA_ALERT_IP_LOOKUP=0."""
    import socket as _socket
    with _NET_LOCK:
        if time.time() - _NET_CACHE["at"] < 600:
            return _NET_CACHE["lan"], _NET_CACHE["public"]
    lan = public = None
    try:
        s = _socket.socket(_socket.AF_INET, _socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80)); lan = s.getsockname()[0]      # UDP connect sends nothing; it only picks the route
        finally:
            s.close()
    except OSError:
        pass
    if os.environ.get("ZTNA_ALERT_IP_LOOKUP", "1") != "0":
        try:
            with urllib.request.urlopen("https://api.ipify.org", timeout=3) as r:
                candidate = r.read().decode().strip()
            ipaddress.ip_address(candidate); public = candidate
        except Exception as e:
            logger.warning(f"Could not look up this computer's public IP: {e}")
    with _NET_LOCK:
        _NET_CACHE.update(at=time.time(), lan=lan, public=public)
    return lan, public


def _geolocate(ip):
    """'City, Region, Country' for a public IP (cached 1 hour), or None. Private and loopback addresses are not looked up."""
    try:
        addr = ipaddress.ip_address(ip)
        if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_unspecified:
            return None
    except ValueError:
        return None
    if os.environ.get("ZTNA_ALERT_IP_LOOKUP", "1") == "0":
        return None
    hit = _GEO_CACHE.get(ip)
    if hit and time.time() - hit[1] < 3600:
        return hit[0]
    place = None
    for url, keys in ((f"https://ipapi.co/{ip}/json/", ("city", "region", "country_name")),
                      (f"https://ipwho.is/{ip}", ("city", "region", "country"))):
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                geo = json.loads(r.read().decode())
            parts = [str(geo.get(k) or "").strip() for k in keys]
            parts = [p for i, p in enumerate(parts) if p and p not in parts[:i]]
            if parts:
                place = ", ".join(parts); break
        except Exception as e:
            logger.warning(f"Geolocation lookup failed for {ip} via {url.split('/')[2]}: {e}")
    _GEO_CACHE[ip] = (place, time.time())
    return place


def _alert_fields(kind, user, device, details, ctx=None):
    """Display values for alert emails and SMS: username, role, device, IP, location, attempts and password status."""
    import re
    ctx = ctx or _alert_snapshot(kind, user, device, details)
    text = str(details or "")
    m = re.search(r'Username attempted:\s*([^\n]+)', text)
    username = m.group(1).strip() if m else (user or "Unknown user")

    profile = USERS.get(username) or USERS.get(user) or {}
    if profile:
        full_name = f"{profile.get('first_name', '')} {profile.get('last_name', '')}".strip()
        role_short = str(profile.get('role', 'unknown'))
        role = role_short + (f" ({full_name})" if full_name else "")
    elif str(kind).startswith("MANAGER_"):
        role_short = role = "ZTNA manager console"
    else:
        role_short = role = "Not a registered account"

    device_text = f"{ctx['device']}{ctx.get('device_note', '')}" if ctx.get("device") else "Not reported"

    if ctx.get("this_computer"):
        lan, public = _this_computer_ips()
        ip_short = public or lan or "this computer"
        shown = [f"{lan} (this computer)" if lan else "This computer"] + ([f"public {public}"] if public else [])
        ip_text = ", ".join(shown)
        place = _geolocate(public) if public else None
    else:
        ip_short = ip_text = ctx["ip"]
        place = _geolocate(ctx["ip"])
        if not place:
            try:
                if ipaddress.ip_address(ctx["ip"]).is_private:
                    place = "Local network"
            except ValueError:
                pass
    zone = ctx.get("zone")
    location = place or "Location lookup unavailable"
    if zone:
        location += f" (sign-in zone: {zone})"

    m = re.search(r'Recent failures:\s*(\d+)(?:\s+(in last [^\n]+))?', text)
    if m:
        attempts = f"{m.group(1)} failed attempt{'' if m.group(1) == '1' else 's'} {m.group(2) or 'recently'}"
    elif ctx.get("fails") is not None:
        n = ctx["fails"]
        attempts = f"{n} failed sign-in{'s' if n != 1 else ''} in the last 10 minutes" if n else "No failed sign-ins in the last 10 minutes"
    else:
        attempts = "Not tracked for this account"

    if kind in _LOGIN_FAIL_KINDS:
        password = "Failed - incorrect credentials"
    elif kind in _LOGIN_OK_KINDS:
        password = "Accepted"
    elif str(kind).startswith(("MFA_", "FACE_")):
        password = "Accepted (alert raised at a later sign-in step)"
    elif ctx.get("signed_in"):
        password = "Accepted (user is signed in)"
    else:
        password = "Not part of this alert"

    m = re.search(r'Session expires in:\s*([^\n]+)', text)
    return {"username": username, "role": role, "role_short": role_short, "device": device_text,
            "device_short": ctx.get("device"), "ip": ip_text, "ip_short": ip_short, "location": location,
            "place": place, "attempts": attempts, "password": password,
            "session": f"\nSession Duration: {m.group(1).strip()}" if m else ""}


def _kind_label(kind):
    """'MFA_MAX_ATTEMPTS_EXCEEDED' -> 'MFA Max Attempts Exceeded' (acronyms stay upper case)."""
    keep = {"MFA", "IP", "SMS", "OTP", "TOTP", "RBAC"}
    return " ".join(w if w in keep else w.capitalize() for w in str(kind).split("_"))


def _alert_sms_text(severity, kind, user, fields, limit=160):
    """One-segment SMS (GSM characters only): always severity, alert type and user; device, IP and place are added only
    while they still fit."""
    who = fields["username"] if fields["username"] != "Unknown user" else (user or "unknown user")
    role = fields["role_short"]
    base = f"ZTNA {severity} alert: {_kind_label(kind)} by {who}"
    if role and role not in ("Not a registered account",):
        base += f" ({role})"
    text = base[:limit]
    for extra in (f". Device {fields['device_short']}" if fields.get("device_short") else "",
                  f". IP {fields['ip_short']}" if fields.get("ip_short") else "",
                  f", {fields['place']}" if fields.get("place") else "",
                  ". Details in email"):
        if extra and len(text) + len(extra) <= limit:
            text += extra
    return text.encode("ascii", "replace").decode()


def send_alert_email(severity, kind, user, device, details, ctx=None):
    """Send professional email alert with detailed logging information and ZTNA logo"""
    smtp_host = os.environ.get('ZTNA_SMTP_HOST')
    smtp_port = int(os.environ.get('ZTNA_SMTP_PORT', '587'))
    smtp_user = os.environ.get('ZTNA_SMTP_USER')
    smtp_pass = os.environ.get('ZTNA_SMTP_PASS')
    email_from = os.environ.get('ZTNA_EMAIL_FROM', 'alerts@ztna.local')
    recipients_str = os.environ.get('ZTNA_ALERT_EMAILS', '')
    
    if not recipients_str:
        logger.debug("No alert email recipients configured")
        return False
    
    recipients = [email.strip() for email in recipients_str.split(',') if email.strip()]
    
    if not all([smtp_host, smtp_user, smtp_pass]):
        logger.warning(f"SMTP not configured. Would send alert to: {recipients}")
        # In demo mode, print to console
        if DEMO:
            print(f"\n{'='*70}")
            print(f"🚨 SECURITY ALERT - EMAIL NOTIFICATION")
            print(f"{'='*70}")
            print(f"To: {', '.join(recipients)}")
            print(f"Severity: {severity}")
            print(f"Type: {kind}")
            print(f"User: {user or 'N/A'}")
            print(f"Device: {device or 'N/A'}")
            print(f"Details: {details}")
            print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"{'='*70}\n")
        return True
    
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        from email.mime.image import MIMEImage
        from datetime import datetime
        from html import escape as _esc  # usernames and details can come from untrusted input
        
        # Device, IP, location and sign-in status come from the context captured when the alert fired (see _alert_snapshot)
        fields = _alert_fields(kind, user, device, details, ctx)
        username_attempted = fields["username"]
        user_role = fields["role"]
        device_text = fields["device"]
        ip_address = fields["ip"]
        location = fields["location"]
        auth_attempts = fields["attempts"]
        password_attempted = fields["password"]
        session_info = fields["session"]
        
        # Determine severity styling
        emoji_map = {"LOW": "ℹ️", "MEDIUM": "⚠️", "HIGH": "🔴", "CRITICAL": "🚨"}
        color_map = {"LOW": "#2ecc71", "MEDIUM": "#f39c12", "HIGH": "#e74c3c", "CRITICAL": "#8e44ad"}
        emoji = emoji_map.get(severity, "⚠️")
        color = color_map.get(severity, "#f39c12")
        
        # Enhanced subject line
        subject = f"[{severity}] ZTNA Security Alert #{time.time():.0f} - {_kind_label(kind)}"
        
        # Get additional context if available
        timestamp = datetime.now().strftime('%A, %B %d, %Y at %I:%M:%S %p')
        event_id = f"ZTNA-{int(time.time())}"
        
        # Plain text version with detailed report
        text = f"""
╔════════════════════════════════════════════════════════════════════════════╗
║                     ZTNA SECURITY ALERT REPORT                             ║
║                        Zero Trust Network Access                            ║
╚════════════════════════════════════════════════════════════════════════════╝

EVENT IDENTIFICATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Event ID:         {event_id}
Alert Type:       {_kind_label(kind)}
Severity Level:   {severity}
Timestamp:        {timestamp}

USER INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Username:         {username_attempted}
Role:             {user_role}
Device ID:        {device_text}
IP Address:       {ip_address}
Location:         {location}{session_info}

AUTHENTICATION DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Auth Attempts:    {auth_attempts}
Password Status:  {password_attempted}

INCIDENT DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{details}

RECOMMENDED ACTIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Review this alert in the ZTNA Manager Console immediately
2. Verify user identity and assess potential security breach
3. Check for additional suspicious activity from this user/device
4. Take appropriate action based on your security policy

CONTACT INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Security Operations Center
Report generated by ZTNA Automated Alert System

╚════════════════════════════════════════════════════════════════════════════╝

CONFIDENTIAL: This message contains security-sensitive information.
Unauthorized access, use, or distribution is prohibited.
"""
        
        # Professional HTML version with embedded logo
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ZTNA Security Alert</title>
</head>
<body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f4f4;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f4f4f4; padding: 20px 0;">
        <tr>
            <td align="center">
                <table width="650" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    
                    <!-- Header with Logo -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 40px 30px; text-align: center;">
                            <div style="background-color: white; display: inline-block; padding: 15px 25px; border-radius: 10px; margin-bottom: 20px;">
                                <span style="font-size: 32px; font-weight: bold; color: #667eea;">ZTNA</span>
                            </div>
                            <h1 style="color: white; margin: 15px 0 5px 0; font-size: 28px; font-weight: 600;">Security Alert Report</h1>
                            <p style="color: rgba(255,255,255,0.9); margin: 0; font-size: 14px; letter-spacing: 1px;">ZERO TRUST NETWORK ACCESS</p>
                        </td>
                    </tr>
                    
                    <!-- Alert Badge -->
                    <tr>
                        <td style="padding: 25px 30px 15px 30px; text-align: center;">
                            <div style="display: inline-block; background-color: {color}; color: white; padding: 10px 25px; border-radius: 25px; font-weight: bold; font-size: 14px;">
                                {emoji} {severity} PRIORITY
                            </div>
                        </td>
                    </tr>
                    
                    <!-- Event Identification -->
                    <tr>
                        <td style="padding: 20px 30px;">
                            <table width="100%" style="background-color: #f8f9fa; border-left: 4px solid {color}; border-radius: 4px;">
                                <tr>
                                    <td style="padding: 20px;">
                                        <h2 style="margin: 0 0 15px 0; color: #2c3e50; font-size: 18px; font-weight: 600;">
                                            📋 EVENT IDENTIFICATION
                                        </h2>
                                        <table width="100%" cellpadding="8" cellspacing="0">
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; width: 150px; vertical-align: top;"><strong>Event ID:</strong></td>
                                                <td style="color: #2c3e50; font-size: 14px; font-family: 'Courier New', monospace;">{event_id}</td>
                                            </tr>
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; vertical-align: top;"><strong>Alert Type:</strong></td>
                                                <td style="color: #2c3e50; font-size: 14px;">{_kind_label(kind)}</td>
                                            </tr>
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; vertical-align: top;"><strong>Severity Level:</strong></td>
                                                <td><span style="background-color: {color}; color: white; padding: 3px 10px; border-radius: 3px; font-size: 12px; font-weight: bold;">{severity}</span></td>
                                            </tr>
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; vertical-align: top;"><strong>Timestamp:</strong></td>
                                                <td style="color: #2c3e50; font-size: 14px;">{timestamp}</td>
                                            </tr>
                                        </table>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- User Information -->
                    <tr>
                        <td style="padding: 10px 30px 20px 30px;">
                            <table width="100%" style="background-color: #fff; border: 1px solid #e1e8ed; border-radius: 4px;">
                                <tr>
                                    <td style="padding: 20px;">
                                        <h2 style="margin: 0 0 15px 0; color: #2c3e50; font-size: 18px; font-weight: 600;">
                                            👤 USER INFORMATION
                                        </h2>
                                        <table width="100%" cellpadding="8" cellspacing="0">
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; width: 150px; vertical-align: top;"><strong>Username:</strong></td>
                                                <td style="color: #2c3e50; font-size: 14px; font-weight: 600;">{_esc(username_attempted)}</td>
                                            </tr>
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; vertical-align: top;"><strong>Role:</strong></td>
                                                <td style="color: #2c3e50; font-size: 14px;">{_esc(user_role)}</td>
                                            </tr>
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; vertical-align: top;"><strong>Device ID:</strong></td>
                                                <td style="color: #2c3e50; font-size: 14px; font-family: 'Courier New', monospace;">{_esc(device_text)}</td>
                                            </tr>
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; vertical-align: top;"><strong>IP Address:</strong></td>
                                                <td style="color: #2c3e50; font-size: 14px; font-family: 'Courier New', monospace;">{_esc(ip_address)}</td>
                                            </tr>
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; vertical-align: top;"><strong>Location:</strong></td>
                                                <td style="color: #2c3e50; font-size: 14px;">{_esc(location)}</td>
                                            </tr>
                                        </table>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Authentication Details -->
                    <tr>
                        <td style="padding: 10px 30px 20px 30px;">
                            <table width="100%" style="background-color: #fff; border: 1px solid #e1e8ed; border-radius: 4px;">
                                <tr>
                                    <td style="padding: 20px;">
                                        <h2 style="margin: 0 0 15px 0; color: #2c3e50; font-size: 18px; font-weight: 600;">
                                            🔐 AUTHENTICATION DETAILS
                                        </h2>
                                        <table width="100%" cellpadding="8" cellspacing="0">
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; width: 150px; vertical-align: top;"><strong>Auth Attempts:</strong></td>
                                                <td style="color: #2c3e50; font-size: 14px;">{_esc(auth_attempts)}</td>
                                            </tr>
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; vertical-align: top;"><strong>Password Status:</strong></td>
                                                <td style="color: {'#e74c3c' if password_attempted.startswith('Failed') else '#2c3e50'}; font-size: 14px; font-weight: 600;">{_esc(password_attempted)}</td>
                                            </tr>
                                        </table>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Incident Details -->
                    <tr>
                        <td style="padding: 10px 30px 20px 30px;">
                            <table width="100%" style="background-color: #fffbf0; border: 1px solid #ffd966; border-radius: 4px;">
                                <tr>
                                    <td style="padding: 20px;">
                                        <h2 style="margin: 0 0 15px 0; color: #2c3e50; font-size: 18px; font-weight: 600;">
                                            📄 INCIDENT DETAILS
                                        </h2>
                                        <p style="color: #34495e; font-size: 14px; line-height: 1.6; margin: 0; white-space: pre-wrap;">{_esc(str(details))}</p>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Recommended Actions -->
                    <tr>
                        <td style="padding: 10px 30px 30px 30px;">
                            <table width="100%" style="background-color: #e8f4f8; border: 1px solid #3498db; border-radius: 4px;">
                                <tr>
                                    <td style="padding: 20px;">
                                        <h2 style="margin: 0 0 15px 0; color: #2c3e50; font-size: 18px; font-weight: 600;">
                                            ⚡ RECOMMENDED ACTIONS
                                        </h2>
                                        <ol style="color: #34495e; font-size: 14px; line-height: 1.8; margin: 0; padding-left: 20px;">
                                            <li>Review this alert in the <strong>ZTNA Manager Console</strong> immediately</li>
                                            <li>Verify user identity and assess potential security breach</li>
                                            <li>Check for additional suspicious activity from this user/device</li>
                                            <li>Take appropriate action based on your security policy</li>
                                        </ol>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    
                    <!-- Action Button -->
                    <tr>
                        <td style="padding: 10px 30px 30px 30px; text-align: center;">
                            <a href="#" style="display: inline-block; background-color: {color}; color: white; padding: 14px 35px; text-decoration: none; border-radius: 5px; font-weight: 600; font-size: 15px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                                Open Manager Console
                            </a>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #2c3e50; padding: 25px 30px; text-align: center;">
                            <p style="color: #95a5a6; font-size: 12px; margin: 0 0 10px 0;">
                                <strong>Security Operations Center</strong><br>
                                Report generated by ZTNA Automated Alert System
                            </p>
                            <p style="color: #7f8c8d; font-size: 11px; margin: 10px 0 0 0;">
                                CONFIDENTIAL: This message contains security-sensitive information.<br>
                                Unauthorized access, use, or distribution is prohibited.
                            </p>
                            <div style="margin-top: 15px; padding-top: 15px; border-top: 1px solid #34495e;">
                                <span style="color: #667eea; font-weight: bold; font-size: 16px;">ZTNA</span>
                                <span style="color: #95a5a6; font-size: 12px;"> | Zero Trust Network Access</span>
                            </div>
                        </td>
                    </tr>
                    
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""
        
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = email_from
        msg['To'] = ', '.join(recipients)
        
        msg.attach(MIMEText(text, 'plain'))
        msg.attach(MIMEText(html, 'html'))
        
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        
        logger.info(f"Professional alert email sent: {kind} - {severity}")
        ALERT_STATS["sent"] += 1
        return True
        
    except Exception as e:
        logger.error(f"Failed to send alert email: {e}")
        ALERT_STATS["failed"] += 1
        ALERT_STATS["last_error"] = str(e)
        return False

def send_alert_sms(severity, kind, user, device, details, ctx=None):
    """Send SMS alert via Twilio"""
    to_numbers_str = os.environ.get('ZTNA_ALERT_PHONES', '')
    
    if not to_numbers_str:
        logger.debug("No alert phone numbers configured")
        return False
    
    to_numbers = [_e164_phone(num) for num in to_numbers_str.split(',') if num.strip()]
    
    if not twilio_accounts():
        logger.warning(f"Twilio not configured. Would send SMS to: {to_numbers}")
        # In demo mode, print to console
        if DEMO:
            print(f"\n{'='*70}")
            print(f"[WARNING] SECURITY ALERT - SMS NOTIFICATION (SIMULATED)")
            print(f"{'='*70}")
            print(f"To: {', '.join(to_numbers)}")
            print(f"Message: ZTNA {severity} Alert: {kind.replace('_', ' ')} - User: {user or 'N/A'}, Device: {device or 'N/A'}")
            print(f"{'='*70}\n")
        return True
    
    try:
        from twilio.rest import Client  # noqa: F401  (raises ImportError early if the library is missing)
        
        # One 160-character SMS: severity, alert type and user always; device, IP and place only when they fit
        message_body = _alert_sms_text(severity, kind, user, _alert_fields(kind, user, device, details, ctx))
        
        success_count = 0
        error_msg = None
        for to_number in to_numbers:
            try:
                message_sid = twilio_send(to_number, message_body)
                logger.info(f"Alert SMS sent to {to_number}: {message_sid}")
                success_count += 1
            except Exception as e:
                error_str = str(e)
                error_msg = error_str
                # Check for Twilio trial account template error (572006)
                if "572006" in error_str or "pre-approved" in error_str.lower():
                    logger.warning(f"[TWILIO TRIAL LIMITATION] SMS blocked to {to_number}")
                    logger.warning(f"  Error 572006: Trial accounts require pre-approved message templates")
                    logger.warning(f"  To enable SMS alerts:")
                    logger.warning(f"    1. Upgrade to Twilio paid account ($20+ minimum)")
                    logger.warning(f"    2. OR create pre-approved template at: https://console.twilio.com/us1/develop/sms/templates")
                    logger.warning(f"    3. OR disable SMS alerts: ZTNA_ALERT_SMS_ENABLED=0 in .env.production")
                    print(f"\n{'='*70}")
                    print(f"[WARNING] SMS ALERT BLOCKED - TWILIO TRIAL ACCOUNT LIMITATION")
                    print(f"{'='*70}")
                    print(f"To: {to_number}")
                    print(f"Message: {message_body}")
                    print(f"\nTwilio trial accounts require pre-approved message templates.")
                    print(f"To fix this:")
                    print(f"  1. Upgrade to paid account: https://www.twilio.com/console/billing")
                    print(f"  2. Create template: https://console.twilio.com/us1/develop/sms/templates")
                    print(f"  3. Disable SMS: Set ZTNA_ALERT_SMS_ENABLED=0 in .env.production")
                    print(f"{'='*70}\n")
                else:
                    logger.error(f"Failed to send SMS to {to_number}: {e}")
        
        if success_count > 0:
            ALERT_STATS["sent"] += success_count
            return True
        else:
            ALERT_STATS["failed"] += 1
            # Store more informative error message
            if error_msg and "572006" in str(error_msg):
                ALERT_STATS["last_error"] = "Twilio trial account - requires pre-approved message templates (Error 572006)"
            return False
            
    except ImportError:
        logger.error("Twilio library not installed. Run: pip install twilio")
        ALERT_STATS["last_error"] = "Twilio library not installed"
        return False
    except Exception as e:
        logger.error(f"Failed to send alert SMS: {e}")
        ALERT_STATS["failed"] += 1
        ALERT_STATS["last_error"] = str(e)
        return False

def send_alert_webhook(severity, kind, user, device, details):
    """Send alert to webhook (Slack, Teams, Discord, etc.)"""
    webhook_url = os.environ.get('ZTNA_ALERT_WEBHOOK')
    
    if not webhook_url:
        return False
    
    try:
        import urllib.request
        import json
        
        # Build payload
        payload = {
            "severity": severity,
            "kind": kind,
            "user": user,
            "device": device,
            "details": details,
            "timestamp": time.time(),
            "time_formatted": time.strftime('%Y-%m-%d %H:%M:%S'),
            "text": f"🚨 ZTNA {severity} Alert: {kind.replace('_', ' ')} - User: {user or 'N/A'}",
            
            # Slack-specific formatting
            "attachments": [{
                "color": {"LOW": "#3498db", "MEDIUM": "#f39c12", "HIGH": "#e74c3c", "CRITICAL": "#c0392b"}.get(severity, "#f39c12"),
                "title": f"ZTNA {severity} Alert",
                "fields": [
                    {"title": "Type", "value": _kind_label(kind), "short": True},
                    {"title": "Severity", "value": severity, "short": True},
                    {"title": "User", "value": user or "N/A", "short": True},
                    {"title": "Device", "value": device or "N/A", "short": True},
                    {"title": "Details", "value": details, "short": False}
                ],
                "footer": "ZTNA Security System",
                "ts": int(time.time())
            }]
        }
        
        req = urllib.request.Request(
            webhook_url,
            data=json.dumps(payload).encode(),
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                logger.info(f"Alert webhook sent: {kind} - {severity}")
                return True
            else:
                logger.warning(f"Webhook returned status {response.status}")
                return False
                
    except Exception as e:
        logger.error(f"Failed to send webhook alert: {e}")
        ALERT_STATS["last_error"] = str(e)
        return False

def alert_manager_immediately(severity, kind, user=None, device=None, details="", ref=None):
    """
    Enhanced alert function that:
    1. Stores in database
    2. Publishes to GUI event bus
    3. Sends email notification
    4. Sends SMS notification  
    5. Sends webhook notification
    """
    logger.info(f"alert_manager_immediately called: severity={severity}, kind={kind}, user={user}")
    
    # 1. Store in database
    alert_id = db_alert(severity, kind, user, device, details, ref)
    
    if alert_id is None:
        logger.error(f"Failed to store alert: {kind}")
        return None
    
    logger.info(f"Alert stored in DB with ID: {alert_id}")
    
    # Do not flood email/SMS: the same alert (kind, user, severity) is sent at most once per ALERT_NOTIFY_DEDUPE_SECONDS.
    # Repeats are still stored and shown in the manager console; an escalation (a new severity) is always sent.
    now = time.time()
    with _ALERT_NOTIFY_LOCK:
        if now - _ALERT_NOTIFY_LAST.get((kind, user, severity), 0.0) < ALERT_NOTIFY_DEDUPE_SECONDS:
            logger.info(f"Alert {kind} for {user} was already sent in the last {ALERT_NOTIFY_DEDUPE_SECONDS} s; stored in the console only")
            return alert_id
        _ALERT_NOTIFY_LAST[(kind, user, severity)] = now
    
    # 2. GUI event (already done in db_alert via publish_gui_event)
    
    # Capture device, IP, zone and sign-in state now: by the time the worker sends, the session may have changed
    try:
        ctx = _alert_snapshot(kind, user, device, details)
    except Exception as e:
        logger.warning(f"Could not capture alert context for {kind}: {e}")
        ctx = None
    
    # 3. Email notification (async to avoid blocking)
    email_enabled = os.environ.get('ZTNA_ALERT_EMAIL_ENABLED')
    logger.info(f"Email alerts: ZTNA_ALERT_EMAIL_ENABLED={email_enabled}")
    
    if email_enabled == '1':
        try:
            ALERT_NOTIFICATION_QUEUE.put_nowait(('email', severity, kind, user, device, details, ctx))
            logger.info(f"Email notification queued for {kind}")
        except queue.Full:
            logger.warning("Alert notification queue is full")
    else:
        logger.warning(f"Email alerts disabled: ZTNA_ALERT_EMAIL_ENABLED={email_enabled}")
    
    # 4. SMS notification (async)
    sms_enabled = os.environ.get('ZTNA_ALERT_SMS_ENABLED')
    logger.info(f"SMS alerts: ZTNA_ALERT_SMS_ENABLED={sms_enabled}")
    
    if sms_enabled == '1':
        try:
            ALERT_NOTIFICATION_QUEUE.put_nowait(('sms', severity, kind, user, device, details, ctx))
            logger.info(f"SMS notification queued for {kind}")
        except queue.Full:
            logger.warning("Alert notification queue is full")
    else:
        logger.warning(f"SMS alerts disabled: ZTNA_ALERT_SMS_ENABLED={sms_enabled}")
    
    # 5. Webhook notification (async)
    if os.environ.get('ZTNA_ALERT_WEBHOOK'):
        try:
            ALERT_NOTIFICATION_QUEUE.put_nowait(('webhook', severity, kind, user, device, details))
            logger.info(f"Webhook notification queued for {kind}")
        except queue.Full:
            logger.warning("Alert notification queue is full")
    
    logger.info(f"alert_manager_immediately completed for {kind}")
    return alert_id

def alert_notification_worker():
    """Background worker that sends alert notifications"""
    logger.info("Alert notification worker started")
    
    while True:
        try:
            notification = ALERT_NOTIFICATION_QUEUE.get(timeout=1.0)
            
            if notification is None:  # Shutdown signal
                break
            
            notif_type, severity, kind, user, device, details, *extra = notification
            ctx = extra[0] if extra else None
            logger.info(f"Worker processing: {notif_type} for {kind}")
            
            try:
                if notif_type == 'email':
                    logger.info(f"Sending email alert for {kind}")
                    ok = send_alert_email(severity, kind, user, device, details, ctx)
                    (logger.info if ok else logger.error)(f"Email alert {'sent' if ok else 'NOT sent'} for {kind}")
                elif notif_type == 'sms':
                    logger.info(f"Sending SMS alert for {kind}")
                    ok = send_alert_sms(severity, kind, user, device, details, ctx)
                    (logger.info if ok else logger.error)(f"SMS alert {'sent' if ok else 'NOT sent'} for {kind}")
                elif notif_type == 'webhook':
                    logger.info(f"Sending webhook alert for {kind}")
                    ok = send_alert_webhook(severity, kind, user, device, details)
                    (logger.info if ok else logger.error)(f"Webhook alert {'sent' if ok else 'NOT sent'} for {kind}")
            except Exception as e:
                logger.error(f"Error sending {notif_type} notification: {e}")
                import traceback
                logger.error(traceback.format_exc())
            
            ALERT_NOTIFICATION_QUEUE.task_done()
            
        except queue.Empty:
            continue
        except Exception as e:
            logger.error(f"Alert notification worker error: {e}")
            time.sleep(1)
    
    logger.info("Alert notification worker stopped")

def start_alert_notification_worker():
    """Start the background alert notification worker"""
    global _alert_worker_thread
    
    if _alert_worker_thread is not None and _alert_worker_thread.is_alive():
        logger.info("Alert notification worker already running")
        return
    
    # Verify configuration before starting
    email_enabled = os.environ.get('ZTNA_ALERT_EMAIL_ENABLED')
    smtp_host = os.environ.get('ZTNA_SMTP_HOST')
    sms_enabled = os.environ.get('ZTNA_ALERT_SMS_ENABLED')
    
    logger.info("="*70)
    logger.info("ALERT NOTIFICATION SYSTEM - CONFIGURATION CHECK")
    logger.info("="*70)
    logger.info(f"  Email Alerts Enabled: {email_enabled}")
    
    print("\n" + "="*70)
    print("ALERT NOTIFICATION SYSTEM - CONFIGURATION CHECK")
    print("="*70)
    print(f"  Email Alerts Enabled: {email_enabled}")
    
    if email_enabled == '1':
        logger.info(f"  SMTP Host: {smtp_host or 'NOT SET'}")
        logger.info(f"  SMTP Port: {os.environ.get('ZTNA_SMTP_PORT', 'NOT SET')}")
        logger.info(f"  SMTP User: {os.environ.get('ZTNA_SMTP_USER', 'NOT SET')}")
        logger.info(f"  Email From: {os.environ.get('ZTNA_EMAIL_FROM', 'NOT SET')}")
        logger.info(f"  Alert Emails: {os.environ.get('ZTNA_ALERT_EMAILS', 'NOT SET')}")
        
        print(f"  SMTP Host: {smtp_host or 'NOT SET'}")
        print(f"  SMTP Port: {os.environ.get('ZTNA_SMTP_PORT', 'NOT SET')}")
        print(f"  SMTP User: {os.environ.get('ZTNA_SMTP_USER', 'NOT SET')}")
        print(f"  Email From: {os.environ.get('ZTNA_EMAIL_FROM', 'NOT SET')}")
        print(f"  Alert Emails: {os.environ.get('ZTNA_ALERT_EMAILS', 'NOT SET')}")
        
        if not smtp_host:
            logger.error("  [ERROR] SMTP_HOST not configured - emails will fail!")
            print("  [ERROR] SMTP_HOST not configured - emails will fail!")
    else:
        logger.warning("  [WARNING] Email alerts are DISABLED")
        print("  [WARNING] Email alerts are DISABLED")
    
    logger.info(f"  SMS Alerts Enabled: {sms_enabled}")
    print(f"  SMS Alerts Enabled: {sms_enabled}")
    
    if sms_enabled == '1':
        logger.info(f"  Twilio SID: {os.environ.get('TWILIO_ACCOUNT_SID', 'NOT SET')[:10]}..." if os.environ.get('TWILIO_ACCOUNT_SID') else "  Twilio SID: NOT SET")
        logger.info(f"  Twilio From: {os.environ.get('TWILIO_FROM_NUMBER', 'NOT SET')}")
    logger.info("="*70)
    print("="*70 + "\n")
    
    _alert_worker_thread = threading.Thread(
        target=alert_notification_worker,
        name="AlertNotificationWorker",
        daemon=True
    )
    _alert_worker_thread.start()
    logger.info("[OK] Alert notification worker thread started")

def stop_alert_notification_worker():
    """Stop the background alert notification worker"""
    global _alert_worker_thread
    
    if _alert_worker_thread is not None and _alert_worker_thread.is_alive():
        try:
            ALERT_NOTIFICATION_QUEUE.put(None, timeout=1)  # Shutdown signal
            _alert_worker_thread.join(timeout=5)
        except Exception as e:
            logger.error(f"Error stopping alert worker: {e}")

# =====================================================================================================
#  Generic Notification Wrappers
#  Provide generic send_email_notification and send_sms_notification functions
#  for use by other modules (MFA, etc.) that need to send notifications
# =====================================================================================================

def send_email_notification(recipients, subject, body):
    """
    Send a generic email notification.
    
    Args:
        recipients: Single email string or list of email addresses
        subject: Email subject line
        body: Email body text
    
    Returns:
        bool: True if email was queued successfully, False otherwise
    """
    if isinstance(recipients, str):
        recipients = [recipients]
    
    if not recipients:
        logger.warning("No recipients provided for email notification")
        return False
    
    smtp_host = os.environ.get('ZTNA_SMTP_HOST')
    smtp_port = int(os.environ.get('ZTNA_SMTP_PORT', '587'))
    smtp_user = os.environ.get('ZTNA_SMTP_USER')
    smtp_pass = os.environ.get('ZTNA_SMTP_PASS')
    email_from = os.environ.get('ZTNA_EMAIL_FROM', 'noreply@ztna.local')
    
    if not all([smtp_host, smtp_user, smtp_pass]):
        logger.warning("SMTP not configured for email notification")
        return False
    
    try:
        import smtplib
        from email.mime.text import MIMEText
        
        for recipient in recipients:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = email_from
            msg['To'] = recipient
            
            with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:  # never hang the GUI on a dead mail server
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            
            logger.info(f"Email notification sent to {recipient}")
        
        return True
    except Exception as e:
        logger.error(f"Failed to send email notification: {e}")
        return False


def send_sms_notification(recipients, message, priority="normal"):
    """
    Send a generic SMS notification via Twilio.
    
    Args:
        recipients: Single phone number string or list of phone numbers
        message: SMS message body
        priority: "normal" or "high" (for future use)
    
    Returns:
        bool: True if SMS was sent/queued successfully, False otherwise
    """
    if isinstance(recipients, str):
        recipients = [recipients]
    
    if not recipients:
        logger.warning("No recipients provided for SMS notification")
        return False
    
    if not twilio_accounts():
        logger.warning("Twilio not configured for SMS notification")
        return False
    
    try:
        for recipient in recipients:
            # Ensure phone number is in E.164 format
            phone = recipient.strip()
            phone = _e164_phone(phone)  # remove separators: "+91 63..." -> "+9163..."
            if not phone.startswith('+'):
                # Try to guess country code (default to +1 for US)
                if len(phone) == 10:
                    phone = f"+1{phone}"
                elif len(phone) == 11 and phone.startswith('1'):
                    phone = f"+{phone}"
                elif not phone.startswith('+'):
                    phone = f"+{phone}"
            
            message_sid = twilio_send(phone, message)
            
            logger.info(f"SMS notification sent to {phone} (SID: {message_sid})")
        
        return True
    except Exception as e:
        logger.error(f"Failed to send SMS notification: {e}")
        return False
