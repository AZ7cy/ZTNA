#!/usr/bin/env python3
"""
Production Setup Wizard for ZTNA Lab

This interactive wizard helps you initialize ZTNA Lab for production use:
- Creates first admin user with secure credentials
- Generates cryptographic keys for production security
- Configures production environment variables
- Sets up email/SMS notifications
- Initializes audit chain for production

Usage:
    python setup_production.py
"""

import os
import sys
import json
import base64
import secrets
import hashlib
import getpass
from pathlib import Path

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False
    print("WARNING: 'cryptography' package not found. Install with: pip install cryptography")

# ANSI colors for better terminal output
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    """Print a colored header."""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(70)}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.END}\n")

def print_section(text):
    """Print a section header."""
    print(f"\n{Colors.CYAN}{Colors.BOLD}▶ {text}{Colors.END}\n")

def print_success(text):
    """Print success message."""
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")

def print_warning(text):
    """Print warning message."""
    print(f"{Colors.YELLOW}⚠ {text}{Colors.END}")

def print_error(text):
    """Print error message."""
    print(f"{Colors.RED}✗ {text}{Colors.END}")

def print_info(text):
    """Print info message."""
    print(f"{Colors.BLUE}ℹ {text}{Colors.END}")

def ask_yes_no(prompt, default=True):
    """Ask a yes/no question."""
    suffix = " [Y/n]: " if default else " [y/N]: "
    while True:
        response = input(f"{Colors.BOLD}{prompt}{suffix}{Colors.END}").strip().lower()
        if not response:
            return default
        if response in ('y', 'yes'):
            return True
        if response in ('n', 'no'):
            return False
        print_error("Please answer 'y' or 'n'")

def ask_input(prompt, default="", required=True, validator=None):
    """Ask for text input with optional validation."""
    suffix = f" [{default}]: " if default else ": "
    while True:
        response = input(f"{Colors.BOLD}{prompt}{suffix}{Colors.END}").strip()
        if not response and default:
            response = default
        if not response and required:
            print_error("This field is required")
            continue
        if validator:
            valid, error_msg = validator(response)
            if not valid:
                print_error(error_msg)
                continue
        return response

def validate_username(username):
    """Validate username format."""
    if not username:
        return False, "Username cannot be empty"
    if not 1 <= len(username) <= 64:
        return False, "Username must be 1-64 characters"
    if not all(c.isalnum() or c in "_.@-" for c in username):
        return False, "Username can only contain letters, numbers, and _.@-"
    return True, ""

def validate_email(email):
    """Validate email format."""
    if not email:
        return False, "Email cannot be empty"
    if "@" not in email or "." not in email.split("@")[1]:
        return False, "Invalid email format"
    return True, ""

def validate_phone(phone):
    """Validate phone number format."""
    if not phone:
        return True, ""  # Phone is optional
    if not phone.startswith("+"):
        return False, "Phone must start with + and country code (e.g., +1234567890)"
    if not phone[1:].replace(" ", "").isdigit():
        return False, "Phone must contain only digits after +"
    return True, ""

def generate_password_hash(password):
    """Generate scrypt password hash (matching ZTNA's _pw_record function)."""
    salt = secrets.token_bytes(16)
    # Match ZTNA's actual parameters: N=32768 (2^15), r=8, p=1, maxmem=128MB
    # This is what ztna_lab/02_crypto_and_credentials.py uses
    try:
        key = hashlib.scrypt(password.encode(), salt=salt, n=32768, r=8, p=1, dklen=32, maxmem=128*1024*1024)
        n_value = 32768
    except ValueError as e:
        if "memory limit" in str(e).lower():
            # Fallback to even lower but still secure parameters
            print_warning("Using reduced scrypt parameters (N=16384) due to system limits")
            key = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=32, maxmem=128*1024*1024)
            n_value = 16384
        else:
            raise
    
    # Return in the format ZTNA expects (note: "hash" not "key" field)
    return {
        "kdf": "scrypt",
        "salt": salt.hex(),  # ZTNA uses hex format for salt
        "hash": key.hex(),   # ZTNA uses "hash" field, not "key", and hex format
        "n": n_value,
        "r": 8,
        "p": 1
    }

