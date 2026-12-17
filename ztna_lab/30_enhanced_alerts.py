# Part 30 of ztna.py - Enhanced alert detection: off-hours access, impossible travel, multi-device, privilege escalation.
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

# =====================================================================================================
#  Enhanced Alert Detection
#  Detects suspicious patterns: off-hours access, impossible travel, multiple devices, privilege escalation
# =====================================================================================================

USER_LOCATION_HISTORY = {}  # user -> [(location, timestamp), ...]
USER_DEVICE_HISTORY = {}   # user -> [(device, timestamp), ...]
USER_ACCESS_HISTORY = {}   # user -> [(resource, timestamp, decision), ...]

# Location distance estimates (in kilometers, for impossible travel detection)
LOCATION_DISTANCES = {
    ('office', 'home'): 15,
    ('home', 'office'): 15,
    ('office', 'unknown'): 50,
    ('unknown', 'office'): 50,
    ('home', 'unknown'): 50,
    ('unknown', 'home'): 50,
}

MAX_TRAVEL_SPEED_KMH = 800  # Realistic max travel speed (airplane)

def track_user_location(user, location):
    """Track user's location history for impossible travel detection"""
    if user not in USER_LOCATION_HISTORY:
        USER_LOCATION_HISTORY[user] = []
    
    USER_LOCATION_HISTORY[user].append((location, time.time()))
    
    # Keep only last 24 hours
    cutoff = time.time() - 86400
    USER_LOCATION_HISTORY[user] = [(loc, ts) for loc, ts in USER_LOCATION_HISTORY[user] if ts > cutoff]

def track_user_device(user, device):
    """Track user's device history for multi-device detection"""
    if user not in USER_DEVICE_HISTORY:
        USER_DEVICE_HISTORY[user] = []
    
    USER_DEVICE_HISTORY[user].append((device, time.time()))
    
    # Keep only last 1 hour
    cutoff = time.time() - 3600
    USER_DEVICE_HISTORY[user] = [(dev, ts) for dev, ts in USER_DEVICE_HISTORY[user] if ts > cutoff]

def track_user_access(user, resource, decision):
    """Track user's access attempts for privilege escalation detection"""
    if user not in USER_ACCESS_HISTORY:
        USER_ACCESS_HISTORY[user] = []
    
    USER_ACCESS_HISTORY[user].append((resource, time.time(), decision))
    
    # Keep only last 24 hours
    cutoff = time.time() - 86400
    USER_ACCESS_HISTORY[user] = [(res, ts, dec) for res, ts, dec in USER_ACCESS_HISTORY[user] if ts > cutoff]

def detect_off_hours_access(user, device, resource):
    """Detect access outside of allowed hours"""
    if resource not in RESOURCES:
        return False
    
    resource_info = RESOURCES[resource]
    allowed_hours = resource_info.get("hours", [0, 24])
    
    current_hour = time.localtime().tm_hour
    
    # Check if current hour is outside allowed range
    if current_hour < allowed_hours[0] or current_hour > allowed_hours[1]:
        details = f"Accessed {resource} at {current_hour:02d}:00 (allowed: {allowed_hours[0]:02d}:00-{allowed_hours[1]:02d}:00)"
        alert_manager_immediately("MEDIUM", "OFF_HOURS_ACCESS", user, device, details)
        return True
    
    return False

