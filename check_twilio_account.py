#!/usr/bin/env python3
"""
Check Twilio account status and capabilities.
"""

import os
import sys
from pathlib import Path

# Parse .env.production
env_file = Path(__file__).parent / ".env.production"
if env_file.exists():
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key] = value

account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
auth_token = os.environ.get('TWILIO_AUTH_TOKEN')

if not account_sid or not auth_token:
    print("❌ Twilio credentials not found in .env.production")
    sys.exit(1)

try:
    from twilio.rest import Client
    
    client = Client(account_sid, auth_token)
    account = client.api.account.fetch()
    
    print("╔════════════════════════════════════════════════════════════════╗")
    print("║           TWILIO ACCOUNT STATUS CHECK                          ║")
    print("╚════════════════════════════════════════════════════════════════╝\n")
    
    print(f"Account Name:       {account.friendly_name}")
    print(f"Account Status:     {account.status}")
    print(f"Account Type:       {account.type}")
    print(f"Account SID:        {account_sid}")
    
    # Try to get phone numbers
    try:
        phone_numbers = client.incoming_phone_numbers.list(limit=20)
        print(f"\nIncoming Phone Numbers: {len(phone_numbers)}")
        for pn in phone_numbers:
            print(f"  • {pn.phone_number}: {pn.friendly_name}")
    except Exception as e:
        print(f"\nCould not list phone numbers: {e}")
    
    # Check if this is a full account
    print("\n╔════════════════════════════════════════════════════════════════╗")
    print("║                     KEY FINDINGS                               ║")
    print("╚════════════════════════════════════════════════════════════════╝\n")
    
    if account.type == "Full":
        print("✅ FULL ACCOUNT DETECTED")
        print("   Your Twilio account is a full production account!")
        print("   • Can send SMS to ANY number (no verification needed)")
        print("   • No Trial mode restrictions")
        print("   • SMS charges apply based on volume")
        print("\n   ✅ SMS ALERTS WILL WORK IMMEDIATELY!")
        
    elif account.type == "Trial":
        print("⚠️  TRIAL ACCOUNT DETECTED")
        print("   Limited to verified numbers only")
        print("   Must add +910000000000 to Verified Caller IDs")
        print("   See 'Verified Caller IDs' in Twilio console")
        
    else:
        print(f"❓ ACCOUNT TYPE: {account.type}")
        print("   Please check Twilio console for details")
    
    print(f"\n✅ Authentication: SUCCESSFUL")
    print("   Your Twilio credentials are valid and working")
    
    # Test sending a message (dry run)
    print("\n╔════════════════════════════════════════════════════════════════╗")
    print("║                   NEXT STEPS                                   ║")
    print("╚════════════════════════════════════════════════════════════════╝\n")
    
    if account.type == "Full":
        print("✅ Your account is ready!")
        print("\n1. Update .env.production if needed:")
        print("   ZTNA_ALERT_SMS_ENABLED=1")
        print("   TWILIO_ACCOUNT_SID=<twilio-account-sid>")
        print("   TWILIO_AUTH_TOKEN=<twilio-auth-token>")
        print("   TWILIO_FROM_NUMBER=+1234567890")
        print("   ZTNA_ALERT_PHONES=+910000000000")
        print("\n2. Run test script:")
        print("   python test_production_alerts.py")
        print("\n3. SMS will be sent to +910000000000")
        
    else:
        print("Your account appears to be in Trial mode.")
        print("See Verified Caller IDs section in Twilio console:")
        print("https://www.twilio.com/console/phone-numbers/verified-callerids")
    
except ImportError:
    print("❌ twilio library not installed")
    print("   Run: pip install twilio")
    sys.exit(1)
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
