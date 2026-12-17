#!/usr/bin/env python3
"""
Helper script to understand and configure Twilio phone verification.
Provides instructions for Trial vs Production accounts.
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
alert_phones = os.environ.get('ZTNA_ALERT_PHONES')

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                     TWILIO SMS CONFIGURATION GUIDE                         ║
║              For ZTNA Production Security Alerts                            ║
╚════════════════════════════════════════════════════════════════════════════╝

Your Twilio Credentials:
  Account SID:  {}
  Auth Token:   {}***
  From Number:  {}
  Alert To:     {}

ISSUE: Twilio TRIAL ACCOUNT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Trial accounts can ONLY send SMS to:
  ✅ Verified phone numbers
  ❌ Unverified numbers (even with valid credentials)

Your alert number (+910000000000) needs to be added to Verified Caller IDs.

QUICK FIX (5 minutes)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Option 1: VERIFY PHONE NUMBER IN TWILIO CONSOLE (Recommended)

  1. Open: https://www.twilio.com/console/
  2. Navigate to: Phone Numbers → Verified Caller IDs
  3. Click: Add a Caller ID
  4. Enter: +910000000000
  5. Twilio will send you a verification code via SMS
  6. Confirm the code back in the console
  7. Restart ZTNA - SMS alerts will now work!

  Time: ~2 minutes
  Cost: FREE
  After: Can send SMS to this number


Option 2: UPGRADE TWILIO ACCOUNT TO PRODUCTION

  1. Open: https://www.twilio.com/console/account/settings
  2. Scroll to bottom: "Account Status" section
  3. Click: Upgrade Account
  4. Complete payment setup
  5. No phone verification needed after upgrade
  6. Can send SMS to ANY number

  Time: ~10 minutes
  Cost: Depends on SMS volume (~$0.0075 per SMS typically)
  After: Full SMS capabilities


TRIAL ACCOUNT DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✓ Free tier with $15 credit
✓ Can add verified numbers
✓ Limited to verified recipients
✗ Cannot send to arbitrary numbers
✗ Trial account header in SMS messages

ONCE CONFIGURED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

After verifying your phone number, test SMS with:

  python test_production_alerts.py

This will send a real SMS to: {}

ALERT TYPES YOU'LL RECEIVE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✓ User login notifications
✓ Failed login alerts
✓ Out-of-hours access
✓ Geographic anomalies
✓ MFA verification step-ups
✓ Device posture violations
✓ Access exception requests
✓ Manager approval actions

Questions?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Twilio Documentation: https://www.twilio.com/docs/sms
Trial Account Docs: https://www.twilio.com/docs/sms/quickstart
Verification Guide: https://www.twilio.com/docs/sms/tutorials/verify-phone-number

""".format(
    account_sid[:8] + "..." + account_sid[-4:],
    "***" * 10,
    from_number,
    alert_phones,
    alert_phones
))

# Try to connect and show account status
try:
    from twilio.rest import Client
    client = Client(account_sid, auth_token)
    account = client.api.account.fetch()
    
    print("\nACCOUNT STATUS")
    print("━" * 80)
    print(f"Name:        {account.friendly_name}")
    print(f"Status:      {account.status}")
    print(f"Type:        {account.type}")
    print(f"Balance:     ${abs(float(account.balance)):.2f}")
    
    # Try to get verified caller IDs
    try:
        verified = client.api.accounts(account_sid).outgoing_caller_ids.list()
        print(f"Verified Numbers: {len(verified)}")
        for caller in verified:
            print(f"  • {caller.phone_number}: {caller.friendly_name}")
    except:
        pass
        
except ImportError:
    print("\n⚠️  twilio library not installed")
    print("   Run: pip install twilio")
except Exception as e:
    print(f"\n❌ Could not connect to Twilio: {e}")