def generate_totp_secret():
    """Generate a TOTP secret."""
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")

def encrypt_totp_secret(secret, wrap_key):
    """Encrypt TOTP secret with AES-GCM."""
    if not CRYPTO_AVAILABLE:
        return secret  # Store plaintext if crypto not available
    
    nonce = secrets.token_bytes(12)
    cipher = AESGCM(bytes.fromhex(wrap_key)).encrypt(nonce, str(secret).encode(), b"ztna-totp-v1")
    return "v1:" + base64.urlsafe_b64encode(nonce + cipher).decode().rstrip("=")

def setup_first_admin():
    """Create the first admin user."""
    print_section("First Admin User Setup")
    print_info("Let's create your first administrator account.")
    
    username = ask_input("Admin username", default="admin", validator=validate_username)
    
    while True:
        password = getpass.getpass(f"{Colors.BOLD}Admin password (min 8 chars): {Colors.END}")
        if len(password) < 8:
            print_error("Password must be at least 8 characters")
            continue
        password_confirm = getpass.getpass(f"{Colors.BOLD}Confirm password: {Colors.END}")
        if password != password_confirm:
            print_error("Passwords don't match")
            continue
        break
    
    email = ask_input("Admin email", validator=validate_email)
    
    # Generate TOTP secret
    totp_secret = generate_totp_secret()
    
    print_success(f"Admin user '{username}' created")
    print_info(f"TOTP Secret: {totp_secret}")
    print_info("Save this secret! You'll need it to set up your authenticator app.")
    print_info("Use Google Authenticator, Authy, or any TOTP app.")
    
    return {
        "username": username,
        "password_hash": generate_password_hash(password),
        "email": email,
        "totp_secret": totp_secret,
        "role": "admin"
    }

def generate_production_keys():
    """Generate all required production keys."""
    print_section("Cryptographic Key Generation")
    print_info("Generating secure random keys for production...")
    
    keys = {
        "jwt_key": secrets.token_hex(32),  # 64 hex chars = 32 bytes
        "admin_key": secrets.token_hex(32),
        "session_wrap_key": secrets.token_hex(32),
        "audit_anchor_key": secrets.token_hex(32)
    }
    
    print_success("All cryptographic keys generated")
    print_warning("These keys will be saved to .env.production - keep it secure!")
    
    return keys

def configure_smtp():
    """Configure SMTP settings for email notifications."""
    print_section("Email Configuration (Optional)")
    print_info("Configure SMTP to enable email MFA and email alerts.")
    
    if not ask_yes_no("Do you want to configure email now?", default=False):
        return None
    
    print("\nCommon SMTP providers:")
    print("  Gmail:   smtp.gmail.com:587 (use app password, not regular password)")
    print("  Outlook: smtp-mail.outlook.com:587")
    print("  Office365: smtp.office365.com:587")
    
    smtp_host = ask_input("SMTP host (e.g., smtp.gmail.com)", required=False)
    if not smtp_host:
        return None
    
    smtp_port = ask_input("SMTP port", default="587")
    smtp_user = ask_input("SMTP username/email", required=False)
    smtp_pass = getpass.getpass(f"{Colors.BOLD}SMTP password: {Colors.END}")
    email_from = ask_input("From email address", default=smtp_user)
    
    # Alert emails
    alert_emails = ask_input("Manager email(s) for alerts (comma-separated)", required=False)
    
    return {
        "smtp_host": smtp_host,
        "smtp_port": smtp_port,
        "smtp_user": smtp_user,
        "smtp_pass": smtp_pass,
        "email_from": email_from,
        "alert_emails": alert_emails,
        "alert_email_enabled": "1" if alert_emails else "0"
    }

