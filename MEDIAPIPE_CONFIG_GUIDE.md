# MediaPipe Face Recognition - Configuration Guide

## Overview

The MediaPipe face recognition system is now **fully configurable via environment variables**. All sensitive thresholds, timeouts, and model paths are externalized to `.env.mediapipe` file.

This allows:
- **Code sharing**: Push clean code to git without credentials
- **Environment-specific configuration**: Different settings for dev/staging/production
- **Easy tuning**: Adjust thresholds without code changes
- **Security**: Sensitive data stays out of version control

---

## Setup

### Step 1: Copy Configuration Template

```bash
cd ztna_files
cp .env.mediapipe.example .env.mediapipe
```

### Step 2: Configure Your Settings

Edit `.env.mediapipe` with your specific values:

```bash
nano .env.mediapipe
# or
code .env.mediapipe
```

### Step 3: Ensure `.env.mediapipe` is Gitignored

Already handled - `.env.mediapipe` is in `.gitignore`:

```
.env.mediapipe
```

---

## Configuration Options

### Face Matching Threshold

```
MEDIAPIPE_SIMILARITY_THRESHOLD=0.363
```

**What it does**: Controls how strict face matching is
- **0.3**: Very strict (might reject valid users)
- **0.363**: Recommended (default SFace threshold)
- **0.4**: Lenient (might accept imposters)

**When to adjust**:
- Getting false rejections? Lower the value (e.g., 0.35)
- Getting false acceptances? Raise the value (e.g., 0.37)

### Blink Detection Sensitivity

```
MEDIAPIPE_EYE_AR_THRESHOLD=0.21
```

**What it does**: How sensitive is blink detection
- **0.15**: Very sensitive (detects smallest eye movements)
- **0.21**: Recommended (balanced)
- **0.30**: Very lenient (requires obvious blinks)

**When to adjust**:
- Users wearing glasses? Raise to 0.25
- Low-light conditions? Lower to 0.18
- Testing/demo mode? Use 0.25

### Head Movement Detection

```
MEDIAPIPE_HEAD_YAW_THRESHOLD=20
```

**What it does**: Minimum head rotation angle required
- **15**: Strict (requires larger head turns)
- **20**: Recommended (balanced)
- **25**: Lenient (accepts smaller movements)

**When to adjust**:
- Users struggling to turn head? Raise to 25
- More security needed? Lower to 15
- Mounted camera limiting angle? Adjust accordingly

### Minimum Face Size

```
MEDIAPIPE_MIN_FACE_SIZE=100
```

**What it does**: Minimum face size in pixels
- **50**: Very lenient (detects faces far from camera)
- **100**: Recommended (balanced)
- **200**: Strict (requires close face)

**When to adjust**:
- Weak cameras? Lower to 80
- Security-critical? Raise to 150
- Testing in-person? Use 100

---

## Enrollment Configuration

### Frames Per Stage

```
MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE=5
```

Collect 5 frames per stage (front, left, right, blink):
- **Lower (3-4)**: Faster enrollment, less secure
- **5**: Recommended balance
- **Higher (8-10)**: More secure, slower enrollment

### Stage Timeout

```
MEDIAPIPE_ENROLLMENT_STAGE_TIMEOUT=20
```

Maximum time per stage (front, left, right, blink):
- **15**: Strict (users must move quickly)
- **20**: Recommended
- **30**: Lenient (users can take their time)

### Total Enrollment Timeout

```
MEDIAPIPE_ENROLLMENT_TOTAL_TIMEOUT=90
```

Total time to complete entire enrollment:
- **60**: Strict (5 minutes)
- **90**: Recommended (1.5 minutes)
- **120**: Lenient (2 minutes)

---

## Verification Configuration

### Matching Frames Required

```
MEDIAPIPE_VERIFICATION_MATCH_FRAMES=3
```

How many frames must match for successful verification:
- **1**: Very lenient (single frame match)
- **3**: Recommended (3 consecutive frames)
- **5**: Strict (5 consecutive frames)

**Security note**: Higher values prevent spoofing

### Verification Timeout

```
MEDIAPIPE_VERIFICATION_TOTAL_TIMEOUT=60
```

Total time for complete verification flow:
- **30**: Strict
- **60**: Recommended
- **90**: Lenient

---

## Liveness Challenge Configuration

### Enable/Disable Challenges

```
MEDIAPIPE_CHALLENGE_BLINK_ENABLED=1
MEDIAPIPE_CHALLENGE_TURN_LEFT_ENABLED=1
MEDIAPIPE_CHALLENGE_TURN_RIGHT_ENABLED=1
```

Set to `1` to enable, `0` to disable individual challenges.

### Challenge Timeouts

