# Part 28b of ztna.py - MFA security alerts for manager
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

# =====================================================================================================
#  MFA Security Alerts
#  Monitors MFA activity and alerts manager on suspicious patterns
# =====================================================================================================

# Track MFA verification attempts for anomaly detection
_MFA_ATTEMPT_HISTORY = {}  # user -> [(method, success, timestamp, ip), ...]
_MFA_ALERT_LOCK = threading.Lock()

# Configuration
MFA_FAILED_ATTEMPTS_THRESHOLD = 3  # Alert after N failed attempts
MFA_FAILED_ATTEMPTS_WINDOW = 300  # Within 5 minutes
MFA_MULTIPLE_METHODS_WINDOW = 60  # Rapid method switching (1 minute)

def track_mfa_attempt(user, method, success, ip_address=None):
    """Track MFA verification attempts for security monitoring"""
    with _MFA_ALERT_LOCK:
        if user not in _MFA_ATTEMPT_HISTORY:
            _MFA_ATTEMPT_HISTORY[user] = []
        
        _MFA_ATTEMPT_HISTORY[user].append((method, success, time.time(), ip_address))
        
        # Keep only last 24 hours
        cutoff = time.time() - 86400
        _MFA_ATTEMPT_HISTORY[user] = [
            (m, s, ts, ip) for m, s, ts, ip in _MFA_ATTEMPT_HISTORY[user] if ts > cutoff
        ]

def detect_mfa_failed_attempts(user, method, device=None):
    """Detect multiple failed MFA attempts (potential brute force)"""
    if user not in _MFA_ATTEMPT_HISTORY:
        return False
    
    # Count failed attempts in recent window
    cutoff = time.time() - MFA_FAILED_ATTEMPTS_WINDOW
    recent_failures = [
        (m, ts) for m, success, ts, ip in _MFA_ATTEMPT_HISTORY[user]
        if not success and ts > cutoff and m == method
    ]
    
    if len(recent_failures) >= MFA_FAILED_ATTEMPTS_THRESHOLD:
        details = (
            f"User failed {method.upper()} verification {len(recent_failures)} times "
            f"in {MFA_FAILED_ATTEMPTS_WINDOW // 60} minutes. "
            f"This may indicate a brute force attack or account compromise."
        )
        alert_manager_immediately("HIGH", "MFA_REPEATED_FAILURES", user, device, details)
        logger.warning(f"MFA alert: {user} has {len(recent_failures)} failed {method} attempts")
        return True
    
    return False

def detect_mfa_method_switching(user, method, device=None):
    """Detect rapid switching between MFA methods (potential bypass attempt)"""
    if user not in _MFA_ATTEMPT_HISTORY:
        return False
    
    # Get recent attempts
    cutoff = time.time() - MFA_MULTIPLE_METHODS_WINDOW
    recent_attempts = [
        (m, success, ts) for m, success, ts, ip in _MFA_ATTEMPT_HISTORY[user]
        if ts > cutoff
    ]
    
    if len(recent_attempts) < 3:
        return False
    
    # Check for multiple different methods
    methods_used = set(m for m, success, ts in recent_attempts)
    
    if len(methods_used) >= 2:
        method_list = ', '.join(sorted(methods_used))
        details = (
            f"User attempted {len(methods_used)} different MFA methods "
            f"({method_list}) within {MFA_MULTIPLE_METHODS_WINDOW} seconds. "
            f"This may indicate an MFA bypass attempt."
        )
        alert_manager_immediately("MEDIUM", "MFA_METHOD_SWITCHING", user, device, details)
        logger.warning(f"MFA alert: {user} switching between MFA methods rapidly")
        return True
    
    return False

def detect_mfa_unusual_time(user, method, device=None):
    """Detect MFA verification at unusual hours"""
    current_hour = time.localtime().tm_hour
    
    # Define unusual hours (e.g., 1 AM - 5 AM)
    if 1 <= current_hour <= 5:
        details = (
            f"User completed {method.upper()} verification at {current_hour:02d}:00, "
            f"which is outside normal business hours. "
            f"Verify this is legitimate access."
        )
        alert_manager_immediately("MEDIUM", "MFA_UNUSUAL_HOUR", user, device, details)
        logger.info(f"MFA alert: {user} verified {method} at unusual hour {current_hour:02d}:00")
        return True
    
    return False

