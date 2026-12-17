# Part 31 of ztna.py - Facial Recognition with Real Camera-Based Liveness Detection
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

"""
Real Facial Recognition with Liveness Detection
================================================

Production-only feature using OpenCV YuNet face detection, SFace embeddings,
and MediaPipe-based liveness checks (blink detection, head pose estimation).

Security Notice:
- 2D webcam liveness reduces casual spoofing but can be defeated by high-quality
  video replays or deepfakes
- Used as THIRD factor (after password + MFA), not standalone
- Templates are encrypted and stored separately from user data
- See FACE_README.md for full details
"""

import threading
import subprocess
import json
import time
import sys
import random
import tempfile
import os
from collections import deque

# Face recognition state
FACE_ENROLLMENTS = {}  # username -> {"embedding": [...], "enrolled_at": timestamp}
FACE_ENROLLMENT_LOCK = threading.Lock()
FACE_TEMPLATES_FILE = None  # Set during init
CAMERA_AVAILABLE_CACHE = None  # (result, timestamp) tuple
CAMERA_CACHE_TTL = 30  # seconds
VERIFICATION_FAILURES = {}  # username -> deque of failure timestamps
FAILURE_WINDOW = 600  # 10 minutes in seconds
FAILURE_THRESHOLD = 3  # Alert after 3 failures

# Configuration from environment
FACE_REQUIRED = True  # Set during init from ZTNA_FACE_REQUIRED
SIMILARITY_THRESHOLD = 0.363  # SFace recommended threshold

def _get_face_templates_path():
    """Get path to face templates file"""
    return os.path.join(DATA_DIR, "face_templates.json")

def _encrypt_template(template_data):
    """Encrypt face template with AES-GCM"""
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        raise RuntimeError("cryptography package required for face template encryption")
    
    nonce = secrets.token_bytes(12)
    cipher = AESGCM(_totp_wrap_key())
    
    # Serialize template data as JSON
    plaintext = json.dumps(template_data).encode('utf-8')
    ciphertext = cipher.encrypt(nonce, plaintext, b"ztna-face-v1")
    
    # Return base64-encoded nonce + ciphertext
    blob = nonce + ciphertext
    return "v1:" + base64.urlsafe_b64encode(blob).decode().rstrip("=")

def _decrypt_template(encrypted):
    """Decrypt face template"""
    if not isinstance(encrypted, str) or not encrypted.startswith("v1:"):
        raise ValueError("Invalid encrypted template format")
    
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        raise RuntimeError("cryptography package required for face template decryption")
    
    try:
        blob = base64.urlsafe_b64decode(encrypted[3:] + "=" * ((4-len(encrypted[3:])%4)%4))
        if len(blob) < 29:
            raise ValueError("Encrypted blob too short")
        
        nonce = blob[:12]
        ciphertext = blob[12:]
        
        plaintext = AESGCM(_totp_wrap_key()).decrypt(nonce, ciphertext, b"ztna-face-v1")
        return json.loads(plaintext.decode('utf-8'))
    except Exception:
        raise RuntimeError("Failed to decrypt face template - check wrapping key")

def _load_face_templates():
    """Load face templates from encrypted file"""
    templates = {}
    templates_path = _get_face_templates_path()
    
    try:
        with open(templates_path, 'r', encoding='utf-8') as f:
            encrypted_data = json.load(f)
        
        for username, encrypted_template in encrypted_data.items():
            try:
                templates[username] = _decrypt_template(encrypted_template)
            except Exception as e:
                logger.error(f"Failed to decrypt template for {username}: {e}")
    except FileNotFoundError:
        pass  # No templates file yet
    except Exception as e:
        logger.error(f"Failed to load face templates: {e}")
    
    return templates

