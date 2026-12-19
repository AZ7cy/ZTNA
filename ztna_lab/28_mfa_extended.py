import os
# Part 28 of ztna.py - Extended MFA: Email verification and biometric authentication.
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

# =====================================================================================================
#  Extended Multi-Factor Authentication
#  Adds email verification and biometric authentication on top of TOTP
# =====================================================================================================

EMAIL_CODES = {}  # (user, email) -> {"code": str, "expiry": float, "attempts": int}
BIOMETRIC_REGISTERED = {}  # (user, device) -> {"enabled": bool, "last_used": float}

# Email verification settings
EMAIL_CODE_LENGTH = 6
EMAIL_CODE_EXPIRY = 600  # 10 minutes
EMAIL_CODE_MAX_ATTEMPTS = 3

def generate_email_code(user, email):
    """Generate a 6-digit verification code valid for 10 minutes"""
    code = secrets.randbelow(1000000)
    code_str = f"{code:06d}"
    expiry = time.time() + EMAIL_CODE_EXPIRY
    
    EMAIL_CODES[(user, email)] = {
        "code": code_str,
        "expiry": expiry,
        "attempts": 0,
        "sent_at": time.time()
    }
    
    logger.info(f"Email code generated for user {user}")
    return code_str

def send_email_code(user, email, code):
    """Send verification code via email using SMTP"""
    smtp_host = os.environ.get('ZTNA_SMTP_HOST')
    smtp_port = int(os.environ.get('ZTNA_SMTP_PORT', '587'))
    smtp_user = os.environ.get('ZTNA_SMTP_USER')
    smtp_pass = os.environ.get('ZTNA_SMTP_PASS')
    email_from = os.environ.get('ZTNA_EMAIL_FROM', 'noreply@ztna.local')
    
    # If SMTP not configured, log the code (demo mode)
    if not all([smtp_host, smtp_user, smtp_pass]):
        logger.warning(f"SMTP not configured. Email code for {user}: {code}")
        print(f"\n{'='*60}")
        print(f"📧 EMAIL VERIFICATION CODE (SMTP not configured)")
        print(f"{'='*60}")
        print(f"User: {user}")
        print(f"Email: {email}")
        print(f"Code: {code}")
        print(f"Valid for: {EMAIL_CODE_EXPIRY // 60} minutes")
        print(f"{'='*60}\n")
        return True
    
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        msg = MIMEMultipart('alternative')
        msg['Subject'] = 'ZTNA Login Verification Code'
        msg['From'] = email_from
        msg['To'] = email
        
        # Plain text version
        text = f"""
ZTNA Login Verification
=======================

Your verification code is: {code}

This code is valid for {EMAIL_CODE_EXPIRY // 60} minutes.

If you did not request this code, please ignore this email.

Do not share this code with anyone.
"""
        
        # HTML version
        html = f"""
<html>
<body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
        <h1 style="color: white; margin: 0;">ZTNA Login Verification</h1>
    </div>
    <div style="background: #f5f5f5; padding: 30px; border-radius: 0 0 10px 10px;">
        <p style="font-size: 16px; color: #333;">Your verification code is:</p>
        <div style="background: white; padding: 20px; text-align: center; border-radius: 8px; margin: 20px 0;">
            <span style="font-size: 32px; font-weight: bold; color: #667eea; letter-spacing: 5px;">{code}</span>
        </div>
        <p style="font-size: 14px; color: #666;">This code is valid for {EMAIL_CODE_EXPIRY // 60} minutes.</p>
        <p style="font-size: 14px; color: #666;">If you did not request this code, please ignore this email.</p>
        <p style="font-size: 12px; color: #999; margin-top: 30px;">⚠️ Do not share this code with anyone.</p>
    </div>
</body>
</html>
"""
        
        msg.attach(MIMEText(text, 'plain'))
        msg.attach(MIMEText(html, 'html'))
        
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        
        logger.info(f"Email code sent to {email} for user {user}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email code: {e}")
        # Fallback: print to console in demo mode
        if DEMO:
            print(f"\n⚠️ Email failed to send. Code for {user}: {code}\n")
        return False

