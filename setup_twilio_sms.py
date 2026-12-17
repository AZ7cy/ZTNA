#!/usr/bin/env python3
"""
Setup Twilio SMS for ZTNA alerts on Trial account.

For Trial accounts:
1. You get a temporary "Magic Numbers" capability
2. Or you must use a Twilio-provided test number
3. Or verify your personal phone number as a destination

This script helps configure SMS delivery.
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
from_number = os.environ.get('TWILIO_FROM_NUMBER')
alert_phone = os.environ.get('ZTNA_ALERT_PHONES')

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║              TWILIO SMS SETUP FOR ZTNA ALERTS (TRIAL ACCOUNT)              ║
╚════════════════════════════════════════════════════════════════════════════╝

Your Twilio Account:
  SID:        {}
  Status:     Trial
  From:       {}
  Alert To:   {}

ISSUE: Trial Account Restrictions
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Trial accounts can ONLY send SMS to verified numbers.
Options to enable SMS alerts:

OPTION 1: Upgrade Account (Recommended for Production)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  1. Go to: https://www.twilio.com/console/account/settings
  2. Scroll to: "Account Status" section
  3. Click: "Upgrade Account"
  4. Add payment method
  5. Confirm upgrade
  
  Time:   ~10 minutes
  Cost:   SMS only (~$0.0075 per message)
  Result: Can send to ANY number, no restrictions
  
  ✅ RECOMMENDED for production ZTNA deployment

OPTION 2: Verify Your Phone (Quick Test)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  This allows RECEIVING SMS only (for testing).
  
  Steps:
  1. Go to: https://www.twilio.com/console/
  2. Bottom left: Click your Account SID
  3. Look for: "Verified Caller IDs" or similar
  4. OR go directly: https://www.twilio.com/console/validate
  5. Add your phone: +910000000000
  6. Confirm the SMS code
  7. Now YOU can be a destination
  
  Time:   ~2 minutes
  Cost:   FREE
  Result: Can receive SMS for testing only

OPTION 3: Use Twilio Test Credentials (In-App Only)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Test SMS delivery without sending real messages:
  
  1. Use special test number: +1555xxxx
  2. Messages logged but not sent
  3. Good for testing ZTNA integration
  4. Update config to use test number
  
  Time:   <1 minute
  Cost:   FREE (no SMS charges)
  Result: Can test flow, but won't receive real SMS

RECOMMENDATION FOR YOUR SETUP
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

For production ZTNA deployment, we recommend:

1. BEST: Upgrade your Twilio account to Full
   • No restrictions
   • Send to any number
   • Proper for production
   
2. QUICK: Verify your phone as receiver
   • Test SMS delivery
   • Can upgrade later
   • 2 minutes to set up

Which option works best for you?

TESTING OPTION (Test without real SMS)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You can test ZTNA alerts without real SMS:

1. We'll send test messages to Twilio's test number
2. Messages get logged (not delivered)
3. You can verify integration works
4. Later upgrade account for real SMS

This is good to verify your setup is correct before paying.

HOW TO PROCEED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Option A: UPGRADE ACCOUNT (Best for Production)
  1. Go to: https://www.twilio.com/console/account/settings
  2. Click: "Upgrade Account"
  3. Add credit card
  4. SMS will work immediately to any number
  5. Run: python test_production_alerts.py

Option B: VERIFY PHONE (Quick Test)
  1. Go to: https://www.twilio.com/console/validate
  2. Add: +910000000000
  3. Confirm SMS code
  4. Run: python test_production_alerts.py

Option C: TEST MODE (Free, No Real SMS)
  1. Already set up - run:
     python test_production_alerts.py --test-mode
  2. Verifies integration without SMS charges

WHICH OPTION DO YOU PREFER?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

For now, your email alerts ARE fully configured!
  ✅ Gmail SMTP working
  ✅ Just need app password (5 min)
  
SMS is optional - email is enough for security alerts.

If you want SMS:
  → BEST: Upgrade account (10 min, production-ready)
  → QUICK: Verify phone (2 min, testing)
  → FREE: Test mode (now, no SMS)

Questions?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Twilio Trial docs: https://www.twilio.com/docs/sms/quickstart
Account upgrade: https://www.twilio.com/console/account/settings

""".format(account_sid[:8] + "..." + account_sid[-4:], from_number, alert_phone))

# Check if Twilio is available
try:
    from twilio.rest import Client
    client = Client(account_sid, auth_token)
    
    # Try to get account info
    account = client.api.account.fetch()
    print(f"\n✅ Twilio connection successful")
    print(f"   Account: {account.friendly_name}")
    print(f"   Status: {account.status}")
    print(f"   Type: {account.type}")
    
except ImportError:
    print("\n❌ twilio library not installed")
    print("   Run: pip install twilio")
except Exception as e:
    print(f"\n❌ Error connecting to Twilio: {e}")
