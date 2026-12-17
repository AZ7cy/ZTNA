#!/usr/bin/env python3
"""
Download MediaPipe Face Landmarker model for use with MediaPipe 0.10.30+
This model enables precise facial landmark detection and liveness checks
"""
import os
import sys
from pathlib import Path
import urllib.request
import shutil

def download_face_landmarker():
    """Download the face_landmarker.task model"""
    
    model_dir = Path(__file__).parent / "models"
    model_dir.mkdir(exist_ok=True)
    
    model_path = model_dir / "face_landmarker.task"
    
    if model_path.exists():
        print(f"✓ Model already exists: {model_path}")
        return True
    
    url = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
    
    print(f"Downloading MediaPipe Face Landmarker model...")
    print(f"URL: {url}")
    print(f"Destination: {model_path}")
    print()
    
    try:
        def show_progress(block_num, block_size, total_size):
            downloaded = block_num * block_size
            percent = min(100, int(downloaded * 100 / total_size))
            bar_length = 40
            bar = '█' * int(bar_length * percent / 100) + '░' * (bar_length - int(bar_length * percent / 100))
            print(f"\r[{bar}] {percent}% ({downloaded / (1024*1024):.1f}MB / {total_size / (1024*1024):.1f}MB)", end='')
            sys.stdout.flush()
        
        urllib.request.urlretrieve(url, model_path, show_progress)
        print()  # Newline after progress bar
        print(f"✓ Model downloaded successfully")
        
        # Verify the file
        file_size = model_path.stat().st_size / (1024*1024)
        print(f"✓ File size: {file_size:.1f}MB")
        
        return True
        
    except Exception as e:
        print(f"\n✗ Failed to download model: {e}")
        # Clean up partial download
        if model_path.exists():
            model_path.unlink()
        return False

if __name__ == "__main__":
    success = download_face_landmarker()
    sys.exit(0 if success else 1)