def detect_impossible_travel(user, device, location):
    """Detect if user location changed faster than physically possible"""
    if user not in USER_LOCATION_HISTORY or not USER_LOCATION_HISTORY[user]:
        return False
    
    # Get last location
    last_location, last_time = USER_LOCATION_HISTORY[user][-1]
    
    if last_location == location:
        return False
    
    # Calculate time difference in hours
    time_diff_hours = (time.time() - last_time) / 3600
    
    # Only check if less than 12 hours (otherwise it's reasonable travel time)
    if time_diff_hours > 12:
        return False
    
    # Get distance between locations
    distance_km = LOCATION_DISTANCES.get((last_location, location), 0)
    
    if distance_km == 0:
        return False
    
    # Calculate required speed
    required_speed = distance_km / time_diff_hours if time_diff_hours > 0 else float('inf')
    
    # Check if speed is impossible
    if required_speed > MAX_TRAVEL_SPEED_KMH:
        details = f"Location changed from {last_location} to {location} in {time_diff_hours:.1f}h (requires {required_speed:.0f} km/h)"
        alert_manager_immediately("CRITICAL", "IMPOSSIBLE_TRAVEL", user, device, details)
        return True
    
    # Check for rapid location changes (less than 1 hour)
    if time_diff_hours < 1 and distance_km > 10:
        details = f"Rapid location change from {last_location} to {location} in {time_diff_hours*60:.0f} minutes"
        alert_manager_immediately("HIGH", "RAPID_LOCATION_CHANGE", user, device, details)
        return True
    
    return False

def detect_multiple_device_access(user, device):
    """Detect if user is accessing from multiple devices in short time"""
    if user not in USER_DEVICE_HISTORY or len(USER_DEVICE_HISTORY[user]) < 2:
        return False
    
    # Get unique devices in last 5 minutes
    cutoff = time.time() - 300
    recent_devices = set(dev for dev, ts in USER_DEVICE_HISTORY[user] if ts > cutoff)
    
    # Alert if more than 2 devices
    if len(recent_devices) > 2:
        device_list = ', '.join(sorted(recent_devices))
        details = f"User accessed from {len(recent_devices)} devices in 5 minutes: {device_list}"
        alert_manager_immediately("HIGH", "MULTIPLE_DEVICE_ACCESS", user, device, details)
        return True
    
    # Check for device switching (different device than last one, within 1 minute)
    if len(USER_DEVICE_HISTORY[user]) >= 2:
        last_device, last_time = USER_DEVICE_HISTORY[user][-2]
        current_time = time.time()
        
        if device != last_device and (current_time - last_time) < 60:
            details = f"Rapid device switch from {last_device} to {device} within 1 minute"
            alert_manager_immediately("MEDIUM", "RAPID_DEVICE_SWITCH", user, device, details)
            return True
    
    return False

def detect_privilege_escalation(user, device, resource, decision, reasons):
    """Detect privilege escalation attempts"""
    if user not in USER_ACCESS_HISTORY:
        return False
    
    # Check if access was just granted (approval or exception)
    recent_grants = []
    cutoff = time.time() - 300  # Last 5 minutes
    
    for res, ts, dec in USER_ACCESS_HISTORY[user]:
        if ts > cutoff and dec == "ALLOW":
            recent_grants.append((res, ts))
    
    # Check if current denial is for insufficient role
    insufficient_role = any("insufficient role" in str(r).lower() or "role" in str(r).lower() for r in reasons)
    insufficient_posture = any("posture" in str(r).lower() for r in reasons)
    
    # Scenario 1: Just got access to something, now trying to access higher privilege resource
    if decision == "DENY" and insufficient_role and len(recent_grants) > 0:
        last_grant_resource, last_grant_time = recent_grants[-1]
        time_since_grant = time.time() - last_grant_time
        
        if time_since_grant < 120:  # Within 2 minutes
            details = f"Attempted {resource} access {time_since_grant:.0f}s after being granted {last_grant_resource}"
            alert_manager_immediately("HIGH", "PRIVILEGE_ESCALATION_ATTEMPT", user, device, details)
            return True
    
    # Scenario 2: Multiple rapid denials for high-privilege resources
    recent_denials = []
    for res, ts, dec in USER_ACCESS_HISTORY[user]:
        if ts > cutoff and dec == "DENY":
            recent_denials.append((res, ts))
    
    if len(recent_denials) >= 3:
        denied_resources = [res for res, ts in recent_denials]
        details = f"Multiple access denials in 5 minutes: {', '.join(set(denied_resources))}"
        alert_manager_immediately("MEDIUM", "REPEATED_ACCESS_ATTEMPTS", user, device, details)
        return True
    
    # Scenario 3: Trying to access admin resources after normal resource access
    admin_resources = ["admin-panel", "siem-console", "legal-vault"]
    
    if resource in admin_resources and decision == "DENY":
        # Check if user successfully accessed normal resources recently
        recent_normal_access = [res for res, ts, dec in USER_ACCESS_HISTORY[user] 
                                if ts > cutoff and dec == "ALLOW" and res not in admin_resources]
        
        if len(recent_normal_access) > 0:
            details = f"Attempted admin resource '{resource}' after normal access to {', '.join(set(recent_normal_access))}"
            alert_manager_immediately("MEDIUM", "ADMIN_ACCESS_ATTEMPT", user, device, details)
            return True
    
    return False

