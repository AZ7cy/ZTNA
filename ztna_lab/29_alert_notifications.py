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

def send_alert_email(severity, kind, user, device, details):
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
        
        # Parse details to extract structured information
        ip_address = "Unknown"
        location = "Unknown"
        auth_attempts = "N/A"
        password_attempted = "N/A"
        session_info = ""
        username_attempted = user or "N/A"
        
        # Extract IP address from details
        if details:
            import re
            # Try multiple patterns for IP address
            ip_match = re.search(r'IP Address:\s*([0-9\.]+)', details, re.IGNORECASE)
            if not ip_match:
                ip_match = re.search(r'IP:\s*([0-9\.]+)', details, re.IGNORECASE)
            if not ip_match:
                ip_match = re.search(r'from\s+([0-9\.]+)', details, re.IGNORECASE)
            
            if ip_match:
                ip_address = ip_match.group(1)
                logger.info(f"Extracted IP address from alert: {ip_address}")
                
                # Handle localhost specially
                if ip_address in ['127.0.0.1', '0.0.0.0', 'localhost', '::1']:
                    location = "Localhost / Local Machine"
                    logger.info(f"IP is localhost, skipping geolocation")
                else:
                    # Try to get geolocation for public IP
                    try:
                        import urllib.request
                        import json
                        logger.info(f"Looking up geolocation for {ip_address}...")
                        response = urllib.request.urlopen(f'https://ipapi.co/{ip_address}/json/', timeout=3)
                        geo_data = json.loads(response.read().decode())
                        
                        city = geo_data.get('city', '')
                        region = geo_data.get('region', '')
                        country = geo_data.get('country_name', '')
                        
                        if city and region and country:
                            location = f"{city}, {region}, {country}"
                        elif region and country:
                            location = f"{region}, {country}"
                        elif country:
                            location = country
                        else:
                            location = "Location unavailable"
                        
                        logger.info(f"Geolocation result: {location}")
                    except Exception as e:
                        logger.warning(f"Could not get geolocation for {ip_address}: {e}")
                        location = "Location lookup failed"
            else:
                logger.warning(f"Could not extract IP address from details: {details[:100]}")
            
            # Extract username if in details
            user_match = re.search(r'Username attempted:\s*([^\n]+)', details)
            if user_match:
                username_attempted = user_match.group(1).strip()
            
            # Check if this is a failed login
            if "FAILED" in details or "failed" in details.lower():
                # Only login alerts are about a wrong password; MFA, face and access alerts come after the password was accepted
                password_attempted = ("Failed - Incorrect credentials" if kind in ("FAILED_LOGIN", "MANAGER_LOGIN_FAILED", "MANAGER_BRUTE_FORCE")
                                      else "Not a password failure (see incident details)")
                # Try to extract failure count and its real window ("Recent failures: 3 in last 10 minutes")
                fail_match = re.search(r'Recent failures:\s*(\d+)(?:\s+(in last [^\n]+))?', details)
                if fail_match:
                    fail_count = fail_match.group(1)
                    auth_attempts = f"{fail_count} failed attempts {fail_match.group(2) or 'recently'}"
                else:
                    auth_attempts = "Multiple failed attempts"
            elif "SUCCESS" in details or "successful" in details.lower():
                password_attempted = "Successful authentication"
                auth_attempts = "1 successful attempt"
            
            # Extract session expiry if present
            if "expires" in details.lower():
                session_match = re.search(r'Session expires in:\s*([^\n]+)', details)
                if session_match:
                    session_info = f"\nSession Duration: {session_match.group(1)}"
        
        # Account role, so the manager can judge the alert by what the account can reach (e.g. hr -> HR Database)
        profile = USERS.get(username_attempted) or USERS.get(user) or {}
        if profile:
            full_name = f"{profile.get('first_name', '')} {profile.get('last_name', '')}".strip()
            user_role = str(profile.get('role', 'unknown')) + (f" ({full_name})" if full_name else "")
        elif str(kind).startswith("MANAGER_"):
            user_role = "ZTNA manager console"
        else:
            user_role = "Not a registered account"
        
        # Determine severity styling
        emoji_map = {"LOW": "ℹ️", "MEDIUM": "⚠️", "HIGH": "🔴", "CRITICAL": "🚨"}
        color_map = {"LOW": "#2ecc71", "MEDIUM": "#f39c12", "HIGH": "#e74c3c", "CRITICAL": "#8e44ad"}
        emoji = emoji_map.get(severity, "⚠️")
        color = color_map.get(severity, "#f39c12")
        
        # Enhanced subject line
        subject = f"[{severity}] ZTNA Security Alert #{time.time():.0f} - {kind.replace('_', ' ').title()}"
        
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
Alert Type:       {kind.replace('_', ' ').title()}
Severity Level:   {severity}
Timestamp:        {timestamp}