def _save_face_templates():
    """Save face templates to encrypted file"""
    templates_path = _get_face_templates_path()
    Path(templates_path).parent.mkdir(parents=True, exist_ok=True)
    
    encrypted_data = {}
    encryption_errors = []
    with FACE_ENROLLMENT_LOCK:
        for username, template in FACE_ENROLLMENTS.items():
            try:
                encrypted_data[username] = _encrypt_template(template)
            except Exception as e:
                logger.error(f"Failed to encrypt template for {username}: {e}")
                encryption_errors.append((username, str(e)))
    
    # If there were encryption errors, do NOT overwrite the file
    if encryption_errors:
        logger.error(f"Refusing to save face templates: {len(encryption_errors)} encryption error(s)")
        for username, error in encryption_errors:
            logger.error(f"  - {username}: {error}")
        raise RuntimeError(f"Failed to encrypt {len(encryption_errors)} face template(s) - file not updated")
    
    _atomic_json_replace(templates_path, encrypted_data)

def _probe_camera():
    """Probe for working camera (non-blocking, cached)"""
    global CAMERA_AVAILABLE_CACHE
    
    # Check cache first
    now = time.time()
    if CAMERA_AVAILABLE_CACHE is not None:
        result, timestamp = CAMERA_AVAILABLE_CACHE
        if now - timestamp < CAMERA_CACHE_TTL:
            return result
    
    # Quick check: can we import dependencies?
    try:
        import cv2
        import numpy
        import mediapipe
    except ImportError as e:
        logger.warning(f"Face recognition dependencies not available: {e}")
        CAMERA_AVAILABLE_CACHE = (False, now)
        return False
    
    # Quick check: can we open a camera?
    try:
        # Try index 0 only for quick check
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if cap.isOpened():
            ret, _ = cap.read()
            cap.release()
            if ret:
                CAMERA_AVAILABLE_CACHE = (True, now)
                return True
        cap.release()
    except Exception as e:
        logger.warning(f"Camera probe failed: {e}")
    
    CAMERA_AVAILABLE_CACHE = (False, now)
    return False

def is_face_recognition_available():
    """Check if facial recognition is available (cached, non-blocking)"""
    if os.name != 'nt':
        logger.warning("Facial recognition is currently Windows-only")
        return False
    
    return _probe_camera()

def initialize_face_recognition():
    """Initialize face recognition system (call after USERS is loaded)"""
    global FACE_TEMPLATES_FILE, FACE_REQUIRED, SIMILARITY_THRESHOLD
    
    FACE_TEMPLATES_FILE = _get_face_templates_path()
    
    # Load environment configuration
    FACE_REQUIRED = os.environ.get("ZTNA_FACE_REQUIRED", "1") == "1"
    
    threshold_str = os.environ.get("ZTNA_FACE_SIMILARITY_THRESHOLD", "0.363")
    try:
        SIMILARITY_THRESHOLD = float(threshold_str)
    except ValueError:
        logger.warning(f"Invalid ZTNA_FACE_SIMILARITY_THRESHOLD: {threshold_str}, using default 0.363")
        SIMILARITY_THRESHOLD = 0.363
    
    # Load templates
    try:
        templates = _load_face_templates()
        with FACE_ENROLLMENT_LOCK:
            FACE_ENROLLMENTS.update(templates)
        logger.info(f"Loaded {len(templates)} face template(s)")
    except Exception as e:
        logger.error(f"Failed to initialize face recognition: {e}")
        return False
    
    logger.info(f"Face recognition initialized (required={FACE_REQUIRED}, threshold={SIMILARITY_THRESHOLD})")
    return True

def has_enrolled_face(username):
    """Check if user has enrolled their face"""
    with FACE_ENROLLMENT_LOCK:
        if username in FACE_ENROLLMENTS:
            return True
    
    # Also check USERS dict (for consistency)
    return USERS.get(username, {}).get('face_enrolled', False)

def _generate_challenges(count=2):
    """Generate random liveness challenges"""
    all_challenges = [
        {"action": "blink", "timeout": 10},
        {"action": "turn_left", "timeout": 10},
        {"action": "turn_right", "timeout": 10}
    ]
    
    # Shuffle and pick count challenges
    random.shuffle(all_challenges)
    return all_challenges[:count]

