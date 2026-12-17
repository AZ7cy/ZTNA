#!/usr/bin/env python3
"""Regenerate TOTP secret for production user after exposure"""
import json
import secrets
import base64
from pathlib import Path

def generate_totp_secret():
    """Generate a new TOTP secret."""
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")

def encrypt_totp_with_fernet(secret):
    """Encrypt TOTP secret using the same method as ZTNA."""
    try:
        from cryptography.fernet import Fernet
        import os
        
        # Load session wrap key from .env.production
        wrap_key = None
        env_file = Path(".env.production")
        if env_file.exists():
            with open(env_file, "r") as f:
                for line in f:
                    if line.startswith("ZTNA_SESSION_WRAP_KEY="):
                        wrap_key = line.split("=", 1)[1].strip()
                        break
        
        if not wrap_key:
            print("❌ ERROR: ZTNA_SESSION_WRAP_KEY not found in .env.production")
            return None
        
        # Use Fernet encryption
        f = Fernet(wrap_key.encode() if len(wrap_key) == 44 else base64.urlsafe_b64encode(bytes.fromhex(wrap_key)))
        encrypted = f.encrypt(secret.encode())
        return "v1:" + base64.urlsafe_b64encode(encrypted).decode().rstrip("=")
        
    except ImportError:
        print("❌ ERROR: cryptography package not installed")
        print("   Install with: pip install cryptography")
        return None
    except Exception as e:
        print(f"❌ ERROR: Failed to encrypt TOTP: {e}")
        return None

def main():
    users_file = Path("production_data/users.json")
    
    if not users_file.exists():
        print("❌ ERROR: production_data/users.json not found!")
        print("   Make sure you're in the ZTNA directory")
        return 1
    
    print("=" * 70)
    print("REGENERATE PRODUCTION TOTP SECRET")
    print("=" * 70)
    print()
    print("⚠️  WARNING: Your TOTP secret was exposed in Git commit 3dba3b7")
    print("   This script will generate a NEW secret and update your account.")
    print()
    print("   After running this, you MUST:")
    print("   1. Remove the old secret from your authenticator app")
    print("   2. Add the NEW secret shown below")
    print("=" * 70)
    print()
    
    response = input("Continue? (yes/no): ").strip().lower()
    if response not in ('yes', 'y'):
        print("Aborted.")
        return 0
    
    # Load users
    with open(users_file, "r", encoding="utf-8") as f:
        users = json.load(f)
    
    import sys
    username = (sys.argv[1] if len(sys.argv) > 1 else input("Username to regenerate the TOTP secret for: ")).strip()
    if username not in users:
        print(f"❌ ERROR: User '{username}' not found!")
        return 1
    
    # Generate new TOTP secret
    new_totp_secret = generate_totp_secret()
    
    # Encrypt it
    encrypted_totp = encrypt_totp_with_fernet(new_totp_secret)
    if not encrypted_totp:
        return 1
    
    # Update user
    users[username]["totp_enc"] = encrypted_totp
    
    # Save
    with open(users_file, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)
    
    print()
    print("=" * 70)
    print("✅ SUCCESS - TOTP SECRET REGENERATED")
    print("=" * 70)
    print()
    print(f"Username: {username}")
    print(f"NEW TOTP Secret: {new_totp_secret}")
    print()
    print("🔒 IMPORTANT: Save this secret securely!")
    print()
    print("📱 Setup Instructions:")
    print("   1. Open your authenticator app (Google Authenticator, Authy, etc.)")
    print("   2. REMOVE the old ZTNA entry")
    print("   3. Add new entry:")
    print(f"      - Account: ZTNA Production - {username}")
    print(f"      - Secret: {new_totp_secret}")
    print("   4. Save in authenticator app")
    print()
    print("✅ You can now login to production with the new TOTP code")
    print("=" * 70)
    
    return 0

if __name__ == "__main__":
    exit(main())