def verify_email_code(user, email, code):
    """Verify the email code entered by user"""
    record = EMAIL_CODES.get((user, email))
    
    if not record:
        return False, "No verification code found. Please request a new code."
    
    # Check expiry
    if time.time() > record['expiry']:
        EMAIL_CODES.pop((user, email), None)
        return False, "Verification code has expired. Please request a new code."
    
    # Check attempts
    record['attempts'] += 1
    if record['attempts'] > EMAIL_CODE_MAX_ATTEMPTS:
        EMAIL_CODES.pop((user, email), None)
        logger.warning(f"Max attempts exceeded for email verification: {user}")
        return False, "Too many failed attempts. Please request a new code."
    
    # Verify code
    if record['code'] == code.strip():
        EMAIL_CODES.pop((user, email), None)
        logger.info(f"Email code verified for user {user}")
        return True, "Verification successful"
    
    remaining = EMAIL_CODE_MAX_ATTEMPTS - record['attempts']
    return False, f"Invalid code. {remaining} attempt(s) remaining."

def cleanup_expired_email_codes():
    """Remove expired email codes from memory"""
    now = time.time()
    expired = [(user, email) for (user, email), record in EMAIL_CODES.items() 
               if record['expiry'] < now]
    for key in expired:
        EMAIL_CODES.pop(key, None)

