# Production Mode Sign-In Flow

## Why Employee Portal Doesn't Open After Verification

In **Production Mode**, the sign-in flow requires **manager approval**. This is intentional and secure.

### The Flow

```
EMPLOYEE                              MANAGER
─────────────────────────────────────────────────────────────

1. Enter username & password
2. Enter device & location            
3. Complete MFA verification
   (TOTP, Email, SMS, Face)
4. Click "Complete Sign-in"
   
5. SUBMIT SIGN-IN REQUEST ──────────→ REQUEST IN QUEUE
                                      (Manager Console)
   
6. WAIT FOR APPROVAL ◄──────────────  REVIEW REQUEST
   (Waiting screen shows)             (Manager sees alert)
                                      
7. ✅ MANAGER APPROVES ──────────────→ REQUEST APPROVED
   
8. → WORKSPACE OPENS                  
   (Employee can access resources)
```

---

## For Testing in Production Mode

### Scenario 1: Employee Signs In
1. Run `START_PRODUCTION_GUI.bat`
2. Employee portal: Choose employee (e.g., Employee1)
3. Enter password, device, location
4. Complete all MFA steps
5. Click "Complete Sign-in"
6. **WAIT** - shows "Waiting for manager approval"

### Scenario 2: Manager Approves
*In the SAME application:*

1. Click the **Manager Console** window (or open it if separate)
2. Manager login: `Ztna / Ztna123`
3. Go to **Sign-in Requests** tab
4. See the pending request from the employee
5. Click **Approve**
6. Employee's workspace opens automatically ✅

---

## Key Differences: Demo vs Production

| Feature | Demo Mode | Production Mode |
|---------|-----------|-----------------|
| **Sign-in approval** | Auto-approved | Manager must approve |
| **Request visible to** | No queue | Manager Console |
| **Wait time** | Immediate | Until manager reviews |
| **Security** | Demo only | Full security controls |

---

## Troubleshooting

### "Waiting for approval" screen stays forever
**Solution:** Manager hasn't approved yet. Check Manager Console:
1. Click Manager Console window
2. Manager login: `Ztna / Ztna123`
3. Check "Sign-in Requests" tab
4. Click "Approve" button

### Can't see the request in Manager Console
**Solution:** 
1. Make sure you're on "Sign-in Requests" tab
2. Scroll down if there are many requests
3. Check the "Pending" status filter
4. Refresh the console (F5)

### Employee sees error after approval
**Solution:** Check if:
- Database is running
- MFA was fully completed
- Manager clicked "Approve" (not just "Review")

---

## Workflow for Testing

### Quick Test (3 minutes)
```
1. START_PRODUCTION_GUI.bat
2. Left window: Employee signs in (complete MFA)
3. Left window: Shows "Waiting for approval"
4. Right window: Manager Console (login: Ztna/Ztna123)
5. Right window: Sign-in Requests → Approve
6. Left window: Workspace opens!
```

### What to Verify
- ✅ Employee can enter credentials
- ✅ MFA verification works
- ✅ Waiting screen appears
- ✅ Manager sees request in console
- ✅ Manager approval works
- ✅ Employee workspace opens

---

## Production Security Design

This two-window flow is intentional:

1. **Separation of Concerns**
   - Employee proves identity (password + MFA)
   - Manager verifies the request is legitimate
   - Policy engine makes final decision

2. **Defense in Depth**
   - Even with correct credentials, manager can deny
   - Prevents compromised employee accounts
   - Logs all approvals for audit

3. **Real-time Monitoring**
   - Manager sees all sign-in attempts
   - Can spot anomalies (wrong time, location, device)
   - Can take immediate action

---

## Next Steps

1. ✅ Start production mode: `START_PRODUCTION_GUI.bat`
2. ✅ Employee completes MFA
3. ✅ Check Manager Console for request
4. ✅ Manager approves
5. ✅ Employee workspace opens

**This is the designed flow!** The manager approval is a security feature, not a bug.