def _track_verification_failure(username):
    """Track verification failure and alert if threshold exceeded"""
    now = time.time()
    
    # Initialize failure tracking for user if needed
    if username not in VERIFICATION_FAILURES:
        VERIFICATION_FAILURES[username] = deque()
    
    # Add current failure
    VERIFICATION_FAILURES[username].append(now)
    
    # Remove failures outside the window
    while VERIFICATION_FAILURES[username] and now - VERIFICATION_FAILURES[username][0] > FAILURE_WINDOW:
        VERIFICATION_FAILURES[username].popleft()
    
    # Check if threshold exceeded
    failure_count = len(VERIFICATION_FAILURES[username])
    if failure_count >= FAILURE_THRESHOLD:
        logger.warning(f"Face verification failure threshold exceeded for {username}: {failure_count} failures in {FAILURE_WINDOW}s")
        
        # Send manager alert
        try:
            alert_manager_immediately(
                "HIGH",
                "FACE_VERIFY_FAILED",
                username,
                "unknown",
                f"User {username} failed face verification {failure_count} times in {FAILURE_WINDOW // 60} minutes"
            )
        except Exception as e:
            logger.error(f"Failed to send face verification alert: {e}")
        
        # Clear failures after alert
        VERIFICATION_FAILURES[username].clear()

def save_face_enrollment(username):
    """Mark user as having enrolled face (called by worker after successful enrollment)"""
    try:
        enrollment_time = time.time()
        
        # Update in-memory enrollments
        with FACE_ENROLLMENT_LOCK:
            if username in FACE_ENROLLMENTS:
                FACE_ENROLLMENTS[username]["enrolled_at"] = enrollment_time
        
        # Update USERS dict
        if username in USERS:
            USERS[username]['face_enrolled'] = True
            USERS[username]['face_enrolled_at'] = enrollment_time
            _persist_users()
        
        # Save templates
        _save_face_templates()
        
        logger.info(f"Face enrollment saved for {username}")
        return True
    except Exception as e:
        logger.error(f"Failed to save face enrollment for {username}: {e}")
        return False

def delete_face_enrollment(username):
    """Delete user's face enrollment and template"""
    try:
        # Remove from in-memory enrollments
        with FACE_ENROLLMENT_LOCK:
            if username in FACE_ENROLLMENTS:
                del FACE_ENROLLMENTS[username]
        
        # Update USERS dict
        if username in USERS:
            USERS[username]['face_enrolled'] = False
            USERS[username].pop('face_enrolled_at', None)
            _persist_users()
        
        # Save templates (without this user)
        _save_face_templates()
        
        logger.info(f"Face enrollment deleted for {username}")
        return True
    except Exception as e:
        logger.error(f"Failed to delete face enrollment for {username}: {e}")
        return False

