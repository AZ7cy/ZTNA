# Quick Setup: Cross-Device GUI Notifications

## Prerequisites

You need the `websockets` Python library installed.

## Installation

### Option 1: Install websockets only

```bash
pip install websockets
```

### Option 2: Install all requirements

```bash
cd c:\Users\<user>\Downloads\ZTNA\ztna_files
pip install -r requirements-enterprise.txt
```

## Single Machine Setup (Both GUIs on Same Laptop)

**No configuration needed!** Just run:

```bash
python ztna.py
```

Both Manager and Employee portals will automatically connect to the notification server on localhost.

## Multi-Machine Setup (Different Laptops)

### Laptop A (Server - runs notification server)

1. **Find your IP address:**
   ```powershell
   ipconfig | findstr IPv4
   ```
   Example output: `192.168.1.10`

2. **Edit `.env.production`:**
   ```bash
   # Allow connections from other devices
   ZTNA_NOTIFICATION_SERVER_HOST=0.0.0.0
   ZTNA_NOTIFICATION_SERVER_PORT=7781
   ```

3. **Allow firewall access:**
   ```powershell
   New-NetFirewallRule -DisplayName "ZTNA Notifications" `
       -Direction Inbound -LocalPort 7781 -Protocol TCP -Action Allow
   ```

4. **Start ZTNA:**
   ```bash
   python ztna.py
   ```

### Laptop B (Client - connects to server)

1. **Edit `.env.production`:**
   ```bash
   # Connect to Laptop A's IP
   ZTNA_NOTIFICATION_SERVER_HOST=192.168.1.10
   ZTNA_NOTIFICATION_SERVER_PORT=7781
   ZTNA_NOTIFICATION_SERVER_ENABLED=1
   ```

2. **Test connection:**
   ```powershell
   Test-NetConnection -ComputerName 192.168.1.10 -Port 7781
   ```
   Should show: `TcpTestSucceeded : True`

3. **Start ZTNA:**
   ```bash
   python ztna.py
   ```

## Verification

### Check Logs

Look for these messages when starting:

**Server (Laptop A):**
```
Notification server started on ws://0.0.0.0:7781
```

**Client (Laptop B):**
```
Notification client started (connecting to ws://192.168.1.10:7781)
Notification client connected to ws://192.168.1.10:7781
```

### Test Cross-Device Notifications

1. **Open Manager Console on Laptop A**
2. **Open Employee Portal on Laptop B**
3. **On Laptop A:** Log in to Manager Console
4. **Watch Laptop B:** Should see log message:
   ```
   Remote notification received (employee): alert-MANAGER_LOGIN_SUCCESS
   ```

## Troubleshooting

### "Cannot import websockets"

**Solution:**
```bash
pip install websockets
```

### "Connection refused"

**Checklist:**
- ✅ Server IP address correct in client's `.env.production`
- ✅ Firewall rule added on server laptop
- ✅ Both laptops on same Wi-Fi network
- ✅ Can ping server from client: `ping 192.168.1.10`

### "Port already in use"

**Solution:** Change port in `.env.production`:
```bash
ZTNA_NOTIFICATION_SERVER_PORT=7782
```

## Disabling Notifications

To run without cross-device notifications:

```bash
# In .env.production
ZTNA_NOTIFICATION_SERVER_ENABLED=0
```

The system will work normally with local-only GUI updates.

## Network Security

**Important:** The notification server is designed for local networks only:
- No encryption (plain WebSocket)
- No authentication
- **Do NOT expose to internet**

For remote access, use a VPN first, then connect over the VPN tunnel.

## Summary

✅ **Same laptop:** Works immediately, no config needed  
✅ **Different laptops:** 5-minute LAN setup  
✅ **Real-time alerts:** All GUIs update instantly  
✅ **Auto-reconnect:** Handles network interruptions  

**You're all set!** 🚀

---

Need help? See `CROSS_DEVICE_NOTIFICATIONS.md` for full documentation.