def configure_twilio():
    """Configure Twilio for SMS notifications."""
    print_section("SMS Configuration (Optional)")
    print_info("Configure Twilio to enable SMS alerts.")
    
    if not ask_yes_no("Do you want to configure SMS alerts now?", default=False):
        return None
    
    print_info("Get your Twilio credentials from: https://www.twilio.com/console")
    
    account_sid = ask_input("Twilio Account SID", required=False)
    if not account_sid:
        return None
    
    auth_token = getpass.getpass(f"{Colors.BOLD}Twilio Auth Token: {Colors.END}")
    from_number = ask_input("Twilio From Number (e.g., +1234567890)", validator=validate_phone)
    
    # Alert phones
    alert_phones = ask_input("Manager phone(s) for alerts (comma-separated, e.g., +1234567890,+9876543210)", required=False, validator=validate_phone)
    
    return {
        "account_sid": account_sid,
        "auth_token": auth_token,
        "from_number": from_number,
        "alert_phones": alert_phones,
        "alert_sms_enabled": "1" if alert_phones else "0"
    }

def configure_webhook():
    """Configure webhook for alerts."""
    print_section("Webhook Configuration (Optional)")
    print_info("Configure webhook for Slack, Teams, or Discord alerts.")
    
    if not ask_yes_no("Do you want to configure webhook alerts now?", default=False):
        return None
    
    webhook_url = ask_input("Webhook URL (Slack/Teams/Discord)", required=False)
    
    return {"webhook_url": webhook_url} if webhook_url else None

def configure_network():
    """Configure network settings."""
    print_section("Network Configuration")
    
    host = ask_input("Server bind address", default="0.0.0.0")
    port = ask_input("Server port", default="8443")
    
    print_info("\nAllowed hosts prevents host header attacks.")
    print_info("Examples: your-domain.com:8443, 192.168.1.100:8443")
    allowed_hosts = ask_input("Allowed hosts (comma-separated)", default=f"{host}:{port}")
    
    # Office/Home networks (optional)
    if ask_yes_no("Do you want to configure office network CIDRs for location-based policies?", default=False):
        print_info("Examples: 10.0.0.0/8, 192.168.1.0/24, 172.16.0.0/12")
        office_cidrs = ask_input("Office network CIDRs (comma-separated)", required=False)
        home_cidrs = ask_input("Home network CIDRs (comma-separated, optional)", required=False)
    else:
        office_cidrs = ""
        home_cidrs = ""
    
    return {
        "host": host,
        "port": port,
        "allowed_hosts": allowed_hosts,
        "office_cidrs": office_cidrs,
        "home_cidrs": home_cidrs
    }

