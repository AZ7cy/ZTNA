# Installing Facial Recognition (Optional)

## Overview

Facial recognition with liveness detection is an **optional feature** for production mode. The ZTNA system works without it, but you can install the required libraries to enable this additional security layer.

## Current Status

✅ **System is running** - Core ZTNA functionality works without facial recognition  
⚠️ **Facial recognition disabled** - Install the libraries below to enable it

## Quick Install (Recommended)

### Option 1: Install Pre-built Wheels (Easiest - Windows)

For Windows users, use pre-built wheels to avoid compilation:

```bash
# Install OpenCV (usually works directly)
pip install opencv-python

# Install face_recognition (includes dlib pre-built)
pip install face_recognition
```

### Option 2: Try Full Requirements File

```bash
pip install -r requirements-enterprise.txt
```

If this fails on `dlib`, use Option 1 above instead.

## Detailed Installation Instructions

### Windows

#### Prerequisites
- Python 3.8 or higher
- pip installed and updated

#### Steps

1. **Update pip**:
```bash
python -m pip install --upgrade pip
```

2. **Install OpenCV**:
```bash
pip install opencv-python
```

3. **Install face_recognition** (includes pre-built dlib):
```bash
pip install face_recognition
```

4. **Verify installation**:
```bash
python -c "import cv2, face_recognition; print('SUCCESS: Facial recognition libraries installed')"
```

#### Troubleshooting Windows

**Issue: "dlib failed to build"**
- **Solution 1**: Install face_recognition (which includes pre-built dlib):
  ```bash
  pip install face_recognition
  ```

- **Solution 2**: Install Visual C++ Build Tools:
  - Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/
  - Install "Desktop development with C++"
  - Restart terminal and try again

- **Solution 3**: Use Anaconda:
  ```bash
  conda install -c conda-forge dlib
  conda install -c conda-forge opencv
  pip install face_recognition
  ```

### Linux (Ubuntu/Debian)

#### Prerequisites
```bash
sudo apt-get update
sudo apt-get install -y python3-pip cmake build-essential
sudo apt-get install -y libopencv-dev python3-opencv
```

#### Installation
```bash
pip install opencv-python
pip install dlib
pip install face_recognition
```

### macOS

#### Prerequisites
```bash
brew install cmake
```

#### Installation
```bash
pip install opencv-python
pip install dlib
pip install face_recognition
```

## Verification

After installation, run:

```bash
cd ztna_files
python -c "import ztna; print('SUCCESS')"
```

You should see:
```
SUCCESS: ztna module loaded
```

**WITHOUT** the warning:
```
Facial recognition libraries not available: No module named 'cv2'
```

## What Gets Installed

### opencv-python
- **Purpose**: Camera access and image processing
- **Size**: ~50 MB
- **Used for**: Capturing video frames, image manipulation

### dlib
- **Purpose**: Face detection and facial landmark tracking
- **Size**: ~3 MB
- **Used for**: Detecting faces in images, tracking facial features

### face_recognition
- **Purpose**: Face encoding and matching
- **Size**: ~100 MB (includes models)
- **Used for**: Creating face encodings, comparing faces

**Total size**: ~150-200 MB

## Testing Facial Recognition

After installation, test the feature:

### Demo Mode (facial recognition disabled)
```bash
set ZTNA_MODE=demo
python ztna.py employee
```
- Login works without facial recognition
- "Generate Demo Code" button appears

### Production Mode (facial recognition enabled)
```bash
set ZTNA_MODE=production
python ztna.py employee
```
- Login includes facial recognition step
- First time: Face enrollment
- Subsequent: Face verification with liveness checks

## Uninstalling

To remove facial recognition support:

```bash
pip uninstall opencv-python dlib face_recognition
```

The ZTNA system will continue to work, but facial recognition will be skipped.

## Common Issues

### "Cannot access camera"
- **Windows**: Check Settings → Privacy → Camera → Allow apps to access camera
- **Linux**: Check camera permissions: `ls -l /dev/video*`
- **Solution**: Close other apps using camera (Zoom, Skype, etc.)

### "No module named 'cv2'"
- **Issue**: OpenCV not installed
- **Solution**: `pip install opencv-python`

### "No module named 'dlib'"
- **Issue**: dlib not installed or failed to build
- **Solution**: Try `pip install face_recognition` (includes pre-built dlib)

### "ImportError: DLL load failed" (Windows)
- **Issue**: Missing Visual C++ redistributables
- **Solution**: Install Visual C++ Redistributable:
  - Download: https://aka.ms/vs/17/release/vc_redist.x64.exe
  - Install and restart

### Large installation size
- **Why**: face_recognition includes pre-trained deep learning models
- **Alternative**: Not available - models are required for face detection
- **Note**: Models are downloaded once and cached

## Performance Notes

### CPU Usage
- Face detection is CPU-intensive
- **First-time enrollment**: ~30 seconds
- **Verification**: ~10-15 seconds
- **Recommendation**: Modern multi-core CPU

### Camera Requirements
- **Minimum**: 640x480 resolution
- **Recommended**: 1280x720 or higher
- **Frame rate**: 30 FPS recommended

### Lighting
- Good lighting significantly improves accuracy
- Avoid backlighting
- Face directly toward camera

## Alternative: Use Without Facial Recognition

If you can't install the libraries, the system works fine without them:

**Demo Mode**:
- Password + MFA → Sign in

**Production Mode** (without facial recognition):
- Password → OTP delivery choice → MFA verification → Sign in
- Warning shown about missing libraries
- Security still strong with MFA

## Support

### Documentation
- Main guide: `FACIAL_RECOGNITION_GUIDE.md`
- Troubleshooting: See above sections

### Installation Help
1. Check this guide first
2. Verify Python version: `python --version`
3. Try pre-built packages: `pip install face_recognition`
4. Use Anaconda if pip fails

### Library Issues
- OpenCV: https://docs.opencv.org/
- dlib: http://dlib.net/
- face_recognition: https://github.com/ageitgey/face_recognition

## Summary

✅ **Installation is optional** - System works without it  
✅ **Easy on Windows** - Use pre-built `face_recognition` package  
✅ **Quick setup** - 2-3 commands for most users  
✅ **Fallback available** - MFA still provides strong security  

Install when ready to enable facial recognition for enhanced security!
