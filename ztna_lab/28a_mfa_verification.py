# Part 28a of ztna.py - MFA verification code generation and validation
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

import secrets
import string

# MFA verification codes storage
# Format: {username: {"email": {"code": "123456", "expires": timestamp, "attempts": 0}, "sms": {...}}}
_MFA_CODES = {}
_MFA_CODE_LOCK = threading.Lock()

# Configuration
MFA_CODE_LENGTH = 6
MFA_CODE_EXPIRY = 300  # 5 minutes
MFA_CODE_MAX_ATTEMPTS = 3
MFA_CODE_RATE_LIMIT = 60  # Can request new code every 60 seconds

def generate_mfa_code():
    """Generate a random 6-digit verification code"""
    return ''.join(secrets.choice(string.digits) for _ in range(MFA_CODE_LENGTH))

def _send_email_mfa_code(user, email, code):
    """Send MFA code via email"""
    if not email:
        return False, "No email configured for user"
    
    subject = "ZTNA Login Verification Code"
    body = f"""
Hello,

Your ZTNA login verification code is:

{code}

This code will expire in 5 minutes.

If you did not request this code, please contact your administrator immediately.

Best regards,
ZTNA Security Team
"""
    
    try:
        success = send_email_notification(email, subject, body)
        if success:
            logger.info(f"Email MFA code sent to {email} for user {user}")
            return True, "Verification code sent to your email"
        else:
            logger.warning(f"Failed to send email MFA code to {email} for user {user}")
            return False, "Failed to send email. Please try again."
    except Exception as e:
        logger.error(f"Error sending email MFA code: {e}")
        return False, f"Email error: {str(e)}"

def _send_sms_mfa_code(user, phone, code):
    """Send MFA code via SMS using Twilio"""
    if not phone:
        return False, "No phone configured for user"
    
    message = f"Your ZTNA verification code is: {code}\n\nValid for 5 minutes."
    
    try:
        success = send_sms_notification([phone], message, priority="high")
        if success:
            logger.info(f"SMS MFA code sent to {phone} for user {user}")
            return True, "Verification code sent to your phone"
        else:
            logger.warning(f"Failed to send SMS MFA code to {phone} for user {user}")
            return False, "Failed to send SMS. Please try again."
    except Exception as e:
        logger.error(f"Error sending SMS MFA code: {e}")
        return False, f"SMS error: {str(e)}"

def _send_whatsapp_mfa_code(user, phone, code):
    """Send MFA code via WhatsApp using Twilio (the phone factor, like SMS)"""
    if not phone:
        return False, "No phone configured for user"
    message = f"Your ZTNA verification code is: {code}\n\nValid for 5 minutes. Do not share this code."
    try:
        message_sid = twilio_send(_e164_phone(phone), message, channel="whatsapp", template_vars={"1": code})
        logger.info(f"WhatsApp MFA code sent to {phone} for user {user}: {message_sid}")
        return True, "Verification code sent to your WhatsApp"
    except ImportError:
        logger.error("Twilio library not installed. Run: pip install twilio")
        return False, "WhatsApp is not available (Twilio library missing)."
    except Exception as e:
        logger.error(f"Error sending WhatsApp MFA code: {e}")
        return False, "Failed to send WhatsApp message. Please try again or choose another method."

def request_mfa_code(user, method, via=None):
    """
    Request a new MFA verification code
    
    Args:
        user: Username
        method: "email" or "sms"
        via: for "sms" only, "whatsapp" delivers the phone code over WhatsApp instead of SMS
    
    Returns:
        (success, message)
    """
    if user not in USERS:
        return False, "User not found"
    
    user_data = USERS[user]
    mfa_methods = user_data.get("mfa_methods", [])
    
    if method not in mfa_methods:
        return False, f"{method.upper()} MFA not enabled for this user"
    
    with _MFA_CODE_LOCK:
        # Check rate limiting
        if user in _MFA_CODES and method in _MFA_CODES[user]:
            last_request = _MFA_CODES[user][method].get("requested_at", 0)
            if time.time() - last_request < MFA_CODE_RATE_LIMIT:
                remaining = int(MFA_CODE_RATE_LIMIT - (time.time() - last_request))
                # Alert on rate limiting (potential attack)
                try:
                    alert_mfa_rate_limited(user, method)
                except:
                    pass
                return False, f"Please wait {remaining} seconds before requesting a new code"
        
        # Generate new code
        code = generate_mfa_code()
        expires_at = time.time() + MFA_CODE_EXPIRY
        
        # Initialize user entry if needed
        if user not in _MFA_CODES:
            _MFA_CODES[user] = {}
        
        # Store code
        _MFA_CODES[user][method] = {
            "code": code,
            "expires": expires_at,
            "attempts": 0,
            "requested_at": time.time()
        }
        
        # Send code based on method
        if method == "email":
            email = user_data.get("email")
            success, message = _send_email_mfa_code(user, email, code)
            # Alert on code sent
            if success:
                try:
                    alert_mfa_code_sent(user, method, email)
                except:
                    pass
        elif method == "sms":
            phone = user_data.get("phone")
            if via == "whatsapp":
                success, message = _send_whatsapp_mfa_code(user, phone, code)
            else:
                success, message = _send_sms_mfa_code(user, phone, code)
            # Alert on code sent
            if success:
                try:
                    alert_mfa_code_sent(user, method, phone)
                except:
                    pass
        else:
            return False, f"Unknown MFA method: {method}"
        
        if not success:
            # Remove code if sending failed
            del _MFA_CODES[user][method]
            return False, message
        
        # For demo/testing: also log the code
        if DEMO or os.environ.get("ZTNA_DEMO_OTP") == "1":
            logger.info(f"[DEMO] {method.upper()} MFA code for {user}: {code}")
        
        return True, message