def write_env_production(admin_user, keys, smtp, twilio, webhook, network):
    """Write .env.production file."""
    print_section("Writing Production Configuration")
    
    env_file = Path(__file__).parent / ".env.production"
    
    lines = [
        "# ZTNA Lab - Production Configuration",
        "# Generated by setup_production.py",
        "# KEEP THIS FILE SECURE - IT CONTAINS SENSITIVE KEYS",
        "",
        "# ==============================================================================",
        "# Production Mode",
        "# ==============================================================================",
        "ZTNA_DEMO=0",
        "ZTNA_DEMO_OTP=0",
        "ZTNA_DATA_DIR=production_data",
        "",
        "# ==============================================================================",
        "# Network Configuration",
        "# ==============================================================================",
        f"ZTNA_HOST={network['host']}",
        f"ZTNA_PORT={network['port']}",
        f"ZTNA_ALLOWED_HOSTS={network['allowed_hosts']}",
    ]
    
    if network['office_cidrs']:
        lines.append(f"ZTNA_OFFICE_CIDRS={network['office_cidrs']}")
    if network['home_cidrs']:
        lines.append(f"ZTNA_HOME_CIDRS={network['home_cidrs']}")
    
    lines.extend([
        "",
        "# ==============================================================================",
        "# Cryptographic Keys (KEEP SECURE!)",
        "# ==============================================================================",
        f"ZTNA_JWT_KEY={keys['jwt_key']}",
        f"ZTNA_ADMIN_KEY={keys['admin_key']}",
        f"ZTNA_SESSION_WRAP_KEY={keys['session_wrap_key']}",
        f"ZTNA_AUDIT_ANCHOR_KEY={keys['audit_anchor_key']}",
        "",
        "# ==============================================================================",
        "# External Audit Anchor",
        "# ==============================================================================",
        "# Production requires audit anchor outside mutable data directory",
        "ZTNA_AUDIT_EXTERNAL_ANCHOR_FILE=production_data/audit.monotonic",
        "",
        "# ==============================================================================",
        "# Session & Security Settings",
        "# ==============================================================================",
        "ZTNA_TOKEN_TTL=300",
        "ZTNA_SESSION_MAX=3600",
        "ZTNA_MAX_SESSIONS_PER_USER=4",
        "ZTNA_POSTURE_TTL=300",
        "",
    ])
    
    if smtp:
        lines.extend([
            "# ==============================================================================",
            "# SMTP Configuration",
            "# ==============================================================================",
            f"ZTNA_SMTP_HOST={smtp['smtp_host']}",
            f"ZTNA_SMTP_PORT={smtp['smtp_port']}",
            f"ZTNA_SMTP_USER={smtp['smtp_user']}",
            f"ZTNA_SMTP_PASS={smtp['smtp_pass']}",
            f"ZTNA_EMAIL_FROM={smtp['email_from']}",
            f"ZTNA_ALERT_EMAIL_ENABLED={smtp['alert_email_enabled']}",
            f"ZTNA_ALERT_EMAILS={smtp['alert_emails']}",
            "",
        ])
    
    if twilio:
        lines.extend([
            "# ==============================================================================",
            "# Twilio SMS Configuration",
            "# ==============================================================================",
            f"ZTNA_ALERT_SMS_ENABLED={twilio['alert_sms_enabled']}",
            f"TWILIO_ACCOUNT_SID={twilio['account_sid']}",
            f"TWILIO_AUTH_TOKEN={twilio['auth_token']}",
            f"TWILIO_FROM_NUMBER={twilio['from_number']}",
            f"ZTNA_ALERT_PHONES={twilio['alert_phones']}",
            "",
        ])
    
    if webhook:
        lines.extend([
            "# ==============================================================================",
            "# Webhook Configuration",
            "# ==============================================================================",
            f"ZTNA_ALERT_WEBHOOK={webhook['webhook_url']}",
            "",
        ])
    
    lines.extend([
        "# ==============================================================================",
        "# MFA Settings",
        "# ==============================================================================",
        "ZTNA_MFA_METHODS=totp,email,biometric",
        "ZTNA_MFA_REQUIRED_COUNT=1",
        "",
        "# ==============================================================================",
        "# Alert Detection Tuning",
        "# ==============================================================================",
        "ZTNA_MAX_TRAVEL_SPEED=800",
        "ZTNA_MULTI_DEVICE_WINDOW=300",
        "",
    ])
    
    env_file.write_text("\n".join(lines), encoding="utf-8")
    print_success(f"Configuration saved to: {env_file}")
    
    # Set file permissions to 0600 on Unix-like systems
    if os.name != 'nt':
        os.chmod(env_file, 0o600)
        print_success("File permissions set to 0600 (owner read/write only)")

def write_users_file(admin_user, keys):
    """Write users.json file with first admin."""
    print_section("Creating User Database")
    
    # Create production_data directory
    data_dir = Path(__file__).parent / "production_data"
    data_dir.mkdir(exist_ok=True)
    
    users_file = data_dir / "users.json"
    
    # Encrypt TOTP secret
    encrypted_totp = encrypt_totp_secret(admin_user["totp_secret"], keys["session_wrap_key"])
    
    users = {
        admin_user["username"]: {
            "pw": admin_user["password_hash"],
            "role": admin_user["role"],
            "totp_enc": encrypted_totp,
            "email": admin_user["email"],
            "mfa_methods": ["totp", "email"]
        }
    }
    
    users_file.write_text(json.dumps(users, indent=2), encoding="utf-8")
    print_success(f"User database created: {users_file}")
    
    # Set file permissions to 0600 on Unix-like systems
    if os.name != 'nt':
        os.chmod(users_file, 0o600)
        print_success("File permissions set to 0600 (owner read/write only)")