# Biometric authentication
def is_biometric_available():
    """Check if biometric authentication is available on this platform"""
    if sys.platform == 'win32':
        # Windows Hello check
        try:
            # Try to import Windows Hello module if available
            # For now, we'll check if the system supports it
            import subprocess
            result = subprocess.run(
                ['powershell', '-Command', 'Get-WindowsCapability -Online | Where-Object {$_.Name -like "*Hello*"}'],
                capture_output=True,
                text=True,
                timeout=5
            )
            return 'Hello' in result.stdout
        except Exception:
            return False
    elif sys.platform == 'darwin':
        # macOS Touch ID check
        try:
            import subprocess
            result = subprocess.run(
                ['bioutil', '-r'],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False
    
    # Linux or other platforms - no native biometric support in demo
    return False

def verify_biometric(user, prompt="ZTNA Login Verification"):
    """
    Trigger biometric authentication (fingerprint/face recognition)
    Returns (success, message)
    """
    if not is_biometric_available():
        return False, "Biometric authentication not available on this system"
    
    try:
        if sys.platform == 'win32':
            # Windows Hello authentication
            import subprocess
            
            # PowerShell script to trigger Windows Hello
            ps_script = f'''
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | ? {{ $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' }})[0]
Function Await($WinRtTask, $ResultType) {{
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}}

[Windows.Security.Credentials.UI.UserConsentVerifier,Windows.Security.Credentials.UI,ContentType=WindowsRuntime] | Out-Null
$Result = Await ([Windows.Security.Credentials.UI.UserConsentVerifier]::RequestVerificationAsync("{prompt}")) ([Windows.Security.Credentials.UI.UserConsentVerificationResult])

if($Result -eq [Windows.Security.Credentials.UI.UserConsentVerificationResult]::Verified) {{
    Write-Output "VERIFIED"
}} else {{
    Write-Output "FAILED"
}}
'''
            
            result = subprocess.run(
                ['powershell', '-NoProfile', '-Command', ps_script],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if 'VERIFIED' in result.stdout:
                logger.info(f"Biometric verification successful for {user}")
                return True, "Biometric verification successful"
            else:
                logger.warning(f"Biometric verification failed for {user}")
                return False, "Biometric verification failed"
                
        elif sys.platform == 'darwin':
            # macOS Touch ID
            import subprocess
            
            # Use bioutil for Touch ID
            result = subprocess.run(
                ['bioutil', '-r', '-s', prompt],
                capture_output=True,
                timeout=30
            )
            
            if result.returncode == 0:
                logger.info(f"Touch ID verification successful for {user}")
                return True, "Touch ID verification successful"
            else:
                logger.warning(f"Touch ID verification failed for {user}")
                return False, "Touch ID verification failed"
        
        return False, "Biometric authentication not implemented for this platform"
        
    except subprocess.TimeoutExpired:
        return False, "Biometric verification timed out"
    except Exception as e:
        logger.error(f"Biometric verification error: {e}")
        return False, f"Biometric verification error: {str(e)}"

def enable_biometric_for_user(user, device):
    """Enable biometric authentication for a user/device pair"""
    if not is_biometric_available():
        return False, "Biometric authentication not available"
    
    # Test if biometric works
    success, message = verify_biometric(user, "Enroll biometric for ZTNA")
    
    if success:
        BIOMETRIC_REGISTERED[(user, device)] = {
            "enabled": True,
            "enrolled_at": time.time(),
            "last_used": None
        }
        logger.info(f"Biometric enabled for user {user} on device {device}")
        return True, "Biometric authentication enabled"
    
    return False, message

def disable_biometric_for_user(user, device):
    """Disable biometric authentication for a user/device pair"""
    if (user, device) in BIOMETRIC_REGISTERED:
        BIOMETRIC_REGISTERED.pop((user, device))
        logger.info(f"Biometric disabled for user {user} on device {device}")
        return True, "Biometric authentication disabled"
    
    return False, "Biometric was not enabled"

def is_biometric_enabled(user, device):
    """Check if biometric is enabled for user/device"""
    record = BIOMETRIC_REGISTERED.get((user, device))
    return record is not None and record.get("enabled", False)

# Periodic cleanup
def cleanup_mfa_state():
    """Clean up expired MFA state periodically"""
    cleanup_expired_email_codes()


# =====================================================================================================
#  Production OTP Delivery (via Email/SMS for TOTP codes)
# =====================================================================================================

def send_production_otp_email(username, email, code):
    """Send TOTP code via email in production mode"""
    smtp_host = os.environ.get('ZTNA_SMTP_HOST')
    smtp_port = int(os.environ.get('ZTNA_SMTP_PORT', '587'))
    smtp_user = os.environ.get('ZTNA_SMTP_USER')
    smtp_pass = os.environ.get('ZTNA_SMTP_PASS')
    email_from = os.environ.get('ZTNA_EMAIL_FROM', 'noreply@ztna.local')
    
    if not all([smtp_host, smtp_user, smtp_pass]):
        logger.warning(f"SMTP not configured for production OTP delivery")
        return False
    
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        msg = MIMEMultipart('alternative')
        msg['Subject'] = 'ZTNA Login - Verification Code'
        msg['From'] = email_from
        msg['To'] = email
        
        # Plain text version
        text = f"""
ZTNA Login Verification
=======================

Your verification code is: {code}

This code is valid for 30 seconds.

If you did not request this code, please ignore this email.

Do not share this code with anyone.
"""
        
        # HTML version
        html = f"""
<html>
<body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
        <div style="background-color: white; display: inline-block; padding: 15px 25px; border-radius: 10px; margin-bottom: 20px;">
            <span style="font-size: 32px; font-weight: bold; color: #667eea;">ZTNA</span>
        </div>
        <h1 style="color: white; margin: 0;">Login Verification</h1>
    </div>
    <div style="background: #f5f5f5; padding: 30px; border-radius: 0 0 10px 10px;">
        <p style="font-size: 16px; color: #333;">Your verification code is:</p>
        <div style="background: white; padding: 20px; text-align: center; border-radius: 8px; margin: 20px 0;">
            <span style="font-size: 32px; font-weight: bold; color: #667eea; letter-spacing: 5px;">{code}</span>
        </div>
        <p style="font-size: 14px; color: #666;">This code is valid for 30 seconds.</p>
        <p style="font-size: 14px; color: #666;">If you did not request this code, please ignore this email.</p>
        <p style="font-size: 12px; color: #999; margin-top: 30px;">⚠️ Do not share this code with anyone.</p>
    </div>
</body>
</html>
"""
        
        msg.attach(MIMEText(text, 'plain'))
        msg.attach(MIMEText(html, 'html'))
        
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        
        logger.info(f"Production OTP sent via email to {email} for user {username}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send production OTP email: {e}")
        return False


def _e164_phone(phone):
    """Number to send an SMS to: strips it and removes spaces, hyphens, dots and parentheses, keeping a leading "+".
    "+91 0000000002" becomes "+910000000002"; a number already in E.164 form is returned unchanged.
    A number typed without "+" gets ZTNA_DEFAULT_COUNTRY_CODE (e.g. +91) when that is set: "9876543210" and
    "09876543210" become "+919876543210", "919876543210" becomes "+919876543210", "0091..." becomes "+91...".
    Only the number that is sent is normalized; stored user records are never rewritten."""
    p = str(phone or "").strip().translate(str.maketrans("", "", " -.()"))
    if not p or p.startswith("+"):
        return p
    if p.startswith("00"):
        return "+" + p[2:]
    cc = os.environ.get("ZTNA_DEFAULT_COUNTRY_CODE", "").strip().lstrip("+")
    if not (cc.isdigit() and p.isdigit()):
        return p
    national = p[1:] if p.startswith("0") else p
    if len(national) == 10:
        return f"+{cc}{national}"
    if p.startswith(cc) and len(p) == len(cc) + 10:
        return "+" + p
    return p


def twilio_accounts(channel="sms"):
    """Configured Twilio accounts in the order they are tried: the secondary (upgraded) account first, then the
    original TWILIO_* account. An account is used only when its SID, token and sender for `channel` are all set
    (FROM_NUMBER for "sms", WHATSAPP_FROM for "whatsapp")."""
    sender_key = "WHATSAPP_FROM" if channel == "whatsapp" else "FROM_NUMBER"
    accounts = []
    for label, prefix in (("secondary", "TWILIO_SECONDARY_"), ("primary", "TWILIO_")):
        sid = os.environ.get(prefix + "ACCOUNT_SID", "").strip()
        token = os.environ.get(prefix + "AUTH_TOKEN", "").strip()
        sender = os.environ.get(prefix + sender_key, "").strip()
        if sid and token and sender:
            accounts.append((label, sid, token, sender))
    return accounts


def twilio_send(to, body, channel="sms", template_vars=None):
    """Send one SMS or WhatsApp message, trying each configured Twilio account in turn. Returns the message SID.
    WhatsApp uses the approved template in TWILIO_WHATSAPP_CONTENT_SID (filled with `template_vars`) when it is set,
    otherwise a free-form body, which WhatsApp only delivers inside a 24-hour session (e.g. after joining the sandbox).
    Raises RuntimeError when no account is configured, otherwise the last account's error if every account failed."""
    from twilio.rest import Client
    accounts = twilio_accounts(channel)
    if not accounts:
        raise RuntimeError(f"Twilio not configured for {channel}")
    last_error = None
    for label, sid, token, sender in accounts:
        kwargs = {"from_": sender, "to": to}
        if channel == "whatsapp":
            kwargs = {"from_": "whatsapp:" + sender.removeprefix("whatsapp:"), "to": "whatsapp:" + to.removeprefix("whatsapp:")}
            content_sid = os.environ.get("TWILIO_WHATSAPP_CONTENT_SID", "").strip()
            if content_sid:
                kwargs.update(content_sid=content_sid, content_variables=json.dumps(template_vars or {}))
            else:
                kwargs["body"] = body
        else:
            kwargs["body"] = body
        try:
            return Client(sid, token).messages.create(**kwargs).sid
        except Exception as e:
            last_error = e
            logger.warning(f"Twilio {label} account could not send {channel} message to {to}: {e}")
    raise last_error


def send_production_otp_sms(username, phone, code):
    """Send TOTP code via SMS in production mode"""
    if not twilio_accounts():
        logger.warning(f"Twilio not configured for production OTP delivery")
        return False
    
    try:
        message_body = f"ZTNA Login Code: {code}\n\nValid for 30 seconds. Do not share this code."
        
        message_sid = twilio_send(_e164_phone(phone), message_body)
        
        logger.info(f"Production OTP sent via SMS to {phone} for user {username}: {message_sid}")
        return True
        
    except ImportError:
        logger.error("Twilio library not installed. Run: pip install twilio")
        return False
    except Exception as e:
        logger.error(f"Failed to send production OTP SMS: {e}")
        return False