```
MEDIAPIPE_CHALLENGE_BLINK_TIMEOUT=10
MEDIAPIPE_CHALLENGE_TURN_TIMEOUT=10
```

Time allowed for each challenge (seconds):
- **5**: Strict
- **10**: Recommended
- **15**: Lenient

---

## Model Configuration

### Model Paths

```
MEDIAPIPE_MODEL_FACE_DETECTION=models/face_detection_yunet_2023mar.onnx
MEDIAPIPE_MODEL_FACE_RECOGNITION=models/face_recognition_sface_2021dec.onnx
MEDIAPIPE_MODEL_FACE_LANDMARKER=models/face_landmarker.task
```

**When to change**:
- Custom model locations
- Different model versions
- Alternative model formats

---

## Debug Settings

### Debug Logging

```
MEDIAPIPE_DEBUG_LOGGING=0
```

Set to `1` to enable detailed logging:
- Face detection confidence scores
- Landmark detection details
- Processing times
- Fallback activations

### Log Level

```
MEDIAPIPE_LOG_LEVEL=INFO
```

Options: `DEBUG`, `INFO`, `WARNING`, `ERROR`

---

## Security Settings

### Strict Enrollment

```
MEDIAPIPE_STRICT_ENROLLMENT=1
```

If `1`: All 4 poses required (front, left, right, blink)
If `0`: Can skip stages if model unavailable

### Strict Verification

```
MEDIAPIPE_STRICT_VERIFICATION=1
```

If `1`: All liveness challenges must pass
If `0`: Can skip challenges if model unavailable

### Fallback Allowed

```
MEDIAPIPE_ALLOW_FALLBACK=1
```

If `1`: System falls back to simplified detection without model
If `0`: System fails if model unavailable (requires MediaPipe installation)

---

## Production Configuration Examples

### Example 1: Tight Security

```env
MEDIAPIPE_SIMILARITY_THRESHOLD=0.37
MEDIAPIPE_EYE_AR_THRESHOLD=0.20
MEDIAPIPE_MIN_FACE_SIZE=120
MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE=8
MEDIAPIPE_VERIFICATION_MATCH_FRAMES=5
MEDIAPIPE_STRICT_ENROLLMENT=1
MEDIAPIPE_STRICT_VERIFICATION=1
```

### Example 2: Balanced (Recommended)

```env
MEDIAPIPE_SIMILARITY_THRESHOLD=0.363
MEDIAPIPE_EYE_AR_THRESHOLD=0.21
MEDIAPIPE_MIN_FACE_SIZE=100
MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE=5
MEDIAPIPE_VERIFICATION_MATCH_FRAMES=3
MEDIAPIPE_STRICT_ENROLLMENT=1
MEDIAPIPE_STRICT_VERIFICATION=1
```

### Example 3: User-Friendly

```env
MEDIAPIPE_SIMILARITY_THRESHOLD=0.35
MEDIAPIPE_EYE_AR_THRESHOLD=0.23
MEDIAPIPE_MIN_FACE_SIZE=80
MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE=3
MEDIAPIPE_VERIFICATION_MATCH_FRAMES=2
MEDIAPIPE_ENROLLMENT_STAGE_TIMEOUT=30
MEDIAPIPE_CHALLENGE_BLINK_TIMEOUT=15
```

### Example 4: Demo/Testing

```env
MEDIAPIPE_SIMILARITY_THRESHOLD=0.33
MEDIAPIPE_DEBUG_LOGGING=1
MEDIAPIPE_ALLOW_FALLBACK=1
MEDIAPIPE_DEMO_MODE=1
```

---

## Tuning Guide

### Users Having Trouble Enrolling

1. Lower `MEDIAPIPE_MIN_FACE_SIZE` (e.g., 80)
2. Increase `MEDIAPIPE_ENROLLMENT_STAGE_TIMEOUT` (e.g., 30)
3. Lower `MEDIAPIPE_ENROLLMENT_FRAMES_PER_POSE` (e.g., 3)
4. Enable `MEDIAPIPE_DEBUG_LOGGING` to see issues

### Users Being Rejected During Verification

1. Lower `MEDIAPIPE_SIMILARITY_THRESHOLD` (e.g., 0.35)
2. Lower `MEDIAPIPE_VERIFICATION_MATCH_FRAMES` (e.g., 2)
3. Increase `MEDIAPIPE_VERIFICATION_TOTAL_TIMEOUT` (e.g., 90)
4. Enable `MEDIAPIPE_DEBUG_LOGGING` to see similarity scores

### Blink Detection Not Working

1. Lower `MEDIAPIPE_EYE_AR_THRESHOLD` (e.g., 0.18)
2. Ensure good lighting
3. Have users remove glasses/sunglasses
4. Enable `MEDIAPIPE_DEBUG_LOGGING`

