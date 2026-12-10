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

def send_alert_email(severity, kind, user, device, details):
    """Send email alert to security team"""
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
        
        # Determine emoji and color based on severity
        emoji_map = {"LOW": "ℹ️", "MEDIUM": "⚠️", "HIGH": "🔴", "CRITICAL": "🚨"}
        color_map = {"LOW": "#3498db", "MEDIUM": "#f39c12", "HIGH": "#e74c3c", "CRITICAL": "#c0392b"}
        emoji = emoji_map.get(severity, "⚠️")
        color = color_map.get(severity, "#f39c12")
        
        subject = f"{emoji} ZTNA {severity} Alert: {kind.replace('_', ' ').title()}"
        
        # Plain text version
        text = f"""
ZTNA Security Alert
{'='*50}

Severity: {severity}
Type: {kind.replace('_', ' ').title()}
User: {user or 'N/A'}
Device: {device or 'N/A'}
Time: {time.strftime('%Y-%m-%d %H:%M:%S')}

Details:
{details}

{'='*50}

Please review this alert immediately in the ZTNA Manager Console.

This is an automated alert from your ZTNA system.
"""
        
        # HTML version
        html = f"""
<html>
<body style="font-family: Arial, sans-serif; max-width: 700px; margin: 0 auto; background: #f5f5f5;">
    <div style="background: {color}; padding: 25px; text-align: center; border-radius: 10px 10px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">{emoji} ZTNA Security Alert</h1>
    </div>
    
    <div style="background: white; padding: 30px; border-radius: 0 0 10px 10px;">
        <table style="width: 100%; border-collapse: collapse;">
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid #eee; font-weight: bold; width: 30%;">Severity:</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">
                    <span style="background: {color}; color: white; padding: 4px 12px; border-radius: 4px; font-weight: bold;">
                        {severity}
                    </span>
                </td>
            </tr>
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid #eee; font-weight: bold;">Alert Type:</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">{kind.replace('_', ' ').title()}</td>
            </tr>
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid #eee; font-weight: bold;">User:</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">{user or 'N/A'}</td>
            </tr>
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid #eee; font-weight: bold;">Device:</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">{device or 'N/A'}</td>
            </tr>
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid #eee; font-weight: bold;">Time:</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">{time.strftime('%Y-%m-%d %H:%M:%S')}</td>
            </tr>
        </table>
        
        <div style="background: #f9f9f9; padding: 20px; margin: 25px 0; border-left: 4px solid {color}; border-radius: 4px;">
            <h3 style="margin-top: 0; color: #333;">Details:</h3>
            <p style="color: #555; line-height: 1.6; margin: 0;">{details}</p>
        </div>
        
        <div style="text-align: center; margin-top: 30px;">
            <p style="color: #666; font-size: 14px;">
                Please review this alert immediately in the ZTNA Manager Console.
            </p>
        </div>
        
        <div style="border-top: 1px solid #eee; margin-top: 30px; padding-top: 20px; text-align: center;">
            <p style="color: #999; font-size: 12px; margin: 0;">
                This is an automated alert from your ZTNA system.
            </p>
        </div>
    </div>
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
        
        logger.info(f"Alert email sent: {kind} - {severity}")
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
            print(f"📱 SECURITY ALERT - SMS NOTIFICATION")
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
                logger.error(f"Failed to send SMS to {to_number}: {e}")
        
        if success_count > 0:
            ALERT_STATS["sent"] += success_count
            return True
        else:
            ALERT_STATS["failed"] += 1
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
    # 1. Store in database
    alert_id = db_alert(severity, kind, user, device, details, ref)
    
    if alert_id is None:
        logger.error(f"Failed to store alert: {kind}")
        return None
    
    # 2. GUI event (already done in db_alert via publish_gui_event)
    
    # 3. Email notification (async to avoid blocking)
    if os.environ.get('ZTNA_ALERT_EMAIL_ENABLED') == '1':
        try:
            ALERT_NOTIFICATION_QUEUE.put_nowait(('email', severity, kind, user, device, details))
        except queue.Full:
            logger.warning("Alert notification queue is full")
    
    # 4. SMS notification (async)
    if os.environ.get('ZTNA_ALERT_SMS_ENABLED') == '1':
        try:
            ALERT_NOTIFICATION_QUEUE.put_nowait(('sms', severity, kind, user, device, details))
        except queue.Full:
            logger.warning("Alert notification queue is full")
    
    # 5. Webhook notification (async)
    if os.environ.get('ZTNA_ALERT_WEBHOOK'):
        try:
            ALERT_NOTIFICATION_QUEUE.put_nowait(('webhook', severity, kind, user, device, details))
        except queue.Full:
            logger.warning("Alert notification queue is full")
    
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
            
            try:
                if notif_type == 'email':
                    send_alert_email(severity, kind, user, device, details)
                elif notif_type == 'sms':
                    send_alert_sms(severity, kind, user, device, details)
                elif notif_type == 'webhook':
                    send_alert_webhook(severity, kind, user, device, details)
            except Exception as e:
                logger.error(f"Error sending {notif_type} notification: {e}")
            
            ALERT_NOTIFICATION_QUEUE.task_done()
            
        except queue.Empty:
            continue
        except Exception as e:
            logger.error(f"Alert notification worker error: {e}")
            time.sleep(1)
    
    logger.info("Alert notification worker stopped")

# Start the notification worker thread
_alert_worker_thread = None

def start_alert_notification_worker():
    """Start the background alert notification worker"""
    global _alert_worker_thread
    
    if _alert_worker_thread is not None and _alert_worker_thread.is_alive():
        return
    
    _alert_worker_thread = threading.Thread(
        target=alert_notification_worker,
        name="AlertNotificationWorker",
        daemon=True
    )
    _alert_worker_thread.start()
    logger.info("Alert notification worker thread started")

def stop_alert_notification_worker():
    """Stop the background alert notification worker"""
    global _alert_worker_thread
    
    if _alert_worker_thread is not None and _alert_worker_thread.is_alive():
        try:
            ALERT_NOTIFICATION_QUEUE.put(None, timeout=1)  # Shutdown signal
            _alert_worker_thread.join(timeout=5)
        except Exception as e:
            logger.error(f"Error stopping alert worker: {e}")
