# 👨‍💼 Manager Console Credentials

## Overview

The Manager Console is the administrative interface for ZTNA. It allows you to:
- Manage users (add, edit, delete)
- Configure access policies
- View audit logs
- Monitor security alerts
- Review access requests

---

## 🔐 Default Credentials

### Both Demo and Production Modes

```
URL: http://127.0.0.1:8443/manager
Username: Ztna
Password: Ztna123
```

**Yes, they're the same!** For convenience and simplicity, the default manager credentials are identical in both demo and production modes.

---

## 🎯 How It Works

### Demo Mode
- **Hardcoded:** `Ztna` / `Ztna123`
- **Purpose:** Quick testing and development
- **Security:** Localhost only, demo data

### Production Mode
- **Configurable:** From `.env.production` environment variables
- **Defaults to:** `Ztna` / `Ztna123` (if not specified)
- **Purpose:** Real deployment with customizable credentials
- **Security:** Should be changed for production use

---

## 🔧 Configuration

### Where Manager Credentials Are Defined

**Production Mode:**  
File: `.env.production`

```ini
# Manager Console Credentials
ZTNA_MANAGER_USER=Ztna
ZTNA_MANAGER_PASSWORD=Ztna123
```

**Demo Mode:**  
Hardcoded in source code (cannot be changed without editing code)

---

## 🛡️ Changing Manager Credentials (Production)

### Why Change?

For **real production deployments**, you should change the default manager credentials to prevent unauthorized access.

### How to Change

1. **Edit `.env.production`:**
   ```ini
   ZTNA_MANAGER_USER=YourUsername
   ZTNA_MANAGER_PASSWORD=YourStrongPassword123!
   ```

2. **Use a Strong Password:**
   - Length: 12+ characters
   - Include: Uppercase, lowercase, numbers, symbols
   - Example: `AdminSecure@2026!`
   - Don't use: Common words, your name, "admin", "password"

3. **Restart Production Mode:**
   - Close ZTNA GUI
   - Run `START_ZTNA_GUI.bat`
   - Select Production Mode

4. **Test New Credentials:**
   - Go to http://127.0.0.1:8443/manager
   - Login with new username/password
   - Should work! ✅

---

## 🔄 Current Setup

### Your Current Configuration

**Demo Mode:**
```
Username: Ztna
Password: Ztna123
(Cannot be changed without code modification)
```

**Production Mode:**
```
Username: Ztna
Password: Ztna123
(Can be changed in .env.production)
```

**Network Access:**
- **Demo:** localhost only (127.0.0.1:8443)
- **Production:** Configurable via ZTNA_ALLOWED_HOSTS

---

## 🎯 Access Control

### Manager Console vs Employee Portal

| Feature | Manager Console | Employee Portal |
|---------|----------------|-----------------|
| **Purpose** | Administration | Daily access |
| **URL** | /manager | /employee |
| **Credentials** | Ztna/Ztna123 | Per-user accounts |
| **MFA** | No (manager auth only) | Yes (TOTP/Email/SMS) |
| **Functions** | User mgmt, policies, audit | Resource access |
| **Production** | Configurable in .env | Managed via console |

### Key Differences

**Manager Console:**
- Single set of credentials (manager account)
- No MFA (simple username/password)
- Full administrative access
- Used by IT administrators only

**Employee Portal:**
- Multiple user accounts (created by manager)
- MFA required (TOTP/Email/SMS)
- Limited to assigned resources
- Used by all employees

---

## 📋 Quick Reference

### Login to Manager Console

**Step 1: Launch ZTNA**
```bash
START_ZTNA_GUI.bat
```
Select Demo or Production Mode

**Step 2: Access Manager Console**
```
URL: http://127.0.0.1:8443/manager
Username: Ztna
Password: Ztna123
```

**Step 3: Manage System**
- Add/edit employees
- Configure policies
- View audit logs
- Monitor alerts

---

## 🔒 Security Best Practices

### For Testing (Demo Mode)

✅ **Use default credentials:** Ztna/Ztna123  
✅ **Localhost only:** No network exposure  
✅ **Test data only:** No real user information  

### For Production Deployment

⚠️ **Change default credentials** in `.env.production`  
⚠️ **Use strong password:** 12+ chars, mixed case, symbols  
⚠️ **Restrict network access:** Configure firewall rules  
⚠️ **Monitor audit logs:** Review regularly for suspicious activity  
⚠️ **Rotate credentials:** Change periodically (every 90 days)  