USER INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Username:         {username_attempted}
Role:             {user_role}
Device ID:        {device or 'Unknown Device'}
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
                                                <td style="color: #2c3e50; font-size: 14px;">{kind.replace('_', ' ').title()}</td>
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
                                                <td style="color: #2c3e50; font-size: 14px; font-family: 'Courier New', monospace;">{_esc(str(device or 'Unknown Device'))}</td>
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
                                                <td style="color: #2c3e50; font-size: 14px;">{auth_attempts}</td>
                                            </tr>
                                            <tr>
                                                <td style="color: #7f8c8d; font-size: 14px; vertical-align: top;"><strong>Password Status:</strong></td>
                                                <td style="color: #e74c3c; font-size: 14px; font-weight: 600;">{password_attempted}</td>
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

def send_alert_sms(severity, kind, user, device, details):
    """Send SMS alert via Twilio"""
    account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
    auth_token = os.environ.get('TWILIO_AUTH_TOKEN')
    from_number = os.environ.get('TWILIO_FROM_NUMBER')
    to_numbers_str = os.environ.get('ZTNA_ALERT_PHONES', '')
    
    if not to_numbers_str:
        logger.debug("No alert phone numbers configured")
        return False
    
    to_numbers = [num.strip() for num in to_numbers_str.split(',') if num.strip()]
    
    if not all([account_sid, auth_token, from_number]):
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
        from twilio.rest import Client
        
        client = Client(account_sid, auth_token)
        
        # Craft short SMS message (160 char limit for single SMS)
        emoji_map = {"LOW": "i", "MEDIUM": "!", "HIGH": "!!", "CRITICAL": "!!!"}
        emoji = emoji_map.get(severity, "!")
        
        # Truncate details if too long
        short_details = details[:60] + "..." if len(details) > 60 else details
        message_body = f"ZTNA {severity}{emoji}: {kind.replace('_', ' ')} | User:{user or 'N/A'} | {short_details}"
        
        success_count = 0
        error_msg = None
        for to_number in to_numbers:
            try:
                message = client.messages.create(
                    body=message_body,
                    from_=from_number,
                    to=to_number
                )
                logger.info(f"Alert SMS sent to {to_number}: {message.sid}")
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
                    {"title": "Type", "value": kind.replace('_', ' ').title(), "short": True},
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
    
    # 3. Email notification (async to avoid blocking)
    email_enabled = os.environ.get('ZTNA_ALERT_EMAIL_ENABLED')
    logger.info(f"Email alerts: ZTNA_ALERT_EMAIL_ENABLED={email_enabled}")
    
    if email_enabled == '1':
        try:
            ALERT_NOTIFICATION_QUEUE.put_nowait(('email', severity, kind, user, device, details))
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
            ALERT_NOTIFICATION_QUEUE.put_nowait(('sms', severity, kind, user, device, details))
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
            
            notif_type, severity, kind, user, device, details = notification
            logger.info(f"Worker processing: {notif_type} for {kind}")
            
            try:
                if notif_type == 'email':
                    logger.info(f"Sending email alert for {kind}")
                    ok = send_alert_email(severity, kind, user, device, details)
                    (logger.info if ok else logger.error)(f"Email alert {'sent' if ok else 'NOT sent'} for {kind}")
                elif notif_type == 'sms':
                    logger.info(f"Sending SMS alert for {kind}")
                    ok = send_alert_sms(severity, kind, user, device, details)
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
    
    twilio_sid = os.environ.get('TWILIO_ACCOUNT_SID')
    twilio_token = os.environ.get('TWILIO_AUTH_TOKEN')
    twilio_from = os.environ.get('TWILIO_FROM_NUMBER')
    
    if not all([twilio_sid, twilio_token, twilio_from]):
        logger.warning("Twilio not configured for SMS notification")
        return False
    
    try:
        from twilio.rest import Client
        
        client = Client(twilio_sid, twilio_token)
        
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
            
            msg = client.messages.create(
                body=message,
                from_=twilio_from,
                to=phone
            )
            
            logger.info(f"SMS notification sent to {phone} (SID: {msg.sid})")
        
        return True
    except Exception as e:
        logger.error(f"Failed to send SMS notification: {e}")
        return False
