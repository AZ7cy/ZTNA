#!/usr/bin/env python3
"""Test if mode selector will show up"""

import os
from pathlib import Path

print("Testing mode selector detection...\n")

# Simulate what the code does
base_dir = Path(__file__).parent
prod_config_path = base_dir / ".env.production"
prod_users_path = base_dir / "production_data" / "users.json"

print(f"Base directory: {base_dir}")
print(f"Looking for .env.production at: {prod_config_path}")
print(f"  Exists: {prod_config_path.exists()}")

print(f"\nLooking for users.json at: {prod_users_path}")
print(f"  Exists: {prod_users_path.exists()}")

has_production = prod_config_path.exists() and prod_users_path.exists()

print(f"\n{'='*60}")
if has_production:
    print("✅ PRODUCTION DETECTED - Mode selector WILL show")
    print("\nWhen you launch the GUI, you'll see:")
    print("  - Mode selector dialog")
    print("  - Choose between Demo and Production")
else:
    print("❌ NO PRODUCTION - Mode selector will NOT show")
    print("\nReason:")
    if not prod_config_path.exists():
        print("  ✗ .env.production not found")
        print("    Run: python setup_production.py")
    if not prod_users_path.exists():
        print("  ✗ production_data/users.json not found")
        print("    Run: python setup_production.py")
    print("\nWithout production setup, GUI goes directly to demo mode.")

print(f"{'='*60}\n")

# Check demo files too
demo_data_path = base_dir / "desktop_data_gui"
print(f"Demo data directory: {demo_data_path}")
print(f"  Exists: {demo_data_path.exists()}")

if demo_data_path.exists():
    demo_users = demo_data_path / "demo_users.json"
    print(f"  Demo users file exists: {demo_users.exists()}")
