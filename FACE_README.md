# Facial Recognition System

## Overview

This ZTNA implementation includes real facial recognition with liveness detection as an additional authentication factor for production mode.

## Security Notice

**Important:** This system uses 2D webcam-based facial recognition with liveness checks (blink detection, head movement). While this provides meaningful protection against casual spoofing attempts, it has known limitations:

- **Can be defeated by:** High-quality video replays, 3D-printed masks, or sophisticated deepfake attacks
- **Not resistant to:** Determined attackers with time and resources
- **Alternative:** Windows Hello with IR cameras provides stronger liveness detection through depth sensing and is recommended where available

**This system is designed for:**
- Multi-factor authentication (used WITH password + MFA, not alone)
- Protection against casual unauthorized access
- Audit trail of authentication attempts
- Convenience for legitimate users

**Not designed for:**
- High-security scenarios where state-level adversaries are a threat
- Sole authentication factor
- Protection against sophisticated spoofing equipment

## Features

### Real Recognition
- **YuNet face detection** (OpenCV DNN, ONNX model)
- **SFace embeddings** for identity matching (512-dim vectors)
- **MediaPipe Face Mesh** for landmark-based liveness
- **Cosine similarity** matching (threshold: 0.363)

### Liveness Detection
- **Blink detection:** Eye aspect ratio < 0.21 for 2+ consecutive frames
- **Head movement:** Yaw-based left/right turn detection (20° threshold)
- **Random challenges:** 2 random challenges per verification (10s each)
- **Anti-swap:** Identity verified at start AND end of challenge sequence

### Storage
- **Templates only:** Only face embeddings stored, never images or video
- **Encrypted:** AES-GCM encryption using same wrapping key as TOTP secrets
- **Separate file:** `face_templates.json` in DATA_DIR, not in users.json
- **Revocable:** Manager can delete templates via "Revoke Consent" button

### Enrollment
- **Consent required:** Explicit biometric consent before enrollment
- **Multi-pose capture:** Front view, left turn, right turn, plus blink
- **5 frames per pose:** Ensures robust template from multiple angles
- **Quality checks:** Minimum face size, single face only, landmark detection
- **Live preview:** OpenCV window shows camera feed with on-screen prompts

### Verification
- **Random challenges:** Prevents replay attacks (different sequence each time)
- **Initial identity check:** 3 matching frames before challenges start
- **Liveness challenges:** 2 random challenges (blink, turn left, turn right)
- **Final identity check:** 3 matching frames after challenges complete
- **Anti-substitution:** Same person must be present throughout

### Failure Handling
- **Clear error messages:** Camera not found, face not detected, similarity too low
- **Retry support:** User can retry if verification fails
- **Alert threshold:** 3 failed attempts in 10 minutes triggers manager alert
- **Audit logging:** All enrollment and verification attempts logged

## Installation

### 1. Install Dependencies

```bash
pip install opencv-python numpy mediapipe
```

**Versions tested:**
- opencv-python==4.8.1.78
- numpy==1.24.3
- mediapipe==0.10.9

### 2. Download Face Models

```bash
cd ztna_files
python setup_face_models.py
```

This downloads:
- `face_detection_yunet_2023mar.onnx` (YuNet face detector)
- `face_recognition_sface_2021dec.onnx` (SFace face recognizer)

Models are stored in `ztna_files/models/` and verified by SHA-256 hash.

### 3. Verify Camera

Ensure you have a working webcam. The system will auto-detect camera index 0-3.

```bash
python -c "import cv2; cap = cv2.VideoCapture(0); print('Camera OK' if cap.isOpened() else 'No camera'); cap.release()"
```

## Configuration

### Environment Variables

**`ZTNA_FACE_REQUIRED`** (default: `1` in production)
- `1`: Facial recognition is mandatory (no skip button)
- `0`: Facial recognition is optional (skip button shown, but skips are logged)

**`ZTNA_FACE_SIMILARITY_THRESHOLD`** (default: `0.363`)
- Cosine similarity threshold for face matching
- SFace recommended value: 0.363
- Lower = stricter matching, higher = more lenient

**Demo mode:** Facial recognition is always skipped in DEMO mode.

## Usage

### For Employees

#### First-Time Enrollment
1. Sign in with username + password
2. Complete MFA (TOTP/Email/SMS)
3. **Facial Recognition screen appears:**
   - Read biometric consent notice
   - Check "I consent to biometric data collection"
   - Click "Start Enrollment"
4. **Follow on-screen prompts:**
   - Position face in frame
   - Look straight ahead (front view)
   - Turn head LEFT
   - Turn head RIGHT
   - Blink naturally
5. Wait for "Enrollment complete!"
6. Proceed to workspace

#### Subsequent Logins
1. Sign in with username + password
2. Complete MFA
3. **Facial Recognition verification:**
   - Camera opens automatically
   - Look at camera (identity verified at start)
   - Complete random challenges (e.g., "Turn head LEFT", "Blink")
   - Look at camera again (identity re-verified at end)
4. Wait for "Verification complete!"
5. Proceed to workspace

### For Managers

#### Enroll User Face
1. Manager Console → Users tab
2. Select user → Edit Selected
3. Scroll to Biometric Authentication section
4. If consent not given:
   - Check "User has consented to biometric data collection"
5. Click "Enroll Face Now"
6. User performs enrollment as described above

#### Revoke Face Data
1. Manager Console → Users tab
2. Select user → Edit Selected
3. Scroll to Biometric Authentication section
4. Click "Revoke Consent & Remove Face Data"
5. Confirm
6. Face template deleted, consent revoked
7. User must re-enroll on next login