def create_launcher_scripts():
    """Create launcher batch files for Windows."""
    print_section("Creating Launcher Scripts")
    
    base_dir = Path(__file__).parent
    
    # Demo mode launcher
    demo_launcher = base_dir / "START_DEMO.bat"
    demo_content = """@echo off
REM ZTNA Lab - Demo Mode Launcher
echo ===============================================
echo   ZTNA Lab - Demo Mode
echo ===============================================
echo.
echo Starting ZTNA in DEMO mode with:
echo   - 20 pre-made demo users
echo   - Auto-rotating passwords (shown on launch)
echo   - Localhost-only binding (127.0.0.1:8443)
echo   - Local demo data directory
echo.

REM Load demo configuration
set ZTNA_DEMO=1
set ZTNA_DEMO_OTP=1
set ZTNA_DATA_DIR=desktop_data_gui
set ZTNA_HOST=127.0.0.1
set ZTNA_PORT=8443
set ZTNA_DEMO_ROTATE_PASSWORDS=1

REM Load notification settings if .env exists
if exist .env (
    echo Loading notification settings from .env...
    for /f "usebackq tokens=1,2 delims==" %%a in (".env") do (
        set %%a=%%b
    )
)

echo.
echo Demo credentials will be displayed in a popup after launch.
echo.
pause

python ztna.py gui
pause
"""
    demo_launcher.write_text(demo_content, encoding="utf-8")
    print_success(f"Demo launcher created: {demo_launcher}")
    
    # Production mode launcher
    prod_launcher = base_dir / "START_PRODUCTION.bat"
    prod_content = """@echo off
REM ZTNA Lab - Production Mode Launcher
echo ===============================================
echo   ZTNA Lab - Production Mode
echo ===============================================
echo.

REM Check if production config exists
if not exist .env.production (
    echo ERROR: Production configuration not found!
    echo.
    echo Please run setup_production.py first to initialize production mode:
    echo   python setup_production.py
    echo.
    pause
    exit /b 1
)

echo Loading production configuration from .env.production...
echo.

REM Load production environment variables
for /f "usebackq tokens=1,2 delims==" %%a in (".env.production") do (
    REM Skip comments and empty lines
    echo %%a | findstr /r "^#" >nul
    if errorlevel 1 (
        if not "%%a"=="" (
            set %%a=%%b
        )
    )
)

echo Production mode configured:
echo   - Real user authentication
echo   - Network-ready (bind: %ZTNA_HOST%:%ZTNA_PORT%)
echo   - Secure key management
echo   - Full audit logging
echo.
echo WARNING: Ensure firewall rules are properly configured!
echo.
pause

python ztna.py server
pause
"""
    prod_launcher.write_text(prod_content, encoding="utf-8")
    print_success(f"Production launcher created: {prod_launcher}")
    
    # GUI production launcher (for testing)
    gui_prod_launcher = base_dir / "START_PRODUCTION_GUI.bat"
    gui_prod_content = """@echo off
REM ZTNA Lab - Production Mode (GUI Test Launcher)
echo ===============================================
echo   ZTNA Lab - Production GUI Mode
echo ===============================================
echo.
echo This launcher starts the GUI in production mode.
echo Use this for testing your production configuration locally.
echo.

REM Check if production config exists
if not exist .env.production (
    echo ERROR: Production configuration not found!
    echo.
    echo Please run setup_production.py first:
    echo   python setup_production.py
    echo.
    pause
    exit /b 1
)

echo Loading production configuration...
echo.

REM Load production environment variables
for /f "usebackq tokens=1,2 delims==" %%a in (".env.production") do (
    echo %%a | findstr /r "^#" >nul
    if errorlevel 1 (
        if not "%%a"=="" (
            set %%a=%%b
        )
    )
)

REM Override for localhost GUI testing
set ZTNA_HOST=127.0.0.1

echo Starting production GUI on localhost...
echo.
pause

python ztna.py gui
pause
"""
    gui_prod_launcher.write_text(gui_prod_content, encoding="utf-8")
    print_success(f"Production GUI launcher created: {gui_prod_launcher}")