def detect_mfa_first_time_method(user, method, device=None):
    """Detect first-time use of an MFA method (informational)"""
    if user not in _MFA_ATTEMPT_HISTORY:
        # First ever MFA attempt
        details = (
            f"User completed their first {method.upper()} verification. "
            f"This is informational - verify user was onboarded correctly."
        )
        alert_manager_immediately("LOW", "MFA_FIRST_TIME_USE", user, device, details)
        logger.info(f"MFA alert: {user} first-time use of {method}")
        return True
    
    # Check if this specific method was used before
    methods_used = set(m for m, success, ts, ip in _MFA_ATTEMPT_HISTORY[user] if success)
    
    if method not in methods_used:
        details = (
            f"User completed {method.upper()} verification for the first time. "
            f"Previously used methods: {', '.join(sorted(methods_used)) if methods_used else 'None'}. "
            f"Verify this is expected."
        )
        alert_manager_immediately("LOW", "MFA_NEW_METHOD_USED", user, device, details)
        logger.info(f"MFA alert: {user} first-time use of new method {method}")
        return True
    
    return False

def detect_mfa_code_expired_repeatedly(user, method, device=None):
    """Detect repeated expired code attempts (user may need help)"""
    if user not in _MFA_ATTEMPT_HISTORY:
        return False
    
    # This is detected when user keeps requesting codes but not using them
    # Actual implementation would track code requests vs verifications
    # For now, we'll track in the MFA verification module
    pass

def alert_mfa_verification_success(user, method, device=None):
    """Alert on successful MFA verification (informational, can be used for audit)"""
    # Track the successful attempt
    track_mfa_attempt(user, method, True)
    
    # Check for first-time usage patterns
    detect_mfa_first_time_method(user, method, device)
    
    # Check for unusual time
    detect_mfa_unusual_time(user, method, device)
    
    # Log to audit
    logger.info(f"MFA success: {user} verified {method} from device {device or 'unknown'}")

def alert_mfa_verification_failure(user, method, device=None, reason="Invalid code", final=False):
    """Alert on failed MFA verification. final=True: this failure used up the code's last attempt, which raises
    MFA_MAX_ATTEMPTS_EXCEEDED, so MFA_REPEATED_FAILURES is not sent as a second HIGH alert for the same event."""
    # Track the failed attempt
    track_mfa_attempt(user, method, False)
    
    # Check for repeated failures (brute force)
    if not final:
        detect_mfa_failed_attempts(user, method, device)
    
    # Check for method switching (bypass attempt)
    detect_mfa_method_switching(user, method, device)
    
    # Log to audit
    logger.warning(f"MFA failure: {user} failed {method} verification from device {device or 'unknown'}: {reason}")

def alert_mfa_code_sent(user, method, destination, device=None):
    """Alert when MFA code is sent (for audit trail)"""
    # This creates an audit entry for code sending
    # Useful for tracking if codes are being sent but not verified
    logger.info(f"MFA code sent: {method} code sent to {user} at {destination}")
    
    # Could detect if too many codes are requested without verification
    # For now, rate limiting in 28a_mfa_verification.py handles this

def alert_mfa_rate_limited(user, method, device=None):
    """Alert when user is rate limited (may indicate automated attack)"""
    details = (
        f"User was rate limited on {method.upper()} code requests. "
        f"Multiple codes requested in short time. "
        f"This may indicate an automated attack or user confusion."
    )
    alert_manager_immediately("MEDIUM", "MFA_RATE_LIMITED", user, device, details)
    logger.warning(f"MFA alert: {user} rate limited on {method} code requests")

def alert_mfa_max_attempts_exceeded(user, method, device=None):
    """Alert when user exceeds max verification attempts"""
    details = (
        f"User exceeded maximum verification attempts for {method.upper()}. "
        f"Code has been invalidated. "
        f"This may indicate incorrect code, account compromise, or technical issues."
    )
    alert_manager_immediately("HIGH", "MFA_MAX_ATTEMPTS_EXCEEDED", user, device, details)
    logger.warning(f"MFA alert: {user} exceeded max attempts for {method}")

def get_mfa_stats_for_user(user):
    """Get MFA statistics for a specific user"""
    if user not in _MFA_ATTEMPT_HISTORY:
        return {
            "total_attempts": 0,
            "successful": 0,
            "failed": 0,
            "methods_used": set(),
            "last_attempt": None
        }
    
    attempts = _MFA_ATTEMPT_HISTORY[user]
    successful = [a for a in attempts if a[1]]  # a[1] is success flag
    failed = [a for a in attempts if not a[1]]
    methods = set(a[0] for a in attempts)  # a[0] is method
    last_attempt = max(a[2] for a in attempts) if attempts else None  # a[2] is timestamp
    
    return {
        "total_attempts": len(attempts),
        "successful": len(successful),
        "failed": len(failed),
        "methods_used": methods,
        "last_attempt": last_attempt,
        "last_attempt_formatted": time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(last_attempt)) if last_attempt else None
    }