### Head Movement Detection Not Working

1. Lower `MEDIAPIPE_HEAD_YAW_THRESHOLD` (e.g., 15)
2. Ensure face is centered in frame
3. Verify camera is level
4. Enable `MEDIAPIPE_DEBUG_LOGGING`

---

## Git Workflow

### For Developers

1. Push clean code to git:
   ```bash
   git add face_worker.py download_face_landmarker.py setup_mediapipe_tasks.py
   git commit -m "Add configurable MediaPipe face recognition"
   git push
   ```

2. Create `.env.mediapipe` for local testing:
   ```bash
   cp .env.mediapipe.example .env.mediapipe
   # Edit with your settings
   ```

3. Never commit `.env.mediapipe`:
   ```bash
   git status
   # Should show .env.mediapipe is NOT staged
   ```

### For Operations/Deployment

1. Clone repository:
   ```bash
   git clone <repo>
   cd ztna_files
   ```

2. Create environment-specific configuration:
   ```bash
   cp .env.mediapipe.example .env.mediapipe.production
   cp .env.mediapipe.example .env.mediapipe.staging
   cp .env.mediapipe.example .env.mediapipe.dev
   ```

3. Configure each environment:
   ```bash
   # Different thresholds for each environment
   nano .env.mediapipe.production  # Tight security
   nano .env.mediapipe.staging     # Balanced
   nano .env.mediapipe.dev         # Lenient
   ```

4. Use environment-specific file when deploying:
   ```bash
   # In production
   cp .env.mediapipe.production .env.mediapipe
   python ztna.py
   ```

---

## Security Best Practices

1. **Never commit `.env.mediapipe`**
   - Already in `.gitignore`
   - Verify: `git status | grep .env.mediapipe` (should be empty)

2. **Use different thresholds per environment**
   - Dev: Lenient for testing
   - Staging: Balanced for QA
   - Production: Strict for security

3. **Rotate thresholds periodically**
   - Monitor rejection rates
   - Adjust based on real-world data
   - Document changes

4. **Enable debug logging temporarily**
   - Understand why users are rejected
   - Collect metrics
   - Disable before production

5. **Backup your `.env.mediapipe`**
   - Store in secure location
   - Version control outside git
   - Recovery plan in case of loss

---

## Verification

### Verify Configuration is Loaded

Add this to your code for testing:

```python
import os
from dotenv import load_dotenv

load_dotenv('.env.mediapipe')

print("SIMILARITY_THRESHOLD:", os.getenv('MEDIAPIPE_SIMILARITY_THRESHOLD'))
print("EYE_AR_THRESHOLD:", os.getenv('MEDIAPIPE_EYE_AR_THRESHOLD'))
# etc.
```

### Test Configuration

```bash
python -c "
import os
from dotenv import load_dotenv

load_dotenv('.env.mediapipe')

config = {
    'SIMILARITY_THRESHOLD': float(os.getenv('MEDIAPIPE_SIMILARITY_THRESHOLD', '0.363')),
    'EYE_AR_THRESHOLD': float(os.getenv('MEDIAPIPE_EYE_AR_THRESHOLD', '0.21')),
    'MIN_FACE_SIZE': int(os.getenv('MEDIAPIPE_MIN_FACE_SIZE', '100')),
}

for key, value in config.items():
    print(f'{key}: {value}')
"
```

---

## Troubleshooting

### ".env.mediapipe not found"

This is OK - the code has defaults. To use custom values:

```bash
cp .env.mediapipe.example .env.mediapipe
# Edit .env.mediapipe with your values
```

### Configuration not being loaded

1. Check file exists:
   ```bash
   ls -la .env.mediapipe
   ```

2. Check format:
   ```bash
   cat .env.mediapipe | head -20
   ```

3. Verify python-dotenv is installed:
   ```bash
   pip install python-dotenv
   ```

### Variables showing default values

Likely causes:
1. `.env.mediapipe` not found (OK - using defaults)
2. Syntax error in `.env.mediapipe` (fix and retry)
3. python-dotenv not installed (install it)

---

## Support

For issues with configuration:

1. Check `.env.mediapipe.example` for all options
2. Enable `MEDIAPIPE_DEBUG_LOGGING=1` to see what's happening
3. Review troubleshooting section above
4. Check git log for recent configuration changes

---

## Summary

✅ **Configuration is now externalized**

- All thresholds in `.env.mediapipe`
- All timeouts in `.env.mediapipe`
- Model paths configurable
- Debug settings available
- Never commit sensitive data
- Easy to tune per environment

**Next step**: `cp .env.mediapipe.example .env.mediapipe` and customize!
