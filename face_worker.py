#!/usr/bin/env python3
"""
Face recognition worker process - runs separately from main GUI
Communicates via JSON lines on stdout

Uses MediaPipe Tasks API (0.10.30+) for facial landmarks and liveness detection

Configuration loaded from environment variables (see .env.mediapipe.example)
"""
import sys
import json
import time
import os
import numpy as np
import cv2
import mediapipe as mp
from pathlib import Path

# Load environment variables from .env.mediapipe (try multiple paths)
# Using conditional dotenv import - it's optional
try:
    from dotenv import load_dotenv
    _env_files_to_try = [
        '.env.mediapipe',
        'ztna_files/.env.mediapipe',
        Path(__file__).parent / '.env.mediapipe',
    ]
    for env_file in _env_files_to_try:
        try:
            if Path(env_file).exists():
                load_dotenv(str(env_file))
                break
        except Exception:
            pass
except ImportError:
    # dotenv is optional - environment variables can be set directly
    pass

# MediaPipe Tasks imports (0.10.30+)
try:
    import mediapipe as mp
    from mediapipe.tasks.python import vision
    from mediapipe.tasks import python as mp_tasks
    # Correct import paths for mediapipe 0.10.33+
    BaseOptions = mp.tasks.BaseOptions
    Image = mp.Image
    ImageFormat = mp.ImageFormat
    FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
    FaceLandmarker = mp.tasks.vision.FaceLandmarker
    RunningMode = mp.tasks.vision.RunningMode
    MEDIAPIPE_TASKS_AVAILABLE = True
except (ImportError, AttributeError):
    MEDIAPIPE_TASKS_AVAILABLE = False

# Configuration - Load from environment variables with defaults
SIMILARITY_THRESHOLD = float(os.getenv('MEDIAPIPE_SIMILARITY_THRESHOLD', '0.363'))
EYE_AR_THRESHOLD = float(os.getenv('MEDIAPIPE_EYE_AR_THRESHOLD', '0.21'))
HEAD_YAW_THRESHOLD = float(os.getenv('MEDIAPIPE_HEAD_YAW_THRESHOLD', '20'))
HEAD_PITCH_THRESHOLD = float(os.getenv('MEDIAPIPE_HEAD_PITCH_THRESHOLD', '15'))
MIN_FACE_SIZE = int(os.getenv('MEDIAPIPE_MIN_FACE_SIZE', '100'))
ENROLLMENT_FRAMES_PER_POSE = int(os.getenv('MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE', '5'))
VERIFICATION_MATCH_FRAMES = int(os.getenv('MEDIAPIPE_VERIFICATION_MATCH_FRAMES', '3'))
BLINK_SCORE_THRESHOLD = float(os.getenv('MEDIAPIPE_BLINK_SCORE_THRESHOLD', '0.5'))  # MediaPipe eyeBlink blendshape score meaning "eyes closed"
BLINK_MIN_CLOSED_FRAMES = int(os.getenv('MEDIAPIPE_BLINK_MIN_FRAMES', '1'))  # a natural blink lasts only 1-3 camera frames

# Timeouts
ENROLLMENT_STAGE_TIMEOUT = int(os.getenv('MEDIAPIPE_ENROLLMENT_STAGE_TIMEOUT', '20'))
ENROLLMENT_TOTAL_TIMEOUT = int(os.getenv('MEDIAPIPE_ENROLLMENT_TOTAL_TIMEOUT', '90'))
VERIFICATION_TOTAL_TIMEOUT = int(os.getenv('MEDIAPIPE_VERIFICATION_TOTAL_TIMEOUT', '60'))

# Model paths
MODEL_FACE_DETECTION = os.getenv('MEDIAPIPE_MODEL_FACE_DETECTION', 'models/face_detection_yunet_2023mar.onnx')
MODEL_FACE_RECOGNITION = os.getenv('MEDIAPIPE_MODEL_FACE_RECOGNITION', 'models/face_recognition_sface_2021dec.onnx')
MODEL_FACE_LANDMARKER = os.getenv('MEDIAPIPE_MODEL_FACE_LANDMARKER', 'models/face_landmarker.task')

# Debug settings
DEBUG_LOGGING = os.getenv('MEDIAPIPE_DEBUG_LOGGING', '0') == '1'

def log_progress(stage, message, progress=0):
    """Send progress update to parent process"""
    print(json.dumps({"type": "progress", "stage": stage, "message": message, "progress": progress}), flush=True)

def log_result(success, message, data=None):
    """Send final result to parent process"""
    result = {"type": "result", "success": success, "message": message}
    if data:
        result["data"] = data
    print(json.dumps(result), flush=True)