def get_mfa_stats_summary():
    """Get overall MFA statistics"""
    total_users = len(_MFA_ATTEMPT_HISTORY)
    total_attempts = sum(len(attempts) for attempts in _MFA_ATTEMPT_HISTORY.values())
    
    all_attempts = []
    for user_attempts in _MFA_ATTEMPT_HISTORY.values():
        all_attempts.extend(user_attempts)
    
    successful = sum(1 for m, success, ts, ip in all_attempts if success)
    failed = sum(1 for m, success, ts, ip in all_attempts if not success)
    
    # Recent activity (last hour)
    cutoff = time.time() - 3600
    recent_attempts = [a for a in all_attempts if a[2] > cutoff]  # a[2] is timestamp
    
    return {
        "total_users": total_users,
        "total_attempts": total_attempts,
        "successful": successful,
        "failed": failed,
        "success_rate": (successful / total_attempts * 100) if total_attempts > 0 else 0,
        "recent_attempts_1h": len(recent_attempts),
        "active_users": len(set(user for user, attempts in _MFA_ATTEMPT_HISTORY.items() 
                                if any(a[2] > cutoff for a in attempts)))
    }

# Integrate with existing alert system
def enhanced_mfa_alert_on_verification(user, method, success, device=None, reason=None):
    """
    Enhanced MFA alert function called after every verification attempt
    Integrates with existing alert_manager_immediately system
    """
    if success:
        alert_mfa_verification_success(user, method, device)
    else:
        alert_mfa_verification_failure(user, method, device, reason or "Verification failed")



# =====================================================================================================
#  Manager Console Login Alerts
#  Monitors manager console access attempts for security
# =====================================================================================================

# Track manager login attempts for brute force detection
_MANAGER_LOGIN_ATTEMPTS = []  # [(username, success, timestamp), ...]
_MANAGER_LOGIN_LOCK = threading.Lock()

# Configuration
MANAGER_FAILED_LOGIN_THRESHOLD = 3  # Alert after N failed attempts
MANAGER_FAILED_LOGIN_WINDOW = 300  # Within 5 minutes

def track_manager_login_attempt(username, success):
    """Track manager login attempts for security monitoring"""
    with _MANAGER_LOGIN_LOCK:
        _MANAGER_LOGIN_ATTEMPTS.append((username, success, time.time()))
        
        # Keep only last 24 hours
        cutoff = time.time() - 86400
        _MANAGER_LOGIN_ATTEMPTS[:] = [
            (u, s, ts) for u, s, ts in _MANAGER_LOGIN_ATTEMPTS if ts > cutoff
        ]

def detect_manager_brute_force():
    """Detect brute force attacks on manager console"""
    with _MANAGER_LOGIN_LOCK:
        cutoff = time.time() - MANAGER_FAILED_LOGIN_WINDOW
        recent_failures = [
            (username, ts) for username, success, ts in _MANAGER_LOGIN_ATTEMPTS
            if not success and ts > cutoff
        ]
        
        if len(recent_failures) >= MANAGER_FAILED_LOGIN_THRESHOLD:
            usernames = ', '.join(set(u for u, ts in recent_failures))
            details = (
                f"Manager Console brute force detected: {len(recent_failures)} failed login attempts "
                f"in {MANAGER_FAILED_LOGIN_WINDOW // 60} minutes. "
                f"Attempted usernames: {usernames}. "
                f"This may indicate an unauthorized access attempt."
            )
            alert_manager_immediately("CRITICAL", "MANAGER_BRUTE_FORCE", usernames, "manager-desktop", details)
            logger.critical(f"Manager Console brute force detected: {len(recent_failures)} attempts")
            return True
    
    return False

def detect_manager_unusual_hour(username):
    """Detect manager login at unusual hours"""
    current_hour = time.localtime().tm_hour
    
    # Define unusual hours (e.g., midnight to 6 AM)
    if 0 <= current_hour <= 6:
        details = (
            f"Manager Console login at {current_hour:02d}:00 by user '{username}'. "
            f"This is outside normal business hours (7 AM - 11 PM). "
            f"Verify this is authorized administrative access."
        )
        alert_manager_immediately("MEDIUM", "MANAGER_LOGIN_UNUSUAL_HOUR", username, "manager-desktop", details)
        logger.info(f"Manager Console unusual hour login: {username} at {current_hour:02d}:00")
        return True
    
    return False

def get_manager_login_stats():
    """Get manager login statistics"""
    with _MANAGER_LOGIN_LOCK:
        total = len(_MANAGER_LOGIN_ATTEMPTS)
        successful = sum(1 for u, success, ts in _MANAGER_LOGIN_ATTEMPTS if success)
        failed = sum(1 for u, success, ts in _MANAGER_LOGIN_ATTEMPTS if not success)
        
        # Recent activity (last hour)
        cutoff = time.time() - 3600
        recent = sum(1 for u, success, ts in _MANAGER_LOGIN_ATTEMPTS if ts > cutoff)
        
        return {
            "total_attempts": total,
            "successful": successful,
            "failed": failed,
            "success_rate": (successful / total * 100) if total > 0 else 0,
            "recent_attempts_1h": recent
        }