def enroll_face_interactive(username, consent_given=False):
    """
    Enroll user's face using real camera with liveness checks.
    Launches face_worker.py subprocess.
    
    Args:
        username: Username to enroll
        consent_given: Whether user has given biometric data consent
    
    Returns:
        tuple: (success: bool, message: str)
    """
    if not consent_given:
        return False, "Biometric data consent required before enrollment"
    
    if not is_face_recognition_available():
        return False, "Camera or face recognition dependencies not available"
    
    try:
        logger.info(f"Starting face enrollment for {username}")
        
        # Launch worker process
        # Find worker relative to DATA_DIR or current directory
        worker_path = None
        potential_paths = [
            Path(__file__).parent.parent / "face_worker.py",  # Try part file location
            Path(DATA_DIR).parent / "face_worker.py",  # Try relative to data dir
            Path.cwd() / "face_worker.py",  # Try current directory
        ]
        
        for path in potential_paths:
            if path.exists():
                worker_path = path
                break
        
        if worker_path is None:
            return False, f"Face worker not found in any of: {[str(p) for p in potential_paths]}"
        
        cmd = [sys.executable, str(worker_path), "enroll", username]
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        
        # Read progress messages in a separate thread to avoid deadlock
        result = [None]  # Use list to allow modification in nested function
        stderr_output = []
        read_complete = threading.Event()
        
        def read_output():
            try:
                for line in process.stdout:
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        msg = json.loads(line)
                        if msg.get("type") == "progress":
                            logger.debug(f"Face enrollment progress: {msg.get('message')}")
                        elif msg.get("type") == "result":
                            result[0] = msg
                            break
                    except json.JSONDecodeError:
                        logger.warning(f"Invalid JSON from worker: {line}")
                
                # Read any remaining stderr
                for line in process.stderr:
                    stderr_output.append(line.strip())
            except Exception as e:
                logger.error(f"Error reading face worker output: {e}")
            finally:
                read_complete.set()
        
        reader_thread = threading.Thread(target=read_output, daemon=True)
        reader_thread.start()
        
        # Wait for process to finish (with timeout)
        try:
            process.wait(timeout=90)  # 90 seconds for enrollment
        except subprocess.TimeoutExpired:
            process.kill()
            read_complete.wait(timeout=2)  # Wait briefly for reader thread to finish
            return False, "Enrollment timeout - process took too long"
        
        # Wait for reader thread to finish
        read_complete.wait(timeout=5)
        
        # Check result
        if result[0] is None:
            stderr_text = '\n'.join(stderr_output) if stderr_output else ""
            return False, f"Enrollment failed - no result received. Error: {stderr_text[:200]}"
        
        if result[0].get("success"):
            # Store template
            embedding = result[0].get("data", {}).get("embedding")
            if not embedding:
                return False, "Enrollment succeeded but no embedding received"
            
            with FACE_ENROLLMENT_LOCK:
                FACE_ENROLLMENTS[username] = {
                    "embedding": embedding,
                    "enrolled_at": time.time()
                }
            
            # Save and persist
            if not save_face_enrollment(username):
                return False, "Enrollment succeeded but failed to save template"
            
            # Audit log
            try:
                audit(user=username, device=None, resource="face-enrollment", 
                      decision="ALLOW", reasons=["Face enrollment completed successfully"])
            except Exception as e:
                logger.error(f"Failed to audit face enrollment: {e}")
            
            return True, result[0].get("message", "Face enrolled successfully")
        else:
            return False, result[0].get("message", "Enrollment failed")
    
    except Exception as e:
        logger.error(f"Face enrollment error for {username}: {e}", exc_info=True)
        return False, f"Enrollment error: {str(e)}"