def print_next_steps(admin_user):
    """Print next steps after setup."""
    print_header("Setup Complete!")
    
    print_success("Production environment has been configured successfully!\n")
    
    print(f"{Colors.BOLD}Next Steps:{Colors.END}\n")
    
    print(f"{Colors.CYAN}1. Test Your Configuration{Colors.END}")
    print(f"   Run: {Colors.BOLD}START_PRODUCTION_GUI.bat{Colors.END}")
    print(f"   This starts the GUI with production config on localhost for testing.\n")
    
    print(f"{Colors.CYAN}2. Set Up Your Authenticator{Colors.END}")
    print(f"   Username: {Colors.BOLD}{admin_user['username']}{Colors.END}")
    print(f"   TOTP Secret: {Colors.BOLD}{admin_user['totp_secret']}{Colors.END}")
    print(f"   Email: {Colors.BOLD}{admin_user['email']}{Colors.END}")
    print(f"   Add this secret to your authenticator app (Google Authenticator, Authy, etc.)\n")
    
    print(f"{Colors.CYAN}3. Launch Production Server{Colors.END}")
    print(f"   Run: {Colors.BOLD}START_PRODUCTION.bat{Colors.END}")
    print(f"   This starts the ZTNA server in full production mode.\n")
    
    print(f"{Colors.CYAN}4. Access the System{Colors.END}")
    print(f"   Open your browser to: {Colors.BOLD}https://your-server-address:8443/{Colors.END}")
    print(f"   Login with your admin credentials\n")
    
    print(f"{Colors.YELLOW}Important Security Notes:{Colors.END}")
    print(f"   • Keep {Colors.BOLD}.env.production{Colors.END} secure - it contains sensitive keys")
    print(f"   • Back up {Colors.BOLD}.env.production{Colors.END} in a secure location")
    print(f"   • Configure your firewall to allow port 8443 (or your chosen port)")
    print(f"   • Consider using TLS certificates for production")
    print(f"   • Review {Colors.BOLD}SECURITY.md{Colors.END} for production deployment guidelines\n")
    
    print(f"{Colors.BLUE}Demo Mode is Still Available:{Colors.END}")
    print(f"   Run: {Colors.BOLD}START_DEMO.bat{Colors.END} to use demo mode with 20 test users\n")

def main():
    """Main setup wizard."""
    print_header("ZTNA Lab - Production Setup Wizard")
    
    print(f"{Colors.BOLD}Welcome to ZTNA Lab Production Setup!{Colors.END}\n")
    print("This wizard will help you configure ZTNA Lab for production use.")
    print("It will create:")
    print("  • First admin user with secure credentials")
    print("  • Production cryptographic keys")
    print("  • Production environment configuration")
    print("  • Optional email/SMS/webhook notifications")
    print("  • Launcher scripts for both demo and production modes")
    
    if not ask_yes_no("\nReady to begin?", default=True):
        print("\nSetup cancelled.")
        sys.exit(0)
    
    # Check if .env.production already exists
    env_prod_file = Path(__file__).parent / ".env.production"
    if env_prod_file.exists():
        print_warning(f"\n.env.production already exists!")
        if not ask_yes_no("Do you want to overwrite it?", default=False):
            print("\nSetup cancelled. Your existing configuration is unchanged.")
            sys.exit(0)
        print_warning("Existing configuration will be overwritten.")
    
    # Step 1: Create first admin user
    admin_user = setup_first_admin()
    
    # Step 2: Generate production keys
    keys = generate_production_keys()
    
    # Step 3: Configure SMTP (optional)
    smtp = configure_smtp()
    
    # Step 4: Configure Twilio (optional)
    twilio = configure_twilio()
    
    # Step 5: Configure webhook (optional)
    webhook = configure_webhook()
    
    # Step 6: Configure network
    network = configure_network()
    
    # Step 7: Write configuration files
    write_env_production(admin_user, keys, smtp, twilio, webhook, network)
    write_users_file(admin_user, keys)
    create_launcher_scripts()
    
    # Step 8: Show next steps
    print_next_steps(admin_user)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Setup cancelled by user.{Colors.END}")
        sys.exit(1)
    except Exception as e:
        print_error(f"\nSetup failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