def calculate_eye_aspect_ratio(landmarks, eye_indices):
    """
    Calculate eye aspect ratio for blink detection
    EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
    
    landmarks: list of (x, y) tuples or list of Landmark objects
    eye_indices: list of 6 indices for eye landmarks
    """
    try:
        # Extract coordinates, handling both tuples and Landmark objects
        points = []
        for i in eye_indices:
            lm = landmarks[i]
            if hasattr(lm, 'x') and hasattr(lm, 'y'):
                # MediaPipe Landmark object (normalized 0-1)
                points.append((lm.x, lm.y))
            else:
                # Tuple (pixel coordinates)
                points.append(lm)
        
        p1, p2, p3, p4, p5, p6 = points
        
        # Vertical distances
        v1 = np.linalg.norm(np.array(p2) - np.array(p6))
        v2 = np.linalg.norm(np.array(p3) - np.array(p5))
        
        # Horizontal distance
        h = np.linalg.norm(np.array(p1) - np.array(p4))
        
        if h == 0:
            return 0.3  # Default non-blink value
        
        ear = (v1 + v2) / (2.0 * h)
        return ear
    except Exception as e:
        return 0.3  # Default non-blink value on error

def estimate_head_pose(landmarks, image_shape):
    """
    Estimate head yaw and pitch from face landmarks using MediaPipe or fallback
    
    landmarks: list of Landmark objects (MediaPipe) or (x, y) tuples
    image_shape: (height, width, channels) tuple
    
    Returns: (pitch, yaw) where:
    - pitch: up/down head tilt (-30 to +30°, positive = looking up)
    - yaw: left/right head turn (-40 to +40°, positive = the user turns to their own LEFT in the raw, unmirrored camera image)
    """
    try:
        # Extract coordinates, handling both Landmark objects and tuples
        image_points = []
        landmark_indices = [1, 152, 33, 263, 61, 291]  # nose, chin, eyes, mouth corners
        
        for idx in landmark_indices:
            lm = landmarks[idx]
            if hasattr(lm, 'x') and hasattr(lm, 'y'):
                # MediaPipe Landmark (normalized)
                h, w = image_shape[:2]
                image_points.append((lm.x * w, lm.y * h))
            else:
                # Tuple (pixel coordinates)
                image_points.append(lm)
        
        image_points = np.array(image_points, dtype=np.float32)
        
        # 3D model points (generic face model)
        model_points = np.array([
            (0.0, 0.0, 0.0),          # Nose tip
            (0.0, -330.0, -65.0),     # Chin
            (-225.0, 170.0, -135.0),  # Left eye outer corner
            (225.0, 170.0, -135.0),   # Right eye outer corner
            (-150.0, -150.0, -125.0), # Left mouth corner
            (150.0, -150.0, -125.0)   # Right mouth corner
        ], dtype=np.float32)
        
        # Camera internals
        h, w = image_shape[:2]
        focal_length = w
        center = (w / 2, h / 2)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float32)
        
        dist_coeffs = np.zeros((4, 1))  # Assuming no lens distortion
        
        # Solve PnP
        success, rotation_vec, translation_vec = cv2.solvePnP(
            model_points, image_points, camera_matrix, dist_coeffs, flags=cv2.SOLVEPNP_ITERATIVE
        )
        
        if not success:
            return 0, 0
        
        # Convert rotation vector to rotation matrix
        rotation_mat, _ = cv2.Rodrigues(rotation_vec)
        
        # The face model's y axis points up and the camera's points down, so R contains a 180° turn about x.
        # Turning the head left/right is a rotation about the camera's vertical (y) axis: asin(-R[2,0]).
        # atan2(R[1,0], R[0,0]) is the in-plane tilt (roll); using it as yaw meant head turns were never detected.
        yaw = -np.degrees(np.arcsin(np.clip(-rotation_mat[2, 0], -1.0, 1.0)))
        pitch = -np.degrees(np.arctan2(-rotation_mat[2, 1], -rotation_mat[2, 2]))
        
        return pitch, yaw
    except Exception as e:
        # Fallback if landmarks are invalid
        return 0, 0

_LAST_BLINK_SCORE = None  # eye-blink blendshape score of the frame last passed to get_landmarks_from_image (None = unavailable)