### For Real Production (Beyond Localhost)

🔥 **Additional Security Measures:**

1. **Enable HTTPS/TLS:**
   ```ini
   ZTNA_TLS_CERT=/path/to/cert.pem
   ZTNA_TLS_KEY=/path/to/key.pem
   ```

2. **Use Strong Credentials:**
   ```ini
   ZTNA_MANAGER_USER=complex_username_2026
   ZTNA_MANAGER_PASSWORD=VeryStr0ng!P@ssw0rd#2026
   ```

3. **Restrict IP Access:**
   - Use firewall rules to allow only admin IPs
   - Configure VPN access for management

4. **Enable Audit Logging:**
   - Monitor all manager login attempts
   - Alert on failed authentication
   - Review logs regularly

5. **Implement Session Timeout:**
   - Automatically logout after inactivity
   - Require re-authentication for sensitive operations

---

## 🧪 Testing Manager Access

### Verify Manager Console Works

**Test 1: Basic Login**
```
1. Go to http://127.0.0.1:8443/manager
2. Enter: Ztna / Ztna123
3. Click: Sign In
4. Should see: Manager Dashboard ✅
```

**Test 2: Failed Login (Wrong Password)**
```
1. Go to http://127.0.0.1:8443/manager
2. Enter: Ztna / WrongPassword
3. Should see: "Authentication failed" ❌
4. Check audit log for DENY entry ✅
```

**Test 3: Custom Credentials (Production)**
```
1. Edit .env.production:
   ZTNA_MANAGER_USER=TestAdmin
   ZTNA_MANAGER_PASSWORD=TestPass123!

2. Restart production mode
3. Try login with Ztna/Ztna123: Should FAIL ❌
4. Try login with TestAdmin/TestPass123!: Should WORK ✅
```

---

## ❓ FAQ

### Q: Why are manager credentials the same for demo and production?

**A:** For convenience! Default production uses the same credentials as demo mode. This makes initial setup and testing easier. You can change them in `.env.production` for real deployments.

### Q: How do I reset manager password if I forget it?

**A:** 

**Production Mode:**
1. Edit `.env.production`
2. Set new ZTNA_MANAGER_PASSWORD
3. Restart ZTNA

**Demo Mode:**
- Password is hardcoded as `Ztna123`
- Cannot be changed without modifying source code

### Q: Can I have multiple manager accounts?

**A:** No, the current system supports only one manager account. For production with multiple administrators, consider:
- Sharing credentials securely (not recommended)
- Creating admin-role employee accounts with elevated privileges
- Implementing custom authentication (requires code changes)

### Q: Does manager console support MFA?

**A:** No, the manager console uses simple username/password authentication. For production security:
- Use strong passwords
- Restrict network access (firewall/VPN)
- Monitor audit logs
- Rotate credentials regularly

Employee accounts DO support MFA (TOTP/Email/SMS).

### Q: What happens if I don't set ZTNA_MANAGER_USER in production?

**A:** The system defaults to empty credentials, meaning NO manager access. You must set both:
```ini
ZTNA_MANAGER_USER=Ztna
ZTNA_MANAGER_PASSWORD=Ztna123
```

### Q: Can I use the same credentials for demo and production?

**A:** Yes, that's the default! But for real production deployments, you should change them to something unique and strong.

---

## ✅ Summary

**Manager Credentials:**
- **Demo Mode:** `Ztna` / `Ztna123` (hardcoded)
- **Production Mode:** `Ztna` / `Ztna123` (default, configurable)

**Configuration:**
- File: `.env.production`
- Variables: `ZTNA_MANAGER_USER`, `ZTNA_MANAGER_PASSWORD`

**Security:**
- ✅ **For testing:** Use defaults
- ⚠️ **For production:** Change credentials
- 🔒 **For deployment:** Use strong passwords + network restrictions

**Access:**
- URL: http://127.0.0.1:8443/manager
- Functions: User management, policies, audit logs, alerts

---

**Your manager credentials are now configured!** ✅

```
Username: Ztna
Password: Ztna123
Works in BOTH demo and production modes
```

Ready to login? Start ZTNA and go to http://127.0.0.1:8443/manager! 🚀
