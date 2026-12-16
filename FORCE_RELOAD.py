#!/usr/bin/env python3
"""Force reload by modifying sys.path to bypass cache"""
import sys
import os

# Remove any .pyc files first
print("Cleaning bytecode cache...")
import pathlib
for p in pathlib.Path('.').rglob('*.pyc'):
    try:
        p.unlink()
        print(f"  Deleted: {p}")
    except:
        pass

for p in pathlib.Path('.').rglob('__pycache__'):
    try:
        import shutil
        shutil.rmtree(p)
        print(f"  Deleted: {p}")
    except:
        pass

# Don't write bytecode
sys.dont_write_bytecode = True

print("\nStarting ZTNA with fresh code...")
print("="*70)

# Import and run
import ztna
sys.exit(ztna.main())