def detect_blink(landmarks, left_eye_indices, right_eye_indices):
    """Detect closed eyes: MediaPipe eye-blink blendshapes when available (robust to eye shape), else eye aspect ratio"""
    if _LAST_BLINK_SCORE is not None:
        return _LAST_BLINK_SCORE >= BLINK_SCORE_THRESHOLD
    left_ear = calculate_eye_aspect_ratio(landmarks, left_eye_indices)
    right_ear = calculate_eye_aspect_ratio(landmarks, right_eye_indices)
    avg_ear = (left_ear + right_ear) / 2.0
    return avg_ear < EYE_AR_THRESHOLD

def load_face_detector():
    """Load YuNet face detector"""
    model_path = Path(__file__).parent / MODEL_FACE_DETECTION
    if not model_path.exists():
        raise RuntimeError(f"Face detection model not found: {model_path}")
    
    detector = cv2.FaceDetectorYN.create(
        str(model_path),
        "",
        (320, 320),
        0.9,  # Score threshold
        0.3,  # NMS threshold
        5000  # Top K
    )
    return detector

def load_face_recognizer():
    """Load SFace face recognizer"""
    model_path = Path(__file__).parent / MODEL_FACE_RECOGNITION
    if not model_path.exists():
        raise RuntimeError(f"Face recognition model not found: {model_path}")
    
    recognizer = cv2.FaceRecognizerSF.create(str(model_path), "")
    return recognizer

def initialize_face_landmarker():
    """
    Initialize MediaPipe Face Landmarker using Tasks API (0.10.30+)
    Returns the landmarker instance or None if unavailable
    """
    if not MEDIAPIPE_TASKS_AVAILABLE:
        return None
    
    try:
        model_path = Path(__file__).parent / MODEL_FACE_LANDMARKER
        
        if not model_path.exists():
            return None  # Model not available, return None for fallback
        
        # Create options using correct API (mp.tasks not vision)
        base_options = BaseOptions(model_asset_path=str(model_path))
        options = FaceLandmarkerOptions(
            base_options=base_options,
            running_mode=RunningMode.IMAGE,
            output_face_blendshapes=True,  # eyeBlinkLeft/eyeBlinkRight scores for blink detection
            num_faces=1  # Only detect one face
        )
        
        # Create landmarker
        landmarker = FaceLandmarker.create_from_options(options)
        return landmarker
    except Exception as e:
        # Model not available or error loading - return None for fallback
        if DEBUG_LOGGING:
            log_progress("warning", f"Failed to initialize FaceLandmarker: {str(e)}", 0)
        return None

def get_landmarks_from_image(landmarker, frame):
    """
    Get face landmarks from a frame using MediaPipe Face Landmarker
    
    Returns:
        (landmarks, face_bb) or (None, None) if no face detected
        landmarks: list of Landmark objects
        face_bb: (x1, y1, x2, y2) bounding box in pixels
    """
    global _LAST_BLINK_SCORE
    _LAST_BLINK_SCORE = None
    try:
        if landmarker is None:
            return None, None
        
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Create MediaPipe image using correct API
        mp_image = Image(image_format=ImageFormat.SRGB, data=frame_rgb)
        
        # Detect landmarks
        detection_result = landmarker.detect(mp_image)
        
        if not detection_result.face_landmarks or len(detection_result.face_landmarks) == 0:
            return None, None
        
        landmarks = detection_result.face_landmarks[0]
        blendshapes = getattr(detection_result, "face_blendshapes", None)
        if blendshapes:
            scores = {c.category_name: c.score for c in blendshapes[0]}
            if "eyeBlinkLeft" in scores and "eyeBlinkRight" in scores:
                _LAST_BLINK_SCORE = (scores["eyeBlinkLeft"] + scores["eyeBlinkRight"]) / 2.0
        
        # Get bounding box from landmarks (approximate)
        h, w = frame.shape[:2]
        x_coords = [lm.x * w for lm in landmarks]
        y_coords = [lm.y * h for lm in landmarks]
        
        x1 = max(0, int(min(x_coords)))
        y1 = max(0, int(min(y_coords)))
        x2 = min(w, int(max(x_coords)))
        y2 = min(h, int(max(y_coords)))
        
        return landmarks, (x1, y1, x2, y2)
    except Exception as e:
        return None, None

def find_camera():
    """Find working camera index"""
    for index in range(4):
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if cap.isOpened():
            ret, _ = cap.read()
            cap.release()
            if ret:
                return index
    return None