def verify_face_with_liveness(username):
    """
    Verify user's face using real camera with random liveness challenges.
    Launches face_worker.py subprocess.
    
    Args:
        username: Username to verify
    
    Returns:
        tuple: (success: bool, message: str)
    """
    if not is_face_recognition_available():
        return False, "Camera or face recognition dependencies not available"
    
    if not has_enrolled_face(username):
        return False, "No face enrollment found - please enroll first"
    
    try:
        logger.info(f"Starting face verification for {username}")
        
        # Get stored template
        with FACE_ENROLLMENT_LOCK:
            template = FACE_ENROLLMENTS.get(username)
        
        if not template or "embedding" not in template:
            return False, "Face template not found or corrupted"
        
        embedding = template["embedding"]
        
        # Generate random challenges
        challenges = _generate_challenges(2)
        logger.debug(f"Generated challenges for {username}: {[c['action'] for c in challenges]}")
        
        # Launch worker process
        # Find worker relative to DATA_DIR or current directory
        worker_path = None
        potential_paths = [
            Path(__file__).parent.parent / "face_worker.py",  # Try part file location
            Path(DATA_DIR).parent / "face_worker.py",  # Try relative to data dir
            Path.cwd() / "face_worker.py",  # Try current directory
        ]
        
        for path in potential_paths:
            if path.exists():
                worker_path = path
                break
        
        if worker_path is None:
            return False, f"Face worker not found in any of: {[str(p) for p in potential_paths]}"
        
        cmd = [
            sys.executable,
            str(worker_path),
            "verify",
            username,
        ]
        
        # Create temporary files with the sensitive data
        import tempfile
        embedding_file = None
        challenges_file = None
        
        try:
            # Write embedding to temp file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(embedding, f)
                embedding_file = f.name
            
            # Write challenges to temp file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(challenges, f)
                challenges_file = f.name
            
            # Add temp file paths to command
            cmd.append(embedding_file)
            cmd.append(challenges_file)
        
        except Exception as e:
            logger.error(f"Failed to create temporary files for face verification: {e}")
            return False, "Failed to prepare verification data"
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        
        try:
            # Read progress messages in a separate thread to avoid deadlock
            result = [None]  # Use list to allow modification in nested function
            stderr_output = []
            read_complete = threading.Event()
            
            def read_output():
                try:
                    for line in process.stdout:
                        line = line.strip()
                        if not line:
                            continue
                        
                        try:
                            msg = json.loads(line)
                            if msg.get("type") == "progress":
                                logger.debug(f"Face verification progress: {msg.get('message')}")
                            elif msg.get("type") == "result":
                                result[0] = msg
                                break
                        except json.JSONDecodeError:
                            logger.warning(f"Invalid JSON from worker: {line}")
                    
                    # Read any remaining stderr
                    for line in process.stderr:
                        stderr_output.append(line.strip())
                except Exception as e:
                    logger.error(f"Error reading face worker output: {e}")
                finally:
                    read_complete.set()
            
            reader_thread = threading.Thread(target=read_output, daemon=True)
            reader_thread.start()
            
            # Wait for process to finish (with timeout)
            try:
                process.wait(timeout=45)  # 45 seconds for verification
            except subprocess.TimeoutExpired:
                process.kill()
                read_complete.wait(timeout=2)  # Wait briefly for reader thread to finish
                _track_verification_failure(username)
                return False, "Verification timeout - process took too long"
            
            # Wait for reader thread to finish
            read_complete.wait(timeout=5)
            
            # Check result
            if result[0] is None:
                stderr_text = '\n'.join(stderr_output) if stderr_output else ""
                _track_verification_failure(username)
                return False, f"Verification failed - no result received. Error: {stderr_text[:200]}"
            
            result = result[0]
        finally:
            # Clean up temporary files
            for temp_file in [embedding_file, challenges_file]:
                if temp_file:
                    try:
                        os.remove(temp_file)
                    except Exception as e:
                        logger.debug(f"Failed to remove temp file {temp_file}: {e}")
        
        if result.get("success"):
            # Audit log success
            try:
                audit(user=username, device=None, resource="face-verification", 
                      decision="ALLOW", reasons=["Face verification successful with liveness checks"])
            except Exception as e:
                logger.error(f"Failed to audit face verification: {e}")
            
            return True, result.get("message", "Identity verified successfully")
        else:
            # Track failure
            _track_verification_failure(username)
            
            # Audit log failure
            try:
                audit(user=username, device=None, resource="face-verification", 
                      decision="DENY", reasons=[f"Face verification failed: {result.get('message', 'unknown')}"])
            except Exception as e:
                logger.error(f"Failed to audit face verification failure: {e}")
            
            return False, result.get("message", "Verification failed")
    
    except Exception as e:
        logger.error(f"Face verification error for {username}: {e}", exc_info=True)
        _track_verification_failure(username)
        return False, f"Verification error: {str(e)}"

def list_enrolled_faces():
    """Get list of users with enrolled faces"""
    with FACE_ENROLLMENT_LOCK:
        return list(FACE_ENROLLMENTS.keys())

# Note: initialize_face_recognition() is now called from runtime init (01_config_and_runtime.py)
# after USERS is loaded, NOT at module import time
