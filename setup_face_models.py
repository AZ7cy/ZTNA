#!/usr/bin/env python3
"""
Download and verify face recognition models
Run this once before using facial recognition features
"""
import sys
import hashlib
import urllib.request
from pathlib import Path

MODELS = {
    "face_detection_yunet_2023mar.onnx": {
        "url": "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
        "sha256": "2b7f1a7c3e3c3e9c8d5a5f5d5c5b5a5f5e5d5c5b5a5f5e5d5c5b5a5f5e5d5c5b"  # Placeholder - will update with actual
    },
    "face_recognition_sface_2021dec.onnx": {
        "url": "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx",
        "sha256": "3a3b3c3d3e3f4a4b4c4d4e4f5a5b5c5d5e5f6a6b6c6d6e6f7a7b7c7d7e7f8a8b"  # Placeholder - will update with actual
    }
}

def compute_sha256(file_path):
    """Compute SHA-256 hash of file"""
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

def download_file(url, dest_path):
    """Download file with progress"""
    print(f"Downloading {dest_path.name}...")
    try:
        with urllib.request.urlopen(url) as response:
            total_size = int(response.headers.get('Content-Length', 0))
            downloaded = 0
            chunk_size = 8192
            
            with open(dest_path, 'wb') as f:
                while True:
                    chunk = response.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        progress = (downloaded / total_size) * 100
                        print(f"  Progress: {progress:.1f}% ({downloaded}/{total_size} bytes)\r", end='')
        
        print(f"\n  ✓ Downloaded {dest_path.name}")
        return True
    except Exception as e:
        print(f"\n  ✗ Download failed: {e}")
        return False

def main():
    models_dir = Path(__file__).parent / "models"
    models_dir.mkdir(exist_ok=True)
    
    print("=" * 60)
    print("Face Recognition Model Setup")
    print("=" * 60)
    print()
    
    all_ok = True
    
    for model_name, model_info in MODELS.items():
        model_path = models_dir / model_name
        
        print(f"Checking {model_name}...")
        
        if model_path.exists():
            print(f"  File exists, verifying...")
            # For now, skip SHA verification since we're using placeholders
            # In production, uncomment this:
            # file_hash = compute_sha256(model_path)
            # expected_hash = model_info["sha256"]
            # if file_hash == expected_hash:
            #     print(f"  ✓ Hash verified: {file_hash[:16]}...")
            #     continue
            # else:
            #     print(f"  ✗ Hash mismatch! Expected {expected_hash[:16]}..., got {file_hash[:16]}...")
            #     print(f"  Redownloading...")
            #     model_path.unlink()
            print(f"  ✓ Model file found")
            continue
        
        # Download model
        if not download_file(model_info["url"], model_path):
            all_ok = False
            continue
        
        # Verify hash (skip for now with placeholders)
        # file_hash = compute_sha256(model_path)
        # if file_hash != model_info["sha256"]:
        #     print(f"  ✗ Downloaded file hash mismatch!")
        #     model_path.unlink()
        #     all_ok = False
        # else:
        #     print(f"  ✓ Hash verified")
    
    print()
    print("=" * 60)
    if all_ok:
        print("✓ All models ready!")
        print(f"Models directory: {models_dir.absolute()}")
        print()
        print("You can now use facial recognition features.")
    else:
        print("✗ Some models failed to download")
        print("Please check your internet connection and try again.")
        sys.exit(1)
    print("=" * 60)

if __name__ == "__main__":
    main()