def compute_embedding(recognizer, face_image, face_data=None):
    """
    Compute face embedding using SFace
    
    face_data: If provided, use recognizer.alignCrop() for proper alignment
               Otherwise fall back to simple 112x112 resize
    """
    if face_data is not None:
        try:
            # SFace alignment takes the full frame and the YuNet face row: alignCrop(src_img, face_box)
            return recognizer.feature(recognizer.alignCrop(face_image, face_data))
        except Exception:
            x, y, bw, bh = [int(v) for v in face_data[:4]]
            h, w = face_image.shape[:2]
            face_image = face_image[max(0, y):min(h, y + bh), max(0, x):min(w, x + bw)]
    # Fallback: simple resize of a face crop (less accurate)
    return recognizer.feature(cv2.resize(face_image, (112, 112)))

def cosine_similarity(emb1, emb2):
    """Compute cosine similarity between two embeddings"""
    # Flatten embeddings to handle (1,128) or (128,) shapes
    emb1 = np.array(emb1).flatten()
    emb2 = np.array(emb2).flatten()
    return np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))

def enroll_face(username):
    """Enroll user face with liveness checks using MediaPipe Tasks API"""
    try:
        log_progress("init", "Initializing camera and face detection...", 5)
        
        # Find camera
        camera_index = find_camera()
        if camera_index is None:
            log_result(False, "No camera found")
            return
        
        # Load models
        detector = load_face_detector()
        recognizer = load_face_recognizer()
        landmarker = initialize_face_landmarker()
        
        if landmarker is None:
            # Fallback mode: Check if explicitly allowed
            allow_fallback = os.environ.get('ZTNA_FACE_FALLBACK_ALLOW', '0') == '1'
            if not allow_fallback:
                log_result(False, "Face verification unavailable: MediaPipe landmarker not loaded. Set ZTNA_FACE_FALLBACK_ALLOW=1 to allow simulation mode (less secure).")
                return
            # Log warning at WARNING level so it's visible
            print("WARNING: FACE ENROLLMENT USING FALLBACK/SIMULATION MODE - NOT PRODUCTION READY", file=sys.stderr, flush=True)
            log_progress("warning", "FALLBACK MODE: Face detection simulated. This is not secure for production!", 7)
        
        # Eye landmark indices for MediaPipe Face Landmarks
        LEFT_EYE = [33, 160, 158, 133, 153, 144]
        RIGHT_EYE = [362, 385, 387, 263, 373, 380]
        
        # Open camera
        cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        if not cap.isOpened():
            log_result(False, "Failed to open camera")
            return
        
        log_progress("ready", "Camera ready. Position your face in the frame.", 10)
        
        # Enrollment stages
        stages = [
            {"action": "front", "prompt": "Look straight ahead", "yaw_range": (-10, 10), "frames": []},
            {"action": "left", "prompt": "Turn your head to your LEFT", "yaw_range": (15, 40), "frames": []},
            {"action": "right", "prompt": "Turn your head to your RIGHT", "yaw_range": (-40, -15), "frames": []},
            {"action": "blink", "prompt": "Blink naturally", "frames": []}
        ]
        
        current_stage = 0
        blink_detected = False
        blink_frames = 0
        frame_count = 0
        start_time = time.time()
        stage_start_time = time.time()
        MAX_TOTAL_TIME = ENROLLMENT_TOTAL_TIMEOUT  # Configurable timeout
        MAX_STAGE_TIME = ENROLLMENT_STAGE_TIMEOUT  # Configurable timeout per stage
        
        timed_stage = current_stage
        while current_stage < len(stages):
            # Each stage gets its own time limit, counted from when that stage starts
            if current_stage != timed_stage:
                timed_stage = current_stage
                stage_start_time = time.time()
            
            # Check timeouts
            elapsed_total = time.time() - start_time
            elapsed_stage = time.time() - stage_start_time
            
            if elapsed_total > MAX_TOTAL_TIME:
                cap.release()
                cv2.destroyAllWindows()
                log_result(False, "Enrollment timeout - took too long")
                return
            
            if elapsed_stage > MAX_STAGE_TIME:
                # A liveness step that was not performed fails enrollment: a photo cannot turn its head or blink
                cap.release()
                cv2.destroyAllWindows()
                log_result(False, f"Liveness check failed - '{stages[current_stage]['prompt']}' was not detected within {MAX_STAGE_TIME} seconds. Please try again.")
                return
            
            ret, frame = cap.read()
            if not ret:
                continue
            
            frame_count += 1
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w = frame.shape[:2]
            
            # Update detector input size
            detector.setInputSize((w, h))
            
            # Detect face
            _, faces = detector.detect(frame)
            
            stage = stages[current_stage]
            display_frame = frame.copy()
            
            if faces is None or len(faces) == 0:
                prompt = f"[{current_stage+1}/4] {stage['prompt']} - No face detected"
                cv2.putText(display_frame, prompt, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            elif len(faces) > 1:
                prompt = f"[{current_stage+1}/4] {stage['prompt']} - Multiple faces detected"
                cv2.putText(display_frame, prompt, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            else:
                face = faces[0]
                x1, y1, w_box, h_box = face[:4].astype(int)
                
                # Check face size
                if w_box < MIN_FACE_SIZE or h_box < MIN_FACE_SIZE:
                    prompt = f"[{current_stage+1}/4] {stage['prompt']} - Move closer"
                    cv2.putText(display_frame, prompt, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
                    cv2.rectangle(display_frame, (x1, y1), (x1 + w_box, y1 + h_box), (0, 165, 255), 2)
                else:
                    # Extract face ROI
                    face_roi = frame[max(0, y1):min(h, y1+h_box), max(0, x1):min(w, x1+w_box)]
                    
                    # Get landmarks for liveness
                    if landmarker is not None:
                        landmarks, _ = get_landmarks_from_image(landmarker, frame)
                        has_landmarks = landmarks is not None
                    else:
                        # Fallback: Accept face without detailed landmark checking
                        has_landmarks = True
                        landmarks = None
                    
                    if has_landmarks:
                        if landmarks is not None:
                            # Real detection using MediaPipe Face Landmarks
                            pitch, yaw = estimate_head_pose(landmarks, frame.shape)
                        else:
                            # Fallback: Auto-advance based on time
                            yaw, pitch = 0, 0
                        
                        if stage["action"] == "blink":
                            # Blink detection
                            if landmarks is not None:
                                is_blinking = detect_blink(landmarks, LEFT_EYE, RIGHT_EYE)
                            else:
                                # Fallback: Simulate blink every 30 frames (~1 second)
                                is_blinking = (frame_count % 30) < 5
                            
                            if is_blinking:
                                blink_frames += 1
                                if blink_frames >= BLINK_MIN_CLOSED_FRAMES and not blink_detected:
                                    blink_detected = True
                            else:
                                if blink_detected and blink_frames >= BLINK_MIN_CLOSED_FRAMES:
                                    # Blink complete (closed then opened)
                                    stage["frames"].append(face_roi)
                                    log_progress("blink", f"Blink detected! ({len(stage['frames'])}/{ENROLLMENT_FRAMES_PER_POSE})", 70 + (len(stage['frames']) * 5))
                                    if len(stage["frames"]) >= ENROLLMENT_FRAMES_PER_POSE:
                                        current_stage += 1
                                        log_progress("stage_complete", f"Stage {current_stage}/4 complete", 70 + current_stage * 5)
                                blink_frames = 0
                            
                            prompt = f"[{current_stage+1}/4] {stage['prompt']} ({len(stage['frames'])}/{ENROLLMENT_FRAMES_PER_POSE})"
                            color = (0, 255, 0) if is_blinking else (0, 165, 255)
                        else:
                            # Head pose detection
                            if landmarks is not None:
                                # Real detection: Check yaw range
                                yaw_min, yaw_max = stage.get("yaw_range", (-180, 180))
                                correct_pose = yaw_min <= yaw <= yaw_max
                            else:
                                # Fallback: Auto-capture frames every 3rd frame (no real pose detection)
                                correct_pose = True  # Accept all frames in fallback mode
                            
                            if correct_pose and frame_count % 3 == 0:  # Capture every 3rd frame when pose is correct
                                stage["frames"].append((frame.copy(), face.copy()))  # full frame + face row, for aligned embeddings
                                progress = 10 + (current_stage * 20) + (len(stage["frames"]) * 20 // ENROLLMENT_FRAMES_PER_POSE)
                                log_progress(stage["action"], f"{stage['prompt']}: {len(stage['frames'])}/{ENROLLMENT_FRAMES_PER_POSE}", progress)
                                
                                if len(stage["frames"]) >= ENROLLMENT_FRAMES_PER_POSE:
                                    current_stage += 1
                                    log_progress("stage_complete", f"Stage {current_stage}/4 complete", 10 + current_stage * 20)
                            
                            if landmarks is not None:
                                prompt = f"[{current_stage+1}/4] {stage['prompt']} ({len(stage['frames'])}/{ENROLLMENT_FRAMES_PER_POSE}) - Yaw: {yaw:.1f}°"
                            else:
                                prompt = f"[{current_stage+1}/4] {stage['prompt']} ({len(stage['frames'])}/{ENROLLMENT_FRAMES_PER_POSE}) - Auto-capturing..."
                            color = (0, 255, 0) if correct_pose else (0, 165, 255)
                        
                        cv2.putText(display_frame, prompt, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                        cv2.rectangle(display_frame, (x1, y1), (x1 + w_box, y1 + h_box), color, 2)
                    else:
                        prompt = f"[{current_stage+1}/4] {stage['prompt']} - Face landmarks not detected"
                        cv2.putText(display_frame, prompt, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
                        cv2.rectangle(display_frame, (x1, y1), (x1 + w_box, y1 + h_box), (0, 165, 255), 2)
            
            # Progress bar and instructions
            progress_pct = (current_stage / len(stages)) * 100
            bar_width = int((w - 40) * progress_pct / 100)
            cv2.rectangle(display_frame, (20, h - 60), (w - 20, h - 40), (50, 50, 50), -1)
            cv2.rectangle(display_frame, (20, h - 60), (20 + bar_width, h - 40), (0, 255, 0), -1)
            
            # Add ESC instruction
            cv2.putText(display_frame, "Press ESC to cancel", (20, h - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # Show elapsed time
            elapsed = int(time.time() - stage_start_time)
            cv2.putText(display_frame, f"Time: {elapsed}s / {MAX_STAGE_TIME}s", (w - 150, h - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            cv2.imshow("Face Enrollment", display_frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC to cancel
                cap.release()
                cv2.destroyAllWindows()
                log_result(False, "Enrollment cancelled by user")
                return
        
        cap.release()
        cv2.destroyAllWindows()
        
        # Compute embeddings
        log_progress("computing", "Computing face embeddings...", 85)
        
        all_embeddings = []
        for stage in stages:
            if stage["action"] != "blink":  # Skip blink frames for embeddings
                for face_img, face_row in stage["frames"]:
                    if face_img.size > 0:
                        embedding = compute_embedding(recognizer, face_img, face_row)
                        all_embeddings.append(embedding)
        
        if len(all_embeddings) < 5:
            log_result(False, "Not enough face samples collected")
            return
        
        # Average embeddings
        avg_embedding = np.mean(all_embeddings, axis=0).tolist()
        
        log_progress("complete", "Enrollment complete!", 100)
        log_result(True, "Face enrolled successfully", {"embedding": avg_embedding})
        
    except Exception as e:
        log_result(False, f"Enrollment error: {str(e)}")

def verify_face(username, stored_embedding, challenges):
    """Verify user face with random liveness challenges using MediaPipe Tasks API"""
    try:
        log_progress("init", "Initializing camera and face detection...", 5)
        
        # Find camera
        camera_index = find_camera()
        if camera_index is None:
            log_result(False, "No camera found")
            return
        
        # Load models
        detector = load_face_detector()
        recognizer = load_face_recognizer()
        landmarker = initialize_face_landmarker()
        
        if landmarker is None:
            # Fallback mode: Check if explicitly allowed
            allow_fallback = os.environ.get('ZTNA_FACE_FALLBACK_ALLOW', '0') == '1'
            if not allow_fallback:
                log_result(False, "Face verification unavailable: MediaPipe landmarker not loaded. Set ZTNA_FACE_FALLBACK_ALLOW=1 to allow simulation mode (less secure).")
                return
            # Log warning at WARNING level so it's visible
            print("WARNING: FACE VERIFICATION USING FALLBACK/SIMULATION MODE - NOT PRODUCTION READY", file=sys.stderr, flush=True)
            log_progress("warning", "FALLBACK MODE: Face detection simulated. This is not secure for production!", 7)
        
        LEFT_EYE = [33, 160, 158, 133, 153, 144]
        RIGHT_EYE = [362, 385, 387, 263, 373, 380]
        
        # Open camera
        cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        if not cap.isOpened():
            log_result(False, "Failed to open camera")
            return
        
        log_progress("ready", "Camera ready. Verifying identity...", 10)
        
        # Initial identity verification (must match at start)
        log_progress("verify_start", "Verifying identity (look at camera)...", 15)
        
        initial_matches = 0
        initial_attempts = 0
        max_initial_attempts = 60  # 60 frames (~2 seconds at 30fps)
        
        stored_emb = np.array(stored_embedding)
        
        while initial_matches < VERIFICATION_MATCH_FRAMES and initial_attempts < max_initial_attempts:
            ret, frame = cap.read()
            if not ret:
                continue
            
            initial_attempts += 1
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w = frame.shape[:2]
            
            detector.setInputSize((w, h))
            _, faces = detector.detect(frame)
            
            display_frame = frame.copy()
            
            if faces is not None and len(faces) == 1:
                face = faces[0]
                x1, y1, w_box, h_box = face[:4].astype(int)
                
                if w_box >= MIN_FACE_SIZE and h_box >= MIN_FACE_SIZE:
                    face_roi = frame[max(0, y1):min(h, y1+h_box), max(0, x1):min(w, x1+w_box)]
                    
                    if face_roi.size > 0:
                        embedding = compute_embedding(recognizer, frame, face)
                        similarity = cosine_similarity(stored_emb, embedding)
                        
                        if similarity >= SIMILARITY_THRESHOLD:
                            initial_matches += 1
                            color = (0, 255, 0)
                            status = f"Match {initial_matches}/{VERIFICATION_MATCH_FRAMES}"
                        else:
                            color = (0, 0, 255)
                            status = f"No match (similarity: {similarity:.3f})"
                        
                        cv2.rectangle(display_frame, (x1, y1), (x1 + w_box, y1 + h_box), color, 2)
                        cv2.putText(display_frame, status, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            cv2.imshow("Face Verification", display_frame)
            if cv2.waitKey(1) & 0xFF == 27:
                cap.release()
                cv2.destroyAllWindows()
                log_result(False, "Verification cancelled")
                return
        
        if initial_matches < VERIFICATION_MATCH_FRAMES:
            cap.release()
            cv2.destroyAllWindows()
            log_result(False, "Identity verification failed - face does not match")
            return
        
        log_progress("identity_verified", "Identity verified! Now complete liveness challenges...", 25)
        
        # Liveness challenges
        for idx, challenge in enumerate(challenges):
            action = challenge["action"]
            timeout = challenge.get("timeout", 10)
            
            if action == "blink":
                log_progress("challenge_blink", "Challenge: Blink naturally", 30 + idx * 30)
                
                blink_detected = False
                blink_frames = 0
                start_time = time.time()
                
                while not blink_detected and (time.time() - start_time) < timeout:
                    ret, frame = cap.read()
                    if not ret:
                        continue
                    
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    h, w = frame.shape[:2]
                    
                    display_frame = frame.copy()
                    
                    if landmarker is not None:
                        landmarks, _ = get_landmarks_from_image(landmarker, frame)
                        has_landmarks = landmarks is not None
                    else:
                        has_landmarks = False
                        landmarks = None
                    
                    if has_landmarks and landmarks is not None:
                        # Real detection using MediaPipe Face Landmarks
                        is_blinking = detect_blink(landmarks, LEFT_EYE, RIGHT_EYE)
                    elif landmarker is None:
                        # Fallback (only with ZTNA_FACE_FALLBACK_ALLOW=1 and no landmarker): simulate blink detection
                        frame_count_blink = int((time.time() - start_time) * 10)
                        is_blinking = (frame_count_blink % 30) < 5
                    else:
                        # No face in this frame: it never counts towards a blink
                        is_blinking = False
                        blink_frames = 0
                    
                    # A blink = eyes closed for at least BLINK_MIN_CLOSED_FRAMES frames, then open again
                    if is_blinking:
                        blink_frames += 1
                    else:
                        if blink_frames >= BLINK_MIN_CLOSED_FRAMES:
                            blink_detected = True
                        blink_frames = 0
                    
                    color = (0, 255, 0) if is_blinking else (255, 255, 255)
                    cv2.putText(display_frame, f"Challenge: Blink naturally", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                    
                    cv2.imshow("Face Verification", display_frame)
                    if cv2.waitKey(1) & 0xFF == 27:
                        cap.release()
                        cv2.destroyAllWindows()
                        log_result(False, "Verification cancelled")
                        return
                
                if not blink_detected:
                    cap.release()
                    cv2.destroyAllWindows()
                    log_result(False, "Liveness check failed - blink not detected")
                    return
                
            elif action in ["turn_left", "turn_right"]:
                direction = "LEFT" if action == "turn_left" else "RIGHT"
                log_progress(f"challenge_{action}", f"Challenge: Turn head {direction}", 30 + idx * 30)
                
                yaw_range = (15, 40) if action == "turn_left" else (-40, -15)
                challenge_met = False
                start_time = time.time()
                
                while not challenge_met and (time.time() - start_time) < timeout:
                    ret, frame = cap.read()
                    if not ret:
                        continue
                    
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    h, w = frame.shape[:2]
                    
                    display_frame = frame.copy()
                    
                    if landmarker is not None:
                        landmarks, _ = get_landmarks_from_image(landmarker, frame)
                        has_landmarks = landmarks is not None
                    else:
                        has_landmarks = False
                        landmarks = None
                    
                    if has_landmarks and landmarks is not None:
                        # Real detection: Check yaw range
                        pitch, yaw = estimate_head_pose(landmarks, frame.shape)
                    elif landmarker is None:
                        # Fallback (only with ZTNA_FACE_FALLBACK_ALLOW=1 and no landmarker): simulate head turn
                        yaw = yaw_range[0] + 5 if time.time() - start_time > 2 else 0
                    else:
                        # No face in this frame: it cannot satisfy the challenge
                        yaw = 0.0
                    
                    if yaw_range[0] <= yaw <= yaw_range[1]:
                        challenge_met = True
                        color = (0, 255, 0)
                    else:
                        color = (255, 255, 255)
                        
                    cv2.putText(display_frame, f"Challenge: Turn head {direction} (Yaw: {yaw:.1f}°)", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                    
                    cv2.imshow("Face Verification", display_frame)
                    if cv2.waitKey(1) & 0xFF == 27:
                        cap.release()
                        cv2.destroyAllWindows()
                        log_result(False, "Verification cancelled")
                        return
                
                if not challenge_met:
                    cap.release()
                    cv2.destroyAllWindows()
                    log_result(False, f"Liveness check failed - head turn {direction} not detected")
                    return
        
        # Final identity verification (must still match at end)
        log_progress("verify_end", "Final identity verification...", 85)
        
        final_matches = 0
        final_attempts = 0
        
        while final_matches < VERIFICATION_MATCH_FRAMES and final_attempts < max_initial_attempts:
            ret, frame = cap.read()
            if not ret:
                continue
            
            final_attempts += 1
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w = frame.shape[:2]
            
            detector.setInputSize((w, h))
            _, faces = detector.detect(frame)
            
            display_frame = frame.copy()
            
            if faces is not None and len(faces) == 1:
                face = faces[0]
                x1, y1, w_box, h_box = face[:4].astype(int)
                
                if w_box >= MIN_FACE_SIZE and h_box >= MIN_FACE_SIZE:
                    face_roi = frame[max(0, y1):min(h, y1+h_box), max(0, x1):min(w, x1+w_box)]
                    
                    if face_roi.size > 0:
                        embedding = compute_embedding(recognizer, frame, face)
                        similarity = cosine_similarity(stored_emb, embedding)
                        
                        if similarity >= SIMILARITY_THRESHOLD:
                            final_matches += 1
                            color = (0, 255, 0)
                            status = f"Final check {final_matches}/{VERIFICATION_MATCH_FRAMES}"
                        else:
                            color = (0, 0, 255)
                            status = f"No match"
                        
                        cv2.rectangle(display_frame, (x1, y1), (x1 + w_box, y1 + h_box), color, 2)
                        cv2.putText(display_frame, status, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            cv2.imshow("Face Verification", display_frame)
            if cv2.waitKey(1) & 0xFF == 27:
                cap.release()
                cv2.destroyAllWindows()
                log_result(False, "Verification cancelled")
                return
        
        cap.release()
        cv2.destroyAllWindows()
        
        if final_matches < VERIFICATION_MATCH_FRAMES:
            log_result(False, "Identity verification failed - face swapped during verification")
            return
        
        log_progress("complete", "Verification complete!", 100)
        log_result(True, "Identity verified successfully")
        
    except Exception as e:
        log_result(False, f"Verification error: {str(e)}")

def main():
    if len(sys.argv) < 2:
        log_result(False, "Usage: face_worker.py <enroll|verify> <username> [<stored_embedding_file>] [<challenges_file>]")
        return
    
    mode = sys.argv[1]
    username = sys.argv[2]
    
    if mode == "enroll":
        enroll_face(username)
    elif mode == "verify":
        if len(sys.argv) < 4:
            log_result(False, "Missing stored embedding for verification")
            return
        
        # Read embedding and challenges from temporary files (more secure than CLI args)
        embedding_file = sys.argv[3]
        challenges_file = sys.argv[4] if len(sys.argv) > 4 else None
        
        try:
            with open(embedding_file, 'r') as f:
                stored_embedding = json.load(f)
        except Exception as e:
            log_result(False, f"Failed to read embedding file: {e}")
            return
        
        challenges = []
        if challenges_file:
            try:
                with open(challenges_file, 'r') as f:
                    challenges = json.load(f)
            except Exception as e:
                log_result(False, f"Failed to read challenges file: {e}")
                return
        
        verify_face(username, stored_embedding, challenges)
    else:
        log_result(False, f"Unknown mode: {mode}")

if __name__ == "__main__":
    main()
