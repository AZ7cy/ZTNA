# Part 25a of ztna.py - desktop GUI: user management for manager console.
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

# User Management Helper Functions for Manager Console

def _save_users_file():
    """Save USERS dict to the users file"""
    path = os.path.join(DATA_DIR, "demo_users.json") if DEMO else USERS_FILE
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    _atomic_json_replace(path, _encode_user_records(USERS))

def _add_user_dialog_impl(manager_portal):
    """Show dialog to add a new user - implementation for ManagerPortal"""
    dialog = tk.Toplevel(manager_portal)
    dialog.title("Add New User")
    dialog.geometry("520x700")
    dialog.transient(manager_portal)
    dialog.grab_set()
    
    # Content frame with scrollbar
    canvas = tk.Canvas(dialog)
    scrollbar = ttk.Scrollbar(dialog, orient="vertical", command=canvas.yview)
    content = ttk.Frame(canvas, padding=20)
    
    canvas.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    canvas.create_window((0, 0), window=content, anchor="nw")
    
    # Header
    ttk.Label(content, text="Add New Employee", font=(UI_FONT, 14, "bold")).pack(anchor="w", pady=(0, 20))
    
    # Form fields
    # Username
    ttk.Label(content, text="Username *", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
    v_username = tk.StringVar()
    e_username = ttk.Entry(content, textvariable=v_username, width=50)
    e_username.pack(fill="x", pady=(0, 12))
    
    # First Name
    ttk.Label(content, text="First Name *", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
    v_first = tk.StringVar()
    e_first = ttk.Entry(content, textvariable=v_first, width=50)
    e_first.pack(fill="x", pady=(0, 12))
    
    # Last Name
    ttk.Label(content, text="Last Name *", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
    v_last = tk.StringVar()
    e_last = ttk.Entry(content, textvariable=v_last, width=50)
    e_last.pack(fill="x", pady=(0, 12))
    
    # Email
    ttk.Label(content, text="Email *", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
    v_email = tk.StringVar()
    e_email = ttk.Entry(content, textvariable=v_email, width=50)
    e_email.pack(fill="x", pady=(0, 12))
    
    # Phone
    ttk.Label(content, text="Phone (with country code, e.g., +11234567890)", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
    v_phone = tk.StringVar()
    e_phone = ttk.Entry(content, textvariable=v_phone, width=50)
    e_phone.pack(fill="x", pady=(0, 12))
    
    # Password
    ttk.Label(content, text="Password * (min 8 characters)", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
    v_password = tk.StringVar()
    e_password = ttk.Entry(content, textvariable=v_password, show="•", width=50)
    e_password.pack(fill="x", pady=(0, 12))
    
    # Role dropdown
    ttk.Label(content, text="Role *", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
    v_role = tk.StringVar(value="employee")
    role_combo = ttk.Combobox(content, textvariable=v_role, values=list(ROLES.keys()), state="readonly", width=47)
    role_combo.pack(fill="x", pady=(0, 12))
    
    # MFA Methods checkboxes
    ttk.Label(content, text="MFA Methods * (at least one required)", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
    mfa_frame = ttk.Frame(content)
    mfa_frame.pack(fill="x", pady=(0, 12))
    
    v_totp = tk.BooleanVar(value=True)
    v_email_mfa = tk.BooleanVar(value=True)
    v_sms = tk.BooleanVar(value=False)
    
    ttk.Checkbutton(mfa_frame, text="TOTP (Authenticator App - Google Authenticator, Authy)", variable=v_totp).pack(anchor="w", pady=2)
    ttk.Checkbutton(mfa_frame, text="Email Verification (sends 6-digit code to email)", variable=v_email_mfa).pack(anchor="w", pady=2)
    ttk.Checkbutton(mfa_frame, text="SMS Verification (sends code to phone - requires Twilio)", variable=v_sms).pack(anchor="w", pady=2)
    
    # Work Shift Selection
    ttk.Label(content, text="Work Shift *", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
    ttk.Label(content, text="Manager will be alerted if employee logs in outside their shift hours", 
              style="Muted.TLabel", font=(UI_FONT, 9)).pack(anchor="w", pady=(0, 4))
    v_shift = tk.StringVar(value="normal")
    shift_frame = ttk.Frame(content)
    shift_frame.pack(fill="x", pady=(0, 12))
    
    shift_options = [
        ("Normal (9 AM - 5 PM)", "normal"),
        ("Day Shift (6 AM - 2 PM)", "day"),
        ("Night Shift (10 PM - 6 AM)", "night")
    ]
    
    for text, value in shift_options:
        ttk.Radiobutton(shift_frame, text=text, variable=v_shift, value=value).pack(anchor="w", pady=2)
    
    # Device Registration
    ttk.Label(content, text="Register Device *", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
    ttk.Label(content, text="At least one device must be registered for the employee to log in", 
              style="Muted.TLabel", font=(UI_FONT, 9)).pack(anchor="w", pady=(0, 4))
    
    device_frame = ttk.Frame(content)
    device_frame.pack(fill="x", pady=(0, 12))
    
    ttk.Label(device_frame, text="Device Name:", style="Section.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=2)
    v_device_name = tk.StringVar()
    ttk.Entry(device_frame, textvariable=v_device_name, width=30).grid(row=0, column=1, sticky="w", pady=2)
    
    ttk.Label(device_frame, text="Device Type:", style="Section.TLabel").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=2)
    v_device_type = tk.StringVar(value="laptop")
    device_type_combo = ttk.Combobox(device_frame, textvariable=v_device_type, 
                                      values=["laptop", "desktop", "tablet", "phone"], 
                                      state="readonly", width=27)
    device_type_combo.grid(row=1, column=1, sticky="w", pady=2)
    
    ttk.Label(device_frame, text="Corporate Managed:", style="Section.TLabel").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=2)
    v_corporate = tk.BooleanVar(value=True)
    ttk.Checkbutton(device_frame, text="Company-issued device", variable=v_corporate).grid(row=2, column=1, sticky="w", pady=2)
    
    # Update canvas scroll region
    content.update_idletasks()
    canvas.configure(scrollregion=canvas.bbox("all"))
    
    # Buttons at bottom
    btn_frame = ttk.Frame(content)
    btn_frame.pack(fill="x", pady=(20, 0))
    
    def save_user():
        # Validate required fields
        username = v_username.get().strip()
        first_name = v_first.get().strip()
        last_name = v_last.get().strip()
        email = v_email.get().strip()
        password = v_password.get()
        role = v_role.get()
        shift = v_shift.get()
        device_name = v_device_name.get().strip()
        
        if not username or not first_name or not last_name or not email or not password or not role:
            messagebox.showerror("Error", "All fields marked with * are required", parent=dialog)
            return
        
        if not device_name:
            messagebox.showerror("Error", "Device name is required", parent=dialog)
            return
        
        if len(password) < 8:
            messagebox.showerror("Error", "Password must be at least 8 characters", parent=dialog)
            return
        
        if username in USERS:
            messagebox.showerror("Error", f"User '{username}' already exists", parent=dialog)
            return
        
        if role not in ROLES:
            messagebox.showerror("Error", f"Invalid role: {role}", parent=dialog)
            return
        
        # Validate device name doesn't already exist
        if device_name in DEVICES:
            messagebox.showerror("Error", f"Device '{device_name}' already exists", parent=dialog)
            return
        
        # Collect MFA methods
        mfa_methods = []
        if v_totp.get():
            mfa_methods.append("totp")
        if v_email_mfa.get():
            mfa_methods.append("email")
        if v_sms.get():
            mfa_methods.append("sms")
        
        if not mfa_methods:
            messagebox.showerror("Error", "At least one MFA method must be selected", parent=dialog)
            return
        
        # Generate TOTP secret
        totp_secret = base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")
        
        # Create user record
        user_data = {
            "pw": _pw_record(password),
            "role": role,
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": v_phone.get().strip(),
            "mfa_methods": mfa_methods,
            "face_enrolled": False,  # Will be set to True after first enrollment
            "shift": shift  # Work shift for time-based alerts
        }
        
        # Encrypt TOTP if cryptography available
        if _cryptography_available():
            try:
                totp_encrypted = _encrypt_totp(totp_secret)
                user_data["totp_enc"] = totp_encrypted
            except Exception:
                user_data["totp"] = totp_secret
        else:
            user_data["totp"] = totp_secret
        
        # Create device record
        device_data = {
            "owner": username,
            "type": v_device_type.get(),
            "corporate_managed": v_corporate.get(),
            "registered_at": time.time()
        }
        
        # Save to users and devices files
        try:
            USERS[username] = user_data
            DEVICES[device_name] = device_data
            _save_users_file()
            save_persisted_devices()  # Save devices file
            
            # Show TOTP secret to manager
            info_dialog = tk.Toplevel(dialog)
            info_dialog.title("User Created Successfully")
            info_dialog.geometry("650x500")
            info_dialog.transient(dialog)
            info_dialog.grab_set()
            
            info_content = ttk.Frame(info_dialog, padding=20)
            info_content.pack(fill="both", expand=True)
            
            ttk.Label(info_content, text="✅ User Created Successfully!", font=(UI_FONT, 14, "bold"), foreground="green").pack(anchor="w", pady=(0, 20))
            
            ttk.Label(info_content, text=f"Username: {username}", font=(UI_FONT, 11)).pack(anchor="w", pady=2)
            ttk.Label(info_content, text=f"Name: {first_name} {last_name}", font=(UI_FONT, 11)).pack(anchor="w", pady=2)
            ttk.Label(info_content, text=f"Email: {email}", font=(UI_FONT, 11)).pack(anchor="w", pady=2)
            if v_phone.get().strip():
                ttk.Label(info_content, text=f"Phone: {v_phone.get().strip()}", font=(UI_FONT, 11)).pack(anchor="w", pady=2)
            ttk.Label(info_content, text=f"Role: {role}", font=(UI_FONT, 11)).pack(anchor="w", pady=2)
            ttk.Label(info_content, text=f"MFA Methods: {', '.join(mfa_methods)}", font=(UI_FONT, 11)).pack(anchor="w", pady=2)
            
            if "totp" in mfa_methods:
                ttk.Label(info_content, text="\n⚠️ IMPORTANT: Save this TOTP secret!", font=(UI_FONT, 12, "bold"), foreground="red").pack(anchor="w", pady=(20, 10))
                ttk.Label(info_content, text="The user will need this to set up their authenticator app:", font=(UI_FONT, 10)).pack(anchor="w", pady=2)
                
                totp_frame = ttk.Frame(info_content, relief="solid", borderwidth=1, padding=10)
                totp_frame.pack(fill="x", pady=(10, 10))
                
                totp_label = ttk.Label(totp_frame, text=totp_secret, font=("Courier New", 14, "bold"))
                totp_label.pack()
                
                def copy_totp():
                    dialog.clipboard_clear()
                    dialog.clipboard_append(totp_secret)
                    messagebox.showinfo("Copied", "TOTP secret copied to clipboard", parent=info_dialog)
                
                copy_frame = ttk.Frame(info_content)
                copy_frame.pack(fill="x", pady=(0, 10))
                ttk.Button(copy_frame, text="Copy TOTP Secret", style="Primary.TButton", command=copy_totp).pack(side="left")
                
                ttk.Label(info_content, text="Instructions for user:", font=(UI_FONT, 10, "bold")).pack(anchor="w", pady=(10, 5))
                ttk.Label(info_content, text="1. Install Google Authenticator or Authy on phone", font=(UI_FONT, 9)).pack(anchor="w")
                ttk.Label(info_content, text="2. Add new account: Choose 'Enter a setup key'", font=(UI_FONT, 9)).pack(anchor="w")
                ttk.Label(info_content, text="3. Enter the TOTP secret shown above", font=(UI_FONT, 9)).pack(anchor="w")
                ttk.Label(info_content, text="4. Use the 6-digit code when logging in to Employee Portal", font=(UI_FONT, 9)).pack(anchor="w")
            
            ttk.Button(info_content, text="Close", command=lambda: [info_dialog.destroy(), dialog.destroy(), manager_portal._refresh_users_tree()]).pack(pady=(20, 0))
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create user: {str(e)}", parent=dialog)
            return
    
    ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side="right", padx=(6, 0))
    ttk.Button(btn_frame, text="Create User", style="Primary.TButton", command=save_user).pack(side="right")
    
    e_username.focus_set()

def _delete_user_impl(manager_portal, username):
    """Delete a user - implementation"""
    if not messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete user '{username}'?\n\nThis action cannot be undone.", parent=manager_portal):
        return False
    
    try:
        del USERS[username]
        _save_users_file()
        messagebox.showinfo("Success", f"User '{username}' deleted successfully", parent=manager_portal)
        return True
    except Exception as e:
        messagebox.showerror("Error", f"Failed to delete user: {str(e)}", parent=manager_portal)
        return False