## Technical Details

### Worker Process Architecture
- **Separate process:** `face_worker.py` runs independently from GUI
- **Communication:** JSON lines on stdout (progress messages + final result)
- **Isolation:** Camera crashes don't affect main GUI
- **Timeout:** Hard timeout (60s enrollment, 30s verification) prevents hangs
- **Responsive:** Main GUI remains interactive during face operations

### Face Template Format
```json
{
  "username": {
    "embedding": [0.123, -0.456, ...],  // 512-dim float array
    "enrolled_at": 1234567890.0,
    "encrypted": true
  }
}
```

### Challenge Format
```json
[
  {"action": "blink", "timeout": 10},
  {"action": "turn_left", "timeout": 10}
]
```

Possible actions: `blink`, `turn_left`, `turn_right`

### File Locations
- **Models:** `ztna_files/models/*.onnx`
- **Templates:** `{DATA_DIR}/face_templates.json` (encrypted)
- **Worker:** `ztna_files/face_worker.py`
- **Main module:** `ztna_lab/31_facial_recognition.py`

## Troubleshooting

### "No camera found"
- **Check:** Is webcam connected and not in use by another app?
- **Try:** Close other apps using camera (Teams, Zoom, etc.)
- **Verify:** Run camera test command above

### "Face not detected"
- **Lighting:** Ensure good lighting on your face
- **Distance:** Move closer or farther from camera
- **Angle:** Face the camera directly
- **Background:** Plain background works better

### "Identity verification failed"
- **Wrong person:** Ensure the enrolled user is in front of camera
- **Lighting changes:** Re-enroll if lighting is drastically different
- **Low quality:** Webcam may not be high enough resolution
- **Similarity threshold:** Adjust `ZTNA_FACE_SIMILARITY_THRESHOLD` if too strict

### "Camera window doesn't appear"
- **Check:** OpenCV installed correctly (`pip show opencv-python`)
- **Display:** Ensure DISPLAY is set (Linux) or desktop available
- **Permissions:** Camera permissions granted (Windows Privacy settings)

### "Failed to load models"
- **Re-run:** `python setup_face_models.py`
- **Check:** `ztna_files/models/` directory exists and contains .onnx files
- **Network:** Requires internet connection for first download

### Manager alert for failed attempts
If a user fails verification 3 times in 10 minutes:
- **Check logs:** Review audit log for details
- **Camera issues:** May be hardware problem, not user
- **Re-enrollment:** User may need to re-enroll with better conditions
- **Spoofing:** Legitimate security alert if attempts look suspicious

## Development

### Running Tests
```bash
cd ztna_files
python -m pytest tests/test_face_*.py -v
```

### Testing Enrollment Manually
```bash
cd ztna_files
python face_worker.py enroll testuser
```

### Testing Verification Manually
```bash
# First enroll to get embedding
python face_worker.py enroll testuser > result.json

# Extract embedding (parse JSON)
# Then verify:
python face_worker.py verify testuser '[0.1,0.2,...]' '[{"action":"blink","timeout":10}]'
```

### Adding New Liveness Challenges
Edit `face_worker.py`:
1. Add challenge type to `enroll_face()` or `verify_face()`
2. Implement detection logic (use MediaPipe landmarks)
3. Update challenge generator in `31_facial_recognition.py`

## Performance

**Enrollment:** ~20-30 seconds (4 poses + blink detection)
**Verification:** ~15-20 seconds (identity check + 2 random challenges)
**CPU Usage:** Moderate (uses OpenCV DNN, not GPU-accelerated by default)
**Memory:** ~200MB for models + MediaPipe

## Privacy & Compliance

### What is stored
- **Face embeddings:** 512-dimensional vectors (not reconstructable to images)
- **Timestamps:** Enrollment and verification times
- **Audit logs:** Attempts, successes, failures (no biometric data)

### What is NOT stored
- **Images or video:** Never saved to disk
- **Camera feed:** Only processed in memory, then discarded
- **Intermediate frames:** Discarded after embedding computation

### GDPR / Privacy Rights
- **Consent:** Explicit consent required before enrollment
- **Right to deletion:** Manager can revoke and delete via GUI
- **Data minimization:** Only embeddings stored, not raw biometric data
- **Transparency:** This README and in-app notices explain data usage

### Audit Trail
All facial recognition events are logged to the audit chain:
- Enrollment attempts (success/failure)
- Verification attempts (success/failure)
- Consent granted/revoked
- Template deletion

## Limitations

### Known Attack Vectors
1. **High-quality photo/video:** May fool 2D camera if quality is very high
2. **3D printed mask:** Can potentially bypass liveness checks
3. **Deepfake:** Sophisticated real-time deepfakes could potentially succeed
4. **Identical twins:** May be difficult to distinguish

### Mitigations in Place
- **Multi-factor:** Face is THIRD factor (after password + MFA)
- **Random challenges:** Prevents simple replay attacks
- **Anti-substitution:** Verifies identity at start AND end
- **Audit & alerts:** Failed attempts trigger manager notification

### Future Improvements
- **IR camera support:** Integrate Windows Hello for depth-based liveness
- **Challenge variety:** Add more challenge types (smile, mouth movement)
- **Passive liveness:** Texture analysis, micro-expressions
- **GPU acceleration:** Faster processing on GPU-enabled systems

## Support

For issues or questions:
1. Check troubleshooting section above
2. Review audit logs for details
3. Test camera independently
4. Check that all dependencies are installed
5. Verify model files downloaded correctly

## License

Same as main ZTNA project. Face models (YuNet, SFace) are from OpenCV Zoo and licensed under Apache 2.0.