def detect_suspicious_pattern(user, device, resource, decision):
    """Detect suspicious access patterns that don't fit other categories"""
    if user not in USER_ACCESS_HISTORY:
        return False
    
    # Pattern 1: Accessing many different resources rapidly
    cutoff = time.time() - 300  # Last 5 minutes
    recent_resources = set(res for res, ts, dec in USER_ACCESS_HISTORY[user] if ts > cutoff)
    
    if len(recent_resources) >= 5:
        resource_list = ', '.join(sorted(recent_resources))
        details = f"Accessed {len(recent_resources)} different resources in 5 minutes: {resource_list}"
        alert_manager_immediately("MEDIUM", "RAPID_RESOURCE_SCANNING", user, device, details)
        return True
    
    # Pattern 2: First-time access to sensitive resource
    sensitive_resources = ["admin-panel", "siem-console", "legal-vault", "hr-db", "finance-ledger"]
    
    if resource in sensitive_resources and decision == "ALLOW":
        # Check if this is first ever access to this resource
        previous_access = any(res == resource for res, ts, dec in USER_ACCESS_HISTORY[user][:-1])
        if not previous_access:
            # The in-memory history starts empty after every restart, so also check the stored access log
            # (this decision is already recorded there: an earlier ALLOW means a count above 1)
            try:
                with closing(sqlite3.connect(DB_FILE, timeout=5)) as c:
                    n = c.execute("SELECT COUNT(*) FROM access_events WHERE user=? AND resource=? AND decision='ALLOW'", (user, resource)).fetchone()[0]
                previous_access = n > 1
            except sqlite3.Error:
                pass
        
        if not previous_access:
            details = f"First-time access to sensitive resource: {resource}"
            alert_manager_immediately("LOW", "FIRST_TIME_SENSITIVE_ACCESS", user, device, details)
            return True
    
    return False

def enhanced_detect_alerts(kw):
    """
    Enhanced alert detection that runs after every access decision
    Combines original detect_alerts logic with new detection patterns
    """
    user = kw.get("user")
    device = kw.get("device")
    resource = kw.get("resource")
    decision = kw.get("decision")
    reasons = kw.get("reasons", [])
    location = kw.get("location")
    
    if not user or not device or not resource:
        return
    
    # Track history
    if location:
        track_user_location(user, location)
    
    track_user_device(user, device)
    track_user_access(user, resource, decision)
    
    # Run all detection checks
    if decision == "ALLOW":
        # Check for off-hours access
        detect_off_hours_access(user, device, resource)
        
        # Check for impossible travel
        if location:
            detect_impossible_travel(user, device, location)
        
        # Check for suspicious patterns
        detect_suspicious_pattern(user, device, resource, decision)
    
    # Check for multiple device access
    detect_multiple_device_access(user, device)
    
    # Check for privilege escalation
    if decision == "DENY":
        detect_privilege_escalation(user, device, resource, decision, reasons)
    
    # Run original detect_alerts logic (brute force, lateral movement, etc.)
    try:
        detect_alerts(kw)
    except Exception as e:
        logger.error(f"Error in original detect_alerts: {e}")
