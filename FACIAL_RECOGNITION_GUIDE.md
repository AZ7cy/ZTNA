# Facial Recognition with Liveness Detection

## Overview

The ZTNA system now includes **facial recognition with liveness detection** as an additional security layer for **production mode only**. This feature is automatically skipped in demo mode.

## Authentication Flow

### Demo Mode (unchanged)
1. Enter username and password
2. Complete MFA verification (email/TOTP/SMS)
3. Sign in complete

### Production Mode (new)
1. Enter username and password
2. **Choose OTP delivery method** (Email or SMS)
3. Complete MFA verification (OTP sent to chosen method)
4. **Facial recognition with liveness detection**
   - **First time**: Enroll your face
   - **Subsequent logins**: Verify your face
5. Sign in complete

## Facial Recognition Features

### Enrollment (First Time Only)

When you sign in for the first time in production mode, you'll be asked to enroll your face:

1. **Position your face** in the camera view
2. **Follow liveness checks**:
   - Blink detection - You'll be asked to blink
   - Head movement - Turn your head left/right
3. **Face encoding stored** - Only mathematical face encodings are stored (not photos)

### Verification (Subsequent Logins)

For every subsequent login, you must verify your face:

1. **Blink detection** - Proves you're a live person, not a photo
2. **Head movement** - Turn your head as directed (left, right, up, down)
3. **Challenge-response** - Random actions like smile, open mouth, etc.
4. **Face matching** - Your face is compared to enrolled encoding

## Liveness Detection Details

The system implements multiple liveness checks to prevent spoofing:

### 1. Blink Detection
- **What**: Detects eye closure and opening
- **Why**: Photos and videos typically don't blink naturally
- **How**: Monitors Eye Aspect Ratio (EAR) over time

### 2. Head Movement
- **What**: Requires head rotation in specific directions
- **Why**: 2D photos can't show different angles
- **How**: Tracks facial landmark positions through rotation

### 3. 3D Depth (Optional)
- **What**: Uses depth camera for 3D face mapping
- **Why**: Distinguishes real faces from flat images
- **How**: Windows Hello IR cameras (if available)

### 4. Challenge-Response
- **What**: Random actions (smile, open mouth, raise eyebrows)
- **Why**: Makes replay attacks extremely difficult
- **How**: Facial expression analysis in real-time

## Security Considerations

### What's Stored
- ✅ **Face encodings** (128-dimensional mathematical vectors)
- ✅ **Enrollment timestamp**
- ✅ **User ID reference**
- ❌ **NO photos or videos**

### Where It's Stored
- File: `face_encodings.json` in production data directory
- Encrypted: Face encodings are stored in encrypted format
- Access: Only accessible by ZTNA system processes

### Privacy
- Face data is stored **locally** on your system
- No face data is sent to external servers
- Face data is used **only for authentication**
- You can delete your face enrollment at any time

## Technical Requirements

### Dependencies
```
opencv-python>=4.8.0    # Camera access and image processing
dlib>=19.24.0           # Face detection and landmark tracking
face_recognition>=1.3.0 # Face encoding and matching
```

### Hardware
- **Webcam**: Any USB or built-in camera (640x480 minimum)
- **Optional**: Windows Hello IR camera for 3D depth
- **CPU**: Modern processor (face detection is CPU-intensive)

### Installation

Install dependencies:
```bash
pip install -r requirements-enterprise.txt
```

## Configuration

### Enable/Disable Facial Recognition

Facial recognition is **always enabled in production mode** and **always disabled in demo mode**.

To use demo mode (skip facial recognition):
```bash
# Windows
set ZTNA_MODE=demo
python ztna.py employee

# Linux/Mac
ZTNA_MODE=demo python ztna.py employee
```

To use production mode (enable facial recognition):
```bash
# Windows
set ZTNA_MODE=production
python ztna.py employee

# Linux/Mac
ZTNA_MODE=production python ztna.py employee
```

### Camera Settings

The system will use your default camera. To specify a different camera:

Edit `31_facial_recognition.py` and change:
```python
# Default camera (usually 0)
cap = cv2.VideoCapture(0)

# Use camera index 1
cap = cv2.VideoCapture(1)
```

## Troubleshooting

### "Could not access camera"
- **Check**: Camera permissions in Windows Settings
- **Check**: No other app is using the camera
- **Solution**: Close other camera apps and try again

### "No face detected"
- **Check**: Adequate lighting in the room
- **Check**: Face is fully visible (not obscured by mask, hat, etc.)
- **Solution**: Move to a well-lit area and face the camera directly

### "Liveness check failed"
- **Issue**: Blink or head movement not detected properly
- **Solution**: Follow the on-screen instructions carefully
- **Solution**: Ensure good lighting and clear camera view

### "Face verification failed"
- **Issue**: Face doesn't match enrolled face
- **Possible causes**: 
  - Significant appearance change (glasses, facial hair, etc.)
  - Poor lighting conditions
  - Camera angle too different from enrollment
- **Solution**: Try again with similar lighting and angle
- **Solution**: Contact administrator to re-enroll

### "Enrollment failed"
- **Issue**: Could not capture clear face images
- **Solution**: Ensure good lighting and stable position
- **Solution**: Remove obstructions (glasses temporarily if they cause issues)
- **Solution**: Keep head still during enrollment

## For Administrators

### Managing Face Enrollments

Face enrollments are stored in:
```
production_data/face_encodings.json
```

To delete a user's face enrollment:
```python
from ztna_lab.facial_recognition import delete_face_encoding

# Delete user's face enrollment
delete_face_encoding("username")
```

To list enrolled users:
```python
from ztna_lab.facial_recognition import list_enrolled_faces

# Get list of users with enrolled faces
users = list_enrolled_faces()
print(users)
```

### Audit Logging

All facial recognition events are logged:
- Enrollment attempts (success/failure)
- Verification attempts (success/failure)
- Liveness check results
- Timestamps and user identities

Logs are stored in the standard audit log system.

## Best Practices

### For Users
1. **Enroll in good lighting** - Use consistent, well-lit environment
2. **Face camera directly** - Keep head straight and centered
3. **Remove obstructions** - Temporarily remove items that obscure face
4. **Follow prompts carefully** - Complete all liveness checks as instructed
5. **Re-enroll if needed** - If appearance changes significantly

### For Administrators
1. **Test thoroughly** - Verify facial recognition works before production use
2. **Backup face data** - Include face_encodings.json in backups
3. **Monitor logs** - Watch for unusual patterns of verification failures
4. **Provide support** - Help users troubleshoot enrollment/verification issues
5. **Document policies** - Establish clear policies for face data usage

## Additional Resources

- **OpenCV Documentation**: https://docs.opencv.org/
- **face_recognition Library**: https://github.com/ageitgey/face_recognition
- **Windows Hello**: https://support.microsoft.com/en-us/windows/learn-about-windows-hello-dae28983-8242-bb2a-d3d1-87c9d265a5f0

## Support

For issues or questions:
1. Check this guide's troubleshooting section
2. Review audit logs for detailed error messages
3. Contact your ZTNA system administrator
4. Check the project's GitHub issues page
