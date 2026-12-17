#!/usr/bin/env python3
"""
Complete MediaPipe Tasks setup for real face movement detection
Downloads model and verifies the installation
"""
import sys
import subprocess
from pathlib import Path

def check_mediapipe():
    """Check if MediaPipe Tasks API is available"""
    try:
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.vision import FaceLandmarker
        print("✓ MediaPipe Tasks API available")
        return True
    except ImportError as e:
        print(f"✗ MediaPipe Tasks API not available: {e}")
        return False

def download_model():
    """Download face_landmarker.task model"""
    print("\nDownloading MediaPipe Face Landmarker model...")
    
    result = subprocess.run(
        [sys.executable, Path(__file__).parent / "download_face_landmarker.py"],
        capture_output=False
    )
    
    return result.returncode == 0

def verify_model():
    """Verify model file integrity"""
    model_path = Path(__file__).parent / "models" / "face_landmarker.task"
    
    if not model_path.exists():
        print(f"✗ Model file not found: {model_path}")
        return False
    
    size_mb = model_path.stat().st_size / (1024 * 1024)
    print(f"✓ Model file exists: {model_path}")
    print(f"✓ File size: {size_mb:.1f}MB")
    
    # Expected size range (may vary slightly)
    if 10 < size_mb < 15:
        print("✓ File size looks correct")
        return True
    else:
        print(f"⚠ Unexpected file size (expected ~11MB, got {size_mb:.1f}MB)")
        return True  # Still allow it to proceed

def test_import():
    """Test importing and using the landmarker"""
    print("\nTesting MediaPipe Face Landmarker import...")
    
    try:
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.vision import FaceLandmarkerOptions, FaceLandmarker
        from pathlib import Path
        
        model_path = Path(__file__).parent / "models" / "face_landmarker.task"
        
        if not model_path.exists():
            print(f"✗ Model file not found: {model_path}")
            return False
        
        base_options = vision.BaseOptions(model_asset_path=str(model_path))
        options = FaceLandmarkerOptions(
            base_options=base_options,
            num_faces=1
        )
        
        landmarker = FaceLandmarker.create_from_options(options)
        print("✓ FaceLandmarker created successfully")
        return True
        
    except Exception as e:
        print(f"✗ Failed to create FaceLandmarker: {e}")
        return False

def main():
    print("=" * 60)
    print("MediaPipe Tasks Setup - Real Face Movement Detection")
    print("=" * 60)
    
    # Step 1: Check API
    print("\n[1/4] Checking MediaPipe Tasks API...")
    if not check_mediapipe():
        print("\n⚠ Install MediaPipe with:")
        print("  pip install mediapipe>=0.10.30")
        return False
    
    # Step 2: Download model
    print("\n[2/4] Downloading model...")
    if not download_model():
        print("✗ Failed to download model")
        return False
    
    # Step 3: Verify model
    print("\n[3/4] Verifying model file...")
    if not verify_model():
        print("✗ Model verification failed")
        return False
    
    # Step 4: Test import
    print("\n[4/4] Testing import and functionality...")
    if not test_import():
        print("✗ Import test failed")
        return False
    
    # Success!
    print("\n" + "=" * 60)
    print("✅ MediaPipe Tasks Setup Complete!")
    print("=" * 60)
    print("\nYou can now use real face movement detection:")
    print("  - Blink detection: Eye aspect ratio based")
    print("  - Head movement: PnP pose estimation")
    print("  - Liveness verification: Challenge-response")
    print("\nNext step:")
    print("  python ztna.py  # Start the application")
    print("\nFor details, see: MEDIAPIPE_TASKS_GUIDE.md")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