def verify_mfa_code(user, method, code):
    """
    Verify an MFA code
    
    Args:
        user: Username
        method: "email" or "sms"
        code: Code to verify
    
    Returns:
        (success, message)
    """
    if not code or len(code) != MFA_CODE_LENGTH:
        # Alert on invalid format attempt
        try:
            alert_mfa_verification_failure(user, method, None, "Invalid code format")
        except:
            pass
        return False, "Invalid code format"
    
    with _MFA_CODE_LOCK:
        # Check if user has a code for this method
        if user not in _MFA_CODES or method not in _MFA_CODES[user]:
            try:
                alert_mfa_verification_failure(user, method, None, "No code requested")
            except:
                pass
            return False, "No verification code requested. Please request a code first."
        
        code_data = _MFA_CODES[user][method]
        
        # Check expiry
        if time.time() > code_data["expires"]:
            del _MFA_CODES[user][method]
            try:
                alert_mfa_verification_failure(user, method, None, "Code expired")
            except:
                pass
            return False, "Code expired. Please request a new code."
        
        # Check attempts
        if code_data["attempts"] >= MFA_CODE_MAX_ATTEMPTS:
            del _MFA_CODES[user][method]
            try:
                alert_mfa_max_attempts_exceeded(user, method)
            except:
                pass
            return False, "Too many failed attempts. Please request a new code."
        
        # Verify code
        if code.strip() == code_data["code"]:
            # Success - remove code (single use)
            del _MFA_CODES[user][method]
            logger.info(f"{method.upper()} MFA code verified for user {user}")
            
            # Alert on successful verification
            try:
                alert_mfa_verification_success(user, method)
            except:
                pass
            
            return True, "Code verified successfully"
        else:
            # Failed attempt
            code_data["attempts"] += 1
            remaining = MFA_CODE_MAX_ATTEMPTS - code_data["attempts"]
            
            # Alert on failed verification
            try:
                alert_mfa_verification_failure(user, method, None, "Invalid code", final=remaining <= 0)
            except:
                pass
            
            if remaining > 0:
                return False, f"Invalid code. {remaining} attempts remaining."
            else:
                del _MFA_CODES[user][method]
                try:
                    alert_mfa_max_attempts_exceeded(user, method)
                except:
                    pass
                return False, "Invalid code. Maximum attempts exceeded. Please request a new code."

def cleanup_expired_mfa_codes():
    """Remove expired MFA codes (called periodically)"""
    with _MFA_CODE_LOCK:
        now = time.time()
        for user in list(_MFA_CODES.keys()):
            for method in list(_MFA_CODES[user].keys()):
                if _MFA_CODES[user][method]["expires"] < now:
                    del _MFA_CODES[user][method]
            if not _MFA_CODES[user]:
                del _MFA_CODES[user]

# Periodic cleanup task
def _start_mfa_code_cleanup():
    """Start periodic cleanup of expired MFA codes"""
    def cleanup_task():
        while True:
            time.sleep(60)  # Run every minute
            try:
                cleanup_expired_mfa_codes()
            except Exception as e:
                logger.error(f"Error cleaning up MFA codes: {e}")
    
    thread = threading.Thread(target=cleanup_task, daemon=True, name="mfa-cleanup")
    thread.start()

# Start cleanup task when module loads
try:
    _start_mfa_code_cleanup()
except Exception as e:
    logger.warning(f"Failed to start MFA code cleanup task: {e}")
