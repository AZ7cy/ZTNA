# Part 23 of ztna.py - desktop GUI: employee portal.
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

# ------------------------------------------------------------------------------ employee side
class EmployeePortal(PortalWindow):
    def __init__(self, app):
        super().__init__(app, "ZTNA Access Workspace — Employee", "1000x740", (860, 620))
        self.engine = DesktopZTNA()
        self.request_id = None
        self._session_warning_shown = False
        # MFA state tracking
        self._mfa_user = None
        self._mfa_password = None
        self._mfa_device = None
        self._mfa_location = None
        self._mfa_steps_completed = set()  # Track which MFA steps are done
        
        # Face recognition state
        self._face_ok = False  # Flag to track if face verification completed
        self._face_progress_queue = queue.Queue()  # Thread-safe queue for progress updates
        self._face_worker_thread = None  # Track worker thread
        
        # Start notification client for cross-device GUI events
        self.notification_client = NotificationClient(self._handle_remote_notification)
        self.notification_client.start()
        
        self._show_login()

    # ---- sign-in form
    def _show_login(self):
        self._clear(); self.title("ZTNA Access Workspace — Employee sign-in")
        self.request_id = None
        self._mfa_steps_completed = set()
        self._band("Employee sign-in", "")
        wrap = ttk.Frame(self, padding=(30, 22)); wrap.pack(fill="both", expand=True)
        panel = Panel(wrap, "Employee identity", padding=22); panel.pack(pady=4)
        grid = panel.body; grid.columnconfigure(1, weight=1)
        remembered = _load_gui_preferences()
        self.v_user = tk.StringVar(value=remembered.get("username") if remembered.get("username") in USERS else (sorted(USERS)[0] if USERS else ""))
        self.v_pass, self.v_otp = tk.StringVar(), tk.StringVar()
        self.v_dev, self.v_loc = tk.StringVar(), tk.StringVar(value=remembered.get("location", "office"))
        self.v_who = tk.StringVar(); self.v_devinfo = tk.StringVar()
        self.cb_user = self._form_row(grid, 0, "Username", lambda p: ttk.Combobox(p, textvariable=self.v_user, values=sorted(USERS), state="readonly", width=34))
        self.cb_user.bind("<<ComboboxSelected>>", self._user_changed)
        ttk.Label(grid, textvariable=self.v_who, style="Muted.TLabel").grid(row=1, column=1, sticky="w", pady=(0, 4))
        self._form_row(grid, 2, "Password", lambda p: ttk.Entry(p, textvariable=self.v_pass, show="•", width=36))
        self.cb_dev = self._form_row(grid, 3, "Registered device", lambda p: ttk.Combobox(p, textvariable=self.v_dev, state="readonly", width=34))
        # Devices the manager registers while this window is open show up the next time the list is opened
        self.cb_dev.configure(postcommand=lambda: self.cb_dev.configure(values=sorted(d for d, v in DEVICES.items() if v.get("owner") == self.v_user.get().strip())))
        self.cb_dev.bind("<<ComboboxSelected>>", lambda _e: self.v_devinfo.set(_device_summary(self.v_dev.get())))
        ttk.Label(grid, textvariable=self.v_devinfo, style="Muted.TLabel").grid(row=4, column=1, sticky="w", pady=(0, 4))
        self._form_row(grid, 5, "Connection", lambda p: ttk.Combobox(p, textvariable=self.v_loc, values=["office", "home"], state="readonly", width=14))
        ttk.Separator(grid).grid(row=6, column=0, columnspan=2, sticky="ew", pady=(14, 12))
        actions = ttk.Frame(grid); actions.grid(row=7, column=0, columnspan=2, sticky="ew")
        ttk.Button(actions, text="Close", command=self.close).pack(side="left")
        ttk.Button(actions, text="Next: Verify Identity  →", style="Primary.TButton", command=self._submit_step1).pack(side="right")
        self.bind("<Return>", lambda _e: self._submit_step1())
        self._user_changed()

    def _user_changed(self, _e=None):
        user = self.v_user.get().strip()
        name, title, dept = _person(user)
        role = USERS.get(user, {}).get("role", "")
        self.v_who.set(f"{name} · {title} · {dept} · role: {role}" if role else "")
        devices = sorted(d for d, v in DEVICES.items() if v.get("owner") == user)
        self.cb_dev.configure(values=devices)
        remembered = _load_gui_preferences()
        preferred = remembered.get("device")
        self.v_dev.set(preferred if preferred in devices else (devices[0] if devices else ""))
        self.v_devinfo.set(_device_summary(self.v_dev.get()))

    def _submit_step1(self):
        """Step 1: Verify username and password"""
        user, password = self.v_user.get().strip(), self.v_pass.get()
        dev, loc = self.v_dev.get().strip(), self.v_loc.get()
        
        logger.info(f"[SIGNIN] Step 1 starting: user={user}, device={dev}, location={loc}")
        
        if not user or not dev:
            messagebox.showerror("Sign in", "Choose an employee account that has a registered device.", parent=self); return
        
        # Verify password
        if user not in USERS:
            messagebox.showerror("Sign in", "Invalid username or password", parent=self); return
        
        user_data = USERS[user]
        pw_data = user_data.get("pw", {})
        if not pw_verify(password, pw_data):
            messagebox.showerror("Sign in", "Invalid username or password", parent=self); return
        
        logger.info(f"[SIGNIN] Step 1 passed: password verified for {user}")
        
        # Save credentials for later steps
        self._mfa_user = user
        self._mfa_password = password
        self._mfa_device = dev
        self._mfa_location = loc
        self._face_ok = False  # Reset face recognition flag for new user
        self._sent_otp_channel = None  # no one-time code sent yet for this sign-in
        _save_gui_preferences({"username": user, "device": dev, "location": loc})
        
        # Check which MFA methods are required
        mfa_methods = user_data.get("mfa_methods", ["totp"])
        
        logger.info(f"[SIGNIN] Step 1 complete, proceeding to MFA (methods: {mfa_methods})")
        
        if DEMO or user_data.get("verification_exempt"):
            # Demo accounts are fake users with no real mailbox, phone or authenticator app, and a production account
            # that the administrator marked "verification_exempt" in the local users file: no extra verification
            # step; the password is checked and the request goes straight to the manager for approval
            logger.info(f"[SIGNIN] {'Demo' if DEMO else 'Verification-exempt'} account {user}: skipping email/app/face verification")
            self._finalize_signin()
        elif "totp" in mfa_methods:
            # Production mode: Show OTP delivery method choice before MFA
            self._show_otp_delivery_choice(mfa_methods)
        else:
            # Production without TOTP: Go directly to MFA verification
            self._show_mfa_verification(mfa_methods)

    def _show_otp_delivery_choice(self, mfa_methods):
        """Step 2 (Production only): Choose how to receive OTP - Email or SMS"""
        self._clear(); self.title("ZTNA Access Workspace — OTP Delivery Method")
        self.unbind("<Return>")
        
        name, title, _dept = _person(self._mfa_user)
        self._band("OTP Delivery Method", f"{name} ({self._mfa_user})")
        
        wrap = ttk.Frame(self, padding=(30, 22)); wrap.pack(fill="both", expand=True)
        
        # Header
        ttk.Label(wrap, text="How would you like to receive your verification code?", 
                  font=(UI_FONT, 12, "bold")).pack(anchor="w", pady=(0, 20))
        
        user_data = USERS[self._mfa_user]
        email = user_data.get("email", "")
        phone = user_data.get("phone", "")
        
        # Delivery method choice
        self.v_otp_delivery = tk.StringVar(value="email")
        
        choice_frame = ttk.Frame(wrap)
        choice_frame.pack(fill="x", pady=(10, 20))
        
        # Email option
        email_frame = ttk.Frame(choice_frame)
        email_frame.pack(fill="x", pady=8)
        ttk.Radiobutton(email_frame, text="📧 Email", variable=self.v_otp_delivery, 
                       value="email", style="TRadiobutton").pack(side="left")
        if email:
            ttk.Label(email_frame, text=f"({email})", style="Muted.TLabel").pack(side="left", padx=(10, 0))
        else:
            ttk.Label(email_frame, text="(Email not configured)", style="Muted.TLabel", 
                     foreground="red").pack(side="left", padx=(10, 0))
            if not phone:  # Disable if no email and no phone
                self.v_otp_delivery.set("email")
        
        # SMS option
        sms_frame = ttk.Frame(choice_frame)
        sms_frame.pack(fill="x", pady=8)
        ttk.Radiobutton(sms_frame, text="📱 SMS", variable=self.v_otp_delivery, 
                       value="sms", style="TRadiobutton").pack(side="left")
        if phone:
            ttk.Label(sms_frame, text=f"({phone})", style="Muted.TLabel").pack(side="left", padx=(10, 0))
        else:
            ttk.Label(sms_frame, text="(Phone not configured)", style="Muted.TLabel", 
                     foreground="red").pack(side="left", padx=(10, 0))
            if not email:  # Disable if no phone and no email
                self.v_otp_delivery.set("sms")
        
        # WhatsApp option (same phone number, sent through Twilio WhatsApp)
        if phone and twilio_accounts("whatsapp"):
            wa_frame = ttk.Frame(choice_frame)
            wa_frame.pack(fill="x", pady=8)
            ttk.Radiobutton(wa_frame, text="💬 WhatsApp", variable=self.v_otp_delivery,
                           value="whatsapp", style="TRadiobutton").pack(side="left")
            ttk.Label(wa_frame, text=f"({phone})", style="Muted.TLabel").pack(side="left", padx=(10, 0))
        
        # Note
        ttk.Label(wrap, text="The verification code will be sent to your selected method and can also be entered from your authenticator app.", 
                  style="Muted.TLabel", wraplength=600).pack(anchor="w", pady=(0, 20))
        
        # Action buttons
        ttk.Separator(wrap).pack(fill="x", pady=(10, 14))
        actions = ttk.Frame(wrap); actions.pack(fill="x")
        ttk.Button(actions, text="← Back", command=self._show_login).pack(side="left")
        ttk.Button(actions, text="Continue  →", style="Primary.TButton", 
                  command=lambda: self._proceed_with_otp_delivery(mfa_methods)).pack(side="right")
    
    def _proceed_with_otp_delivery(self, mfa_methods):
        """Store delivery preference and proceed to MFA verification"""
        self._otp_delivery_method = self.v_otp_delivery.get()
        self._show_mfa_verification(mfa_methods)

    def _show_mfa_verification(self, mfa_methods):
        """Show MFA verification screen with checkbox selection for each method"""
        self._clear(); self.title("ZTNA Access Workspace — Multi-Factor Authentication")
        self.unbind("<Return>")
        
        name, title, _dept = _person(self._mfa_user)
        self._band("Multi-Factor Authentication", f"{name} ({self._mfa_user})")
        
        wrap = ttk.Frame(self, padding=(30, 22)); wrap.pack(fill="both", expand=True)
        
        # Header
        ttk.Label(wrap, text="Select verification methods and enter codes below", 
                  font=(UI_FONT, 12, "bold")).pack(anchor="w", pady=(0, 20))
        
        # Store checkbox states and frames
        self._mfa_method_vars = {}
        self._mfa_method_frames = {}
        
        # Create checkboxes for method selection
        checkbox_frame = ttk.LabelFrame(wrap, text="Available Verification Methods", padding=12)
        checkbox_frame.pack(fill="x", pady=(0, 20))
        
        for method in mfa_methods:
            var = tk.BooleanVar(value=False)
            self._mfa_method_vars[method] = var
            
            # Create checkbox with description
            check_frame = ttk.Frame(checkbox_frame)
            check_frame.pack(fill="x", pady=4)
            
            method_desc = {
                "email": "📧 Email Verification",
                "sms": "📱 SMS Verification", 
                "totp": "🔐 Authenticator App",
                "biometric": "🔒 Facial Recognition"
            }
            
            check = ttk.Checkbutton(check_frame, text=method_desc.get(method, method.upper()),
                                   variable=var, command=lambda m=method: self._toggle_mfa_method(m))
            check.pack(side="left")
        
        # Separator
        ttk.Separator(wrap).pack(fill="x", pady=(0, 10))
        
        # Container for input panels (shown/hidden based on checkbox)
        input_container = ttk.Frame(wrap)
        input_container.pack(fill="both", expand=True, pady=(0, 10))
        
        # Add all method input panels (hidden by default)
        if "email" in mfa_methods:
            frame = self._add_email_mfa_panel(input_container)
            self._mfa_method_frames["email"] = frame
            frame.pack(fill="x", pady=(0, 14))
            frame.pack_forget()  # Hide initially
        
        if "totp" in mfa_methods:
            frame = self._add_totp_mfa_panel(input_container)
            self._mfa_method_frames["totp"] = frame
            frame.pack(fill="x", pady=(0, 14))
            frame.pack_forget()  # Hide initially
            # In production mode, automatically send TOTP code via email/SMS
            if not DEMO:
                self._schedule("otp_autosend", 100, self._auto_send_production_otp)
        
        if "sms" in mfa_methods:
            frame = self._add_sms_mfa_panel(input_container)
            self._mfa_method_frames["sms"] = frame
            frame.pack(fill="x", pady=(0, 14))
            frame.pack_forget()  # Hide initially
        
        if "biometric" in mfa_methods:
            frame = self._add_biometric_mfa_panel(input_container)
            self._mfa_method_frames["biometric"] = frame
            frame.pack(fill="x", pady=(0, 14))
            frame.pack_forget()  # Hide initially
        
        # Progress indicator
        self.v_mfa_progress = tk.StringVar()
        progress_frame = ttk.Frame(wrap, padding=(0, 20))
        progress_frame.pack(fill="x")
        ttk.Label(progress_frame, textvariable=self.v_mfa_progress, style="Muted.TLabel").pack(anchor="w")
        
        # Action buttons
        ttk.Separator(wrap).pack(fill="x", pady=(10, 14))
        actions = ttk.Frame(wrap); actions.pack(fill="x")
        ttk.Button(actions, text="Cancel", command=self._show_login).pack(side="left")
        ttk.Button(actions, text="Complete Sign-in  →", style="Primary.TButton", command=self._complete_mfa).pack(side="right")
        
        self._update_mfa_progress(mfa_methods)

    def _toggle_mfa_method(self, method):
        """Show/hide input panel when checkbox is toggled"""
        if method in self._mfa_method_frames:
            if self._mfa_method_vars[method].get():
                self._mfa_method_frames[method].pack(fill="x", pady=(0, 14))
            else:
                self._mfa_method_frames[method].pack_forget()
                # Clear the input when hiding
                if hasattr(self, f'v_{method}_code'):
                    getattr(self, f'v_{method}_code').set('')

    def _add_email_mfa_panel(self, parent):
        """Add Email MFA verification panel"""
        panel = Panel(parent, "📧 Email Verification", padding=16)
        
        email = USERS[self._mfa_user].get("email", "")
        ttk.Label(panel.body, text=f"A 6-digit code will be sent to: {email}", 
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 10))
        
        # Code input and send button
        input_frame = ttk.Frame(panel.body)
        input_frame.pack(fill="x", pady=(0, 8))
        
        ttk.Label(input_frame, text="Verification Code:", style="Strong.TLabel").pack(side="left", padx=(0, 10))
        self.v_email_code = tk.StringVar()
        ttk.Entry(input_frame, textvariable=self.v_email_code, width=12).pack(side="left", padx=(0, 10))
        ttk.Button(input_frame, text="Send Code to Email", command=self._send_email_code).pack(side="left", padx=(0, 6))
        ttk.Button(input_frame, text="Verify", style="Primary.TButton", command=self._verify_email_code).pack(side="left")
        
        self.v_email_status = tk.StringVar(value="Click 'Send Code to Email' to receive your verification code")
        ttk.Label(panel.body, textvariable=self.v_email_status, style="Muted.TLabel", wraplength=700).pack(anchor="w")
        
        return panel

    def _add_totp_mfa_panel(self, parent):
        """Add TOTP MFA verification panel"""
        panel = Panel(parent, "🔐 Authenticator App (TOTP)", padding=16)
        
        # In production mode, offer to send TOTP code via email/SMS
        if not DEMO:
            ttk.Label(panel.body, text="A verification code has been sent to the email or phone you selected.", 
                      style="Muted.TLabel").pack(anchor="w", pady=(0, 10))
            ttk.Label(panel.body, text="Alternatively, enter the code from your authenticator app.", 
                      style="Muted.TLabel", font=(UI_FONT, 9)).pack(anchor="w", pady=(0, 10))
        else:
            ttk.Label(panel.body, text="Enter the 6-digit code from your authenticator app", 
                      style="Muted.TLabel").pack(anchor="w", pady=(0, 10))
        
        input_frame = ttk.Frame(panel.body)
        input_frame.pack(fill="x", pady=(0, 8))
        
        ttk.Label(input_frame, text="Verification Code:", style="Strong.TLabel").pack(side="left", padx=(0, 10))
        self.v_totp_code = tk.StringVar()
        ttk.Entry(input_frame, textvariable=self.v_totp_code, width=12).pack(side="left", padx=(0, 10))
        
        # Show "Generate Demo Code" button ONLY in demo mode with DEMO_OTP enabled
        if DEMO and DEMO_OTP:
            b = ttk.Button(input_frame, text="Generate Demo Code", command=self._demo_totp_mfa)
            b.pack(side="left", padx=(0, 6))
        
        # Production mode: Show "Resend Code" button to send OTP via email/SMS
        if not DEMO:
            ttk.Button(input_frame, text="Resend Code", command=self._resend_production_otp).pack(side="left", padx=(0, 6))
        
        ttk.Button(input_frame, text="Verify", style="Primary.TButton", command=self._verify_totp_code).pack(side="left")
        
        # Status message
        if not DEMO:
            self.v_totp_status = tk.StringVar(value="Check your email and phone for the verification code")
        else:
            self.v_totp_status = tk.StringVar(value="Open your authenticator app and enter the current code")
        ttk.Label(panel.body, textvariable=self.v_totp_status, style="Muted.TLabel", wraplength=700).pack(anchor="w")
        
        return panel

    def _add_sms_mfa_panel(self, parent):
        """Add SMS MFA verification panel"""
        panel = Panel(parent, "📱 SMS Verification", padding=16)
        
        phone = USERS[self._mfa_user].get("phone", "")
        ttk.Label(panel.body, text=f"A 6-digit code will be sent to: {phone}", 
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 10))
        
        input_frame = ttk.Frame(panel.body)
        input_frame.pack(fill="x", pady=(0, 8))
        
        ttk.Label(input_frame, text="Verification Code:", style="Strong.TLabel").pack(side="left", padx=(0, 10))
        self.v_sms_code = tk.StringVar()
        ttk.Entry(input_frame, textvariable=self.v_sms_code, width=12).pack(side="left", padx=(0, 10))
        ttk.Button(input_frame, text="Send Code to Phone", command=self._send_sms_code).pack(side="left", padx=(0, 6))
        ttk.Button(input_frame, text="Verify", style="Primary.TButton", command=self._verify_sms_code).pack(side="left")
        
        self.v_sms_status = tk.StringVar(value="Click 'Send Code to Phone' to receive your verification code")
        ttk.Label(panel.body, textvariable=self.v_sms_status, style="Muted.TLabel", wraplength=700).pack(anchor="w")
        
        return panel
    
    def _add_biometric_mfa_panel(self, parent):
        """Add Biometric (facial recognition) MFA verification panel"""
        panel = Panel(parent, "🔒 Facial Recognition", padding=16)
        
        ttk.Label(panel.body, text="Face enrollment will begin when you check this option.", 
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 10))
        ttk.Label(panel.body, text="Ensure good lighting and keep your face centered in the camera.", 
                  style="Muted.TLabel", font=(UI_FONT, 9)).pack(anchor="w", pady=(0, 10))
        
        # Consent for enrolling from this panel (unchecked, like the facial-recognition screen's)
        self.v_mfa_biometric_consent = tk.BooleanVar(value=False)
        ttk.Checkbutton(panel.body, text="I consent to biometric data collection for authentication purposes",
                        variable=self.v_mfa_biometric_consent).pack(anchor="w", pady=(0, 10))
        
        button_frame = ttk.Frame(panel.body)
        button_frame.pack(fill="x", pady=(0, 8))
        
        ttk.Button(button_frame, text="Start Face Enrollment", command=self._start_mfa_face_enrollment).pack(side="left")
        ttk.Button(button_frame, text="Verify", style="Primary.TButton", command=self._verify_biometric_code).pack(side="left", padx=(10, 0))
        
        self.v_biometric_status = tk.StringVar(value="Ready to enroll")
        ttk.Label(panel.body, textvariable=self.v_biometric_status, style="Muted.TLabel", wraplength=700).pack(anchor="w")
        
        return panel

    def _send_email_code(self):
        """Send email verification code"""
        success, message = request_mfa_code(self._mfa_user, "email")
        self.v_email_status.set(message)
        if success:
            messagebox.showinfo("Email Sent", message, parent=self)

    def _send_sms_code(self):
        """Send SMS verification code"""
        success, message = request_mfa_code(self._mfa_user, "sms")
        self.v_sms_status.set(message)
        if success:
            messagebox.showinfo("SMS Sent", message, parent=self)

    def _verify_email_code(self):
        """Verify email code"""
        code = self.v_email_code.get().strip()
        success, message = verify_mfa_code(self._mfa_user, "email", code)
        self.v_email_status.set(message)
        if success:
            self._mfa_steps_completed.add("email")
            messagebox.showinfo("Email Verified", "[OK] Email verification successful!", parent=self)
            self._update_mfa_progress(USERS[self._mfa_user].get("mfa_methods", []))
        else:
            messagebox.showerror("Verification Failed", message, parent=self)

    def _verify_sms_code(self):
        """Verify SMS code"""
        code = self.v_sms_code.get().strip()
        success, message = verify_mfa_code(self._mfa_user, "sms", code)
        self.v_sms_status.set(message)
        if success:
            self._mfa_steps_completed.add("sms")
            messagebox.showinfo("SMS Verified", "[OK] SMS verification successful!", parent=self)
            self._update_mfa_progress(USERS[self._mfa_user].get("mfa_methods", []))
        else:
            messagebox.showerror("Verification Failed", message, parent=self)

    def _verify_totp_code(self):
        """Verify TOTP code"""
        code = self.v_totp_code.get().strip()
        # Use existing TOTP verification from engine
        try:
            # Verify TOTP matches
            user_data = USERS[self._mfa_user]
            totp_secret = user_data.get("totp", "")
            if not totp_secret:
                self.v_totp_status.set("TOTP not configured for this user")
                messagebox.showerror("Error", "TOTP not configured", parent=self)
                return
            
            # Simple TOTP validation (uses existing code validation)
            import hmac, struct
            secret_bytes = base64.b32decode(totp_secret + "=" * ((8 - len(totp_secret) % 8) % 8), casefold=True)
            counter = int(time.time() // 30)
            for offset in (0, -1, 1):  # Allow 30s clock skew
                msg = struct.pack(">Q", counter + offset)
                digest = hmac.new(secret_bytes, msg, hashlib.sha1).digest()
                o = digest[-1] & 0x0f
                token_int = struct.unpack(">I", digest[o:o+4])[0] & 0x7fffffff
                token = f"{token_int % 1000000:06d}"
                if code == token:
                    self._mfa_steps_completed.add("totp")
                    self.v_totp_status.set("[OK] TOTP verified successfully!")
                    messagebox.showinfo("TOTP Verified", "[OK] Authenticator code verified!", parent=self)
                    self._update_mfa_progress(USERS[self._mfa_user].get("mfa_methods", []))
                    return
            
            # Not the authenticator code: check the one-time code sent by email/SMS (valid 5 minutes, single use)
            channel = getattr(self, "_sent_otp_channel", None)
            if channel:
                ok, msg = verify_mfa_code(self._mfa_user, channel, code)
                if ok:
                    label = "email" if channel == "email" else ("WhatsApp" if getattr(self, "_otp_delivery_method", "") == "whatsapp" else "SMS")
                    self._mfa_steps_completed.add(channel)
                    self.v_totp_status.set(f"[OK] Code from {label} verified successfully!")
                    messagebox.showinfo("Code Verified", f"[OK] Verification code from {label} verified!", parent=self)
                    self._update_mfa_progress(USERS[self._mfa_user].get("mfa_methods", []))
                    return
                self.v_totp_status.set(msg)
                messagebox.showerror("Verification Failed", msg, parent=self)
                return
            
            self.v_totp_status.set("Invalid code. Please try again.")
            messagebox.showerror("Verification Failed", "Invalid authenticator code", parent=self)
        except Exception as e:
            self.v_totp_status.set(f"Error: {str(e)}")
            messagebox.showerror("Error", f"TOTP verification error: {str(e)}", parent=self)

    def _demo_totp_mfa(self):
        """Generate demo TOTP code"""
        try:
            self.v_totp_code.set(self.engine.demo_otp(self._mfa_user))
        except Exception as exc:
            messagebox.showerror("Demo code", str(exc), parent=self)
    
    def _resend_production_otp(self):
        """Resend TOTP code via email/SMS in production mode"""
        if DEMO:
            return  # This should not be called in demo mode
        
        try:
            sent, status = self._send_production_otp_code(resend=True)
            self.v_totp_status.set(status)
            if not sent:
                messagebox.showwarning("Resend Code", status, parent=self)
        
        except Exception as exc:
            logger.error(f"Error resending production OTP: {exc}")
            self.v_totp_status.set("[WARNING] Failed to resend code")
            messagebox.showerror("Resend Failed", f"Could not resend verification code: {exc}", parent=self)
    
    def _start_mfa_face_enrollment(self):
        """Start facial recognition enrollment from the biometric MFA panel (the facial-recognition screen uses _start_face_enrollment)"""
        # Prevent double-launch
        if self._face_worker_thread is not None and self._face_worker_thread.is_alive():
            logger.warning(f"[SIGNIN] Face enrollment already in progress for {self._mfa_user}")
            return
        
        # Check the panel's own consent box
        if not hasattr(self, 'v_mfa_biometric_consent') or not self.v_mfa_biometric_consent.get():
            messagebox.showerror("Consent Required",
                               "You must consent to biometric data collection before enrollment.",
                               parent=self)
            return
        
        messagebox.showinfo("Face Enrollment", 
                          "Face enrollment will be initiated.\nKeep your face centered and well-lit.", 
                          parent=self)
        self.v_biometric_status.set("Face enrollment in progress...")
        user = self._mfa_user
        
        # Run enrollment in separate thread
        def mfa_enroll_thread():
            try:
                # Record consent in USERS
                if user in USERS:
                    USERS[user]["biometric_consent_given"] = True
                    USERS[user]["biometric_consent_at"] = time.time()
                    _persist_users()
                
                success, message = enroll_face_interactive(user, consent_given=True)
                
                # Queue result for main thread
                self._face_progress_queue.put(("mfa_enrollment_result", success, message))
            
            except Exception as e:
                logger.error(f"Face enrollment error: {e}", exc_info=True)
                self._face_progress_queue.put(("mfa_enrollment_result", False, str(e)))
        
        self._drain_face_queue()
        self._face_worker_thread = threading.Thread(target=mfa_enroll_thread, daemon=True)
        self._face_worker_thread.start()
        
        # Start polling for results
        self._poll_face_progress()
    
    def _verify_biometric_code(self):
        """Verify biometric (facial recognition) authentication"""
        try:
            # Prevent double-launch
            if self._face_worker_thread is not None and self._face_worker_thread.is_alive():
                logger.warning(f"[SIGNIN] Face check already in progress for {self._mfa_user}")
                return
            
            user = self._mfa_user
            if not has_enrolled_face(user):
                self.v_biometric_status.set("No enrolled face yet: tick the consent box and click 'Start Face Enrollment' first")
                messagebox.showinfo("Face Enrollment Required",
                                    "Please enroll your face first: tick the consent box and click 'Start Face Enrollment'.",
                                    parent=self)
                return
            
            self.v_biometric_status.set("Opening camera for verification...")
            
            # Run verification in separate thread
            def mfa_verify_thread():
                try:
                    success, message = verify_face_with_liveness(user)
                    
                    # Queue result for main thread
                    self._face_progress_queue.put(("mfa_verification_result", success, message))
                
                except Exception as e:
                    logger.error(f"Face verification error: {e}", exc_info=True)
                    self._face_progress_queue.put(("mfa_verification_result", False, str(e)))
            
            self._drain_face_queue()
            self._face_worker_thread = threading.Thread(target=mfa_verify_thread, daemon=True)
            self._face_worker_thread.start()
            
            # Start polling for results
            self._poll_face_progress()
        except Exception as exc:
            messagebox.showerror("Biometric Failed", f"Face verification failed: {str(exc)}", parent=self)
    
    def _handle_mfa_face_result(self, kind, success, message):
        """Handle a biometric MFA panel result in main thread: only a success marks the factor"""
        step = "enrollment" if kind == "mfa_enrollment_result" else "verification"
        if success:
            logger.info(f"[SIGNIN] Biometric MFA face {step} successful for {self._mfa_user}")
            self._mfa_steps_completed.add("biometric")
            self._face_ok = True
            self.v_biometric_status.set(f"[OK] Face {step} successful!")
            messagebox.showinfo("Biometric Verified", f"[OK] Face {step} successful!", parent=self)
            self._update_mfa_progress(USERS[self._mfa_user].get("mfa_methods", []))
        else:
            logger.warning(f"[SIGNIN] Biometric MFA face {step} failed for {self._mfa_user}: {message}")
            self.v_biometric_status.set(f"⚠ Face {step} failed: {message}")
            messagebox.showerror("Biometric Failed", f"Face {step} failed: {message}", parent=self)
    
    def _drain_face_queue(self):
        """Discard results left in the face queue by an earlier worker whose poll was cancelled"""
        try:
            while True:
                self._face_progress_queue.get_nowait()
        except queue.Empty:
            pass
    
    def _deliver_production_otp(self, code):
        """Send code only to the delivery method chosen before the MFA screen (default email).
        Returns (sent, channel label); a False return or an exception from the sender counts as a failure."""
        user_record = USERS.get(self._mfa_user, {})
        use_sms = getattr(self, "_otp_delivery_method", "email") == "sms"
        channel = "SMS" if use_sms else "email"
        try:
            if use_sms:
                phone = user_record.get('phone')
                if not (phone and twilio_accounts()):
                    logger.warning(f"OTP SMS not sent to {self._mfa_user}: no phone number or Twilio not configured")
                    return False, channel
                return send_production_otp_sms(self._mfa_user, phone, code) is not False, channel
            email = user_record.get('email')
            if not (email and os.environ.get('ZTNA_SMTP_HOST')):
                logger.warning(f"OTP email not sent to {self._mfa_user}: no email address or SMTP not configured")
                return False, channel
            return send_production_otp_email(self._mfa_user, email, code) is not False, channel
        except Exception as e:
            logger.error(f"Failed to send production OTP via {channel}: {e}")
            return False, channel
    
    def _send_production_otp_code(self, resend=False):
        """Send a one-time code (valid 5 minutes, single use, 3 attempts) to the delivery method chosen before the MFA screen.
        A TOTP code is valid for only about 30 seconds, so a TOTP sent by email/SMS was usually 'invalid' on arrival.
        Returns (sent, status message)."""
        delivery = getattr(self, "_otp_delivery_method", "email")
        # WhatsApp delivers the phone (sms) factor: the code is stored and verified as "sms"
        channel = "sms" if delivery in ("sms", "whatsapp") else "email"
        label = "WhatsApp" if delivery == "whatsapp" else ("SMS" if channel == "sms" else "email")
        user = self._mfa_user
        if not resend:
            # Re-opening this screen must not send a second code (or trip the 60-second resend limit and its alert)
            with _MFA_CODE_LOCK:
                pending = dict(_MFA_CODES.get(user, {}).get(channel) or {})
            if pending.get("expires", 0) > time.time():
                self._sent_otp_channel = channel
                return True, f"[OK] A code was already sent via {label} and is still valid. Enter it below."
        ok, msg = request_mfa_code(user, channel, via="whatsapp" if delivery == "whatsapp" else None)
        if ok:
            self._sent_otp_channel = channel
            return True, f"[OK] Verification code sent via {label}. It is valid for {MFA_CODE_EXPIRY // 60} minutes."
        return False, f"[WARNING] Could not send the code via {label}: {msg}"
    
    def _auto_send_production_otp(self):
        """Automatically send a one-time code via email/SMS when MFA screen loads in production"""
        if DEMO:
            return
        
        try:
            sent, status = self._send_production_otp_code()
            if sent:
                logger.info(f"Production one-time code ready for {self._mfa_user}: {status}")
                self.v_totp_status.set(status)
            else:
                self.v_totp_status.set(f"{status} Enter the code from your authenticator app, or click 'Resend Code' to try again.")
        
        except Exception as exc:
            logger.error(f"Error auto-sending production OTP: {exc}")
            self.v_totp_status.set("[WARNING] Could not send the verification code. Enter the code from your authenticator app, or click 'Resend Code' to try again.")

    def _mfa_required_count(self, methods):
        """ZTNA_MFA_REQUIRED_COUNT capped at the user's number of methods, or None (every method required) when unset or invalid"""
        raw = os.environ.get("ZTNA_MFA_REQUIRED_COUNT", "").strip()
        if not raw:
            return None
        try:
            count = int(raw)
        except ValueError:
            count = 0
        if count < 1:
            logger.warning(f"Ignoring ZTNA_MFA_REQUIRED_COUNT={raw!r}: expected an integer of at least 1, so every MFA method is required")
            return None
        return min(count, len(methods))

    def _update_mfa_progress(self, required_methods):
        """Update progress indicator"""
        total = len(required_methods)
        completed = len(self._mfa_steps_completed)
        required = self._mfa_required_count(required_methods)
        if required is not None:  # a configured count: progress toward that many of the user's own methods
            total = required
            completed = min(len(self._mfa_steps_completed & set(required_methods)), required)
        self.v_mfa_progress.set(f"Progress: {completed}/{total} verification steps completed")

    def _complete_mfa(self):
        """Complete MFA and proceed to facial recognition (production) or sign-in (demo)"""
        required_methods = USERS[self._mfa_user].get("mfa_methods", ["totp"])
        required = self._mfa_required_count(required_methods)
        
        if required is not None:
            # A configured count: that many of the user's own methods must be verified
            done = len(self._mfa_steps_completed & set(required_methods))
            if done < required:
                more = required - done
                messagebox.showerror("Verification Incomplete",
                                     f"Please verify {more} more method{'s' if more > 1 else ''} before continuing "
                                     f"({done} of the {required} required are verified)",
                                     parent=self)
                return
        else:
            # Check all required methods are verified
            for method in required_methods:
                if method not in self._mfa_steps_completed:
                    messagebox.showerror("Verification Incomplete", 
                                       f"Please complete {method.upper()} verification before continuing", 
                                       parent=self)
                    return
        
        logger.info(f"[SIGNIN] MFA complete for {self._mfa_user}, proceeding to face recognition")
        
        # Production mode: Show facial recognition option (always show consent UI)
        if not DEMO:
            if self._face_ok:
                # The biometric MFA panel already checked the face: do not ask for it a second time
                logger.info(f"[SIGNIN] Face already verified during MFA for {self._mfa_user}")
                self._finalize_signin()
                return
            logger.info(f"[DEBUG] Production mode detected - showing facial recognition UI")
            self._show_facial_recognition()
        else:
            # Demo mode: Skip facial recognition, go straight to sign-in
            logger.info(f"[DEBUG] Demo mode detected - skipping facial recognition")
            self._finalize_signin()
    
    def _finalize_signin(self):
        """Final step: Submit sign-in request after all verifications"""
        logger.info(f"[SIGNIN] _finalize_signin called for {self._mfa_user}")
        
        # Check if face recognition was required and completed
        face_required = os.environ.get("ZTNA_FACE_REQUIRED", "1") == "1"
        if not DEMO and face_required and not self._face_ok and not USERS.get(self._mfa_user, {}).get("verification_exempt"):
            logger.error(f"[SIGNIN] BLOCKED: Face verification not completed for {self._mfa_user}")
            messagebox.showerror("Authentication Incomplete",
                               "Face verification must be completed before sign-in.\n\n"
                               "Please complete the facial recognition step.",
                               parent=self)
            return
        
        logger.info(f"[SIGNIN] All checks passed, generating TOTP for {self._mfa_user}")
        
        # All MFA steps completed - generate TOTP for the actual signin
        user_data = USERS[self._mfa_user]
        totp_secret = user_data.get("totp", "")
        
        # Generate current TOTP. Replay protection (totp_ok) refuses a 30-second window that was already used, e.g. by a
        # second sign-in within 30 seconds, which failed as "Authentication failed": use the next window in that case.
        try:
            counter = int(time.time() // 30)
            with LOCK: last_used = LAST_TOTP.get(self._mfa_user, -1)
            if counter <= last_used:
                counter = last_used + 1
            if counter > int(time.time() // 30) + 1:
                messagebox.showwarning("Sign in", "Please wait 30 seconds, then press 'Complete Sign-in' again.", parent=self)
                return
            otp = totp(totp_secret, counter * 30)
        except Exception as e:
            logger.error(f"[SIGNIN] Failed to generate TOTP: {e}")
            messagebox.showerror("Error", f"Failed to generate authentication code: {e}", parent=self)
            return
        
        logger.info(f"[SIGNIN] Submitting sign-in request for {self._mfa_user}")
        
        # Submit sign-in request
        ok, res = self.engine.request_signin(self._mfa_user, self._mfa_password, otp, self._mfa_device, self._mfa_location)
        if ok:
            logger.info(f"[SIGNIN] Sign-in request submitted successfully for {self._mfa_user}")
            self.request_id = res  # request_signin returns (True, request_id) or (False, message)
            self.app.refresh_hub()
            self._show_waiting()
        else:
            logger.error(f"[SIGNIN] Sign-in request failed for {self._mfa_user}: {res}")
            messagebox.showerror("Sign-in failed", res, parent=self)
    
    def _show_facial_recognition(self):
        """Step 3 (Production only): Facial recognition with liveness detection"""
        logger.info(f"[SIGNIN] Face recognition step starting for user: {self._mfa_user}")
        
        self._clear(); self.title("ZTNA Access Workspace — Facial Recognition")
        self.unbind("<Return>")
        
        name, title, _dept = _person(self._mfa_user)
        self._band("Facial Recognition", f"{name} ({self._mfa_user})")
        
        wrap = ttk.Frame(self, padding=(30, 22)); wrap.pack(fill="both", expand=True)
        
        # Check if face required
        face_required = os.environ.get("ZTNA_FACE_REQUIRED", "1") == "1"
        
        # Check camera availability
        camera_available = is_face_recognition_available()
        
        if not camera_available and face_required:
            # Camera not available and face is required - block sign-in
            ttk.Label(wrap, text="⚠️ Camera Not Available", 
                      font=(UI_FONT, 14, "bold"), foreground="red").pack(anchor="w", pady=(0, 20))
            
            ttk.Label(wrap, text="Facial recognition is required for sign-in, but the camera is not available.\n\n"
                                "Possible reasons:\n"
                                "• Camera not connected or not detected\n"
                                "• Camera in use by another application\n"
                                "• Required dependencies not installed (opencv-python, mediapipe)\n"
                                "• Face recognition models not downloaded\n\n"
                                "Please resolve the issue and try again.",
                      style="Muted.TLabel", wraplength=700).pack(anchor="w", pady=(0, 20))
            
            ttk.Separator(wrap).pack(fill="x", pady=(10, 14))
            actions = ttk.Frame(wrap); actions.pack(fill="x")
            ttk.Button(actions, text="← Back to Login", command=self._show_login).pack(side="left")
            ttk.Button(actions, text="Retry", style="Primary.TButton", 
                      command=self._show_facial_recognition).pack(side="right")
            return
        
        # Check if user has enrolled face
        enrolled = has_enrolled_face(self._mfa_user)
        
        if not enrolled:
            # First-time setup: enrollment required
            logger.info(f"[SIGNIN] First-time face enrollment required for {self._mfa_user}")
            
            ttk.Label(wrap, text="👤 First-Time Face Enrollment Required", 
                      font=(UI_FONT, 14, "bold")).pack(anchor="w", pady=(0, 20))
            
            ttk.Label(wrap, text="To complete your sign-in, you need to enroll your face for biometric authentication.\n\n"
                                "This is a one-time setup that takes about 20-30 seconds.",
                      style="Muted.TLabel", wraplength=700).pack(anchor="w", pady=(0, 20))
            
            # Biometric consent (required)
            consent_frame = ttk.Frame(wrap, relief="solid", borderwidth=1, padding=10)
            consent_frame.pack(fill="x", pady=(0, 20))
            
            self.v_biometric_consent = tk.BooleanVar(value=False)
            ttk.Checkbutton(consent_frame, 
                           text="I consent to biometric data collection for authentication purposes", 
                           variable=self.v_biometric_consent).pack(anchor="w", pady=2)
            
            ttk.Label(consent_frame, 
                     text="Your facial biometric data will be stored securely and used only for authentication.\n"
                          "It will never be shared with third parties.",
                     style="Muted.TLabel", font=(UI_FONT, 8)).pack(anchor="w", pady=(5, 0))
            
            # Progress display
            self.v_face_status = tk.StringVar(value="Check the consent box above to begin enrollment")
            ttk.Label(wrap, textvariable=self.v_face_status, style="Muted.TLabel", 
                     wraplength=700).pack(anchor="w", pady=(0, 20))
            
            # Actions
            ttk.Separator(wrap).pack(fill="x", pady=(10, 14))
            actions = ttk.Frame(wrap); actions.pack(fill="x")
            
            if not face_required:
                ttk.Button(actions, text="Skip for Now", 
                          command=self._skip_facial_recognition_with_audit).pack(side="left", padx=10)
            
            self.enroll_btn = ttk.Button(actions, text="Start Enrollment", style="Primary.TButton", 
                      command=self._start_face_enrollment, state="disabled")
            self.enroll_btn.pack(side="right")
            
            # Enable enrollment button when consent is given AND camera available
            def on_consent_change():
                if self.v_biometric_consent.get():
                    if camera_available:
                        self.enroll_btn.configure(state="normal")
                        self.v_face_status.set("Click 'Start Enrollment' to begin")
                    else:
                        self.enroll_btn.configure(state="disabled")
                        self.v_face_status.set("Camera not available - please connect camera and retry")
                else:
                    self.enroll_btn.configure(state="disabled")
                    self.v_face_status.set("Check the consent box above to begin enrollment")
            
            self.v_biometric_consent.trace_add("write", lambda *args: on_consent_change())
        
        else:
            # User already enrolled: verification required
            logger.info(f"[SIGNIN] Face verification required for {self._mfa_user}")
            
            ttk.Label(wrap, text="🔐 Identity Verification", 
                      font=(UI_FONT, 14, "bold")).pack(anchor="w", pady=(0, 20))
            
            ttk.Label(wrap, text="Please verify your identity using facial recognition.\n\n"
                                "You will be asked to complete random liveness challenges.",
                      style="Muted.TLabel", wraplength=700).pack(anchor="w", pady=(0, 20))
            
            # Progress display
            self.v_face_status = tk.StringVar(value="Click 'Start Verification' when ready")
            ttk.Label(wrap, textvariable=self.v_face_status, style="Muted.TLabel", 
                     wraplength=700).pack(anchor="w", pady=(0, 20))
            
            # Actions
            ttk.Separator(wrap).pack(fill="x", pady=(10, 14))
            actions = ttk.Frame(wrap); actions.pack(fill="x")
            
            if not face_required:
                ttk.Button(actions, text="Skip Verification", 
                          command=self._skip_facial_recognition_with_audit).pack(side="left", padx=10)
            
            ttk.Button(actions, text="Start Verification", style="Primary.TButton", 
                      command=self._start_face_verification).pack(side="right")
    
    def _skip_facial_recognition_with_audit(self):
        """Skip facial recognition with audit logging"""
        result = messagebox.askyesno(
            "Skip Facial Recognition",
            "Are you sure you want to skip facial recognition?\n\n"
            "• This will be logged in the audit trail\n"
            "• Your account may be flagged for review\n"
            "• You can enroll your face later from Settings\n\n"
            "Skip facial recognition now?",
            parent=self
        )
        
        if result:
            logger.warning(f"[SIGNIN] Face recognition skipped by {self._mfa_user}")
            
            # Audit log the skip, only once the employee has confirmed it
            try:
                audit(user=self._mfa_user, device=self._mfa_device, resource="face-verification", 
                      decision="DENY", reasons=["Face verification skipped by user"])
            except Exception as e:
                logger.error(f"Failed to audit face skip: {e}")
            
            # Set face_ok to False (skipped, not completed)
            self._face_ok = False
            self._finalize_signin()
    
    def _start_face_enrollment(self):
        """Start facial recognition enrollment process"""
        # Prevent double-launch
        if self._face_worker_thread is not None and self._face_worker_thread.is_alive():
            logger.warning(f"[SIGNIN] Face enrollment already in progress for {self._mfa_user}")
            return
        
        # Check consent
        if not hasattr(self, 'v_biometric_consent') or not self.v_biometric_consent.get():
            messagebox.showerror("Consent Required", 
                               "You must consent to biometric data collection before enrollment.",
                               parent=self)
            return
        
        self.v_face_status.set("Opening camera for enrollment...")
        self.update()
        
        logger.info(f"[SIGNIN] Starting face enrollment for {self._mfa_user}")
        
        # Run enrollment in separate thread
        def enroll_thread():
            try:
                # Record consent in USERS
                if self._mfa_user in USERS:
                    USERS[self._mfa_user]["biometric_consent_given"] = True
                    USERS[self._mfa_user]["biometric_consent_at"] = time.time()
                    _persist_users()
                
                success, message = enroll_face_interactive(self._mfa_user, consent_given=True)
                
                # Queue result for main thread
                self._face_progress_queue.put(("enrollment_result", success, message))
            
            except Exception as e:
                logger.error(f"Face enrollment error: {e}", exc_info=True)
                self._face_progress_queue.put(("enrollment_result", False, str(e)))
        
        self._drain_face_queue()
        self._face_worker_thread = threading.Thread(target=enroll_thread, daemon=True)
        self._face_worker_thread.start()
        
        # Start polling for results
        self._poll_face_progress()
    
    def _poll_face_progress(self):
        """Poll face progress queue from main thread"""
        try:
            while True:
                msg_type, *args = self._face_progress_queue.get_nowait()
                
                if msg_type == "enrollment_result":
                    success, message = args
                    self._handle_enrollment_result(success, message)
                    return
                
                elif msg_type == "verification_result":
                    success, message = args
                    self._handle_verification_result(success, message)
                    return
                
                elif msg_type in ("mfa_enrollment_result", "mfa_verification_result"):
                    success, message = args
                    self._handle_mfa_face_result(msg_type, success, message)
                    return
        
        except queue.Empty:
            # Queue empty, check again in 100ms
            self._schedule("face_poll", 100, self._poll_face_progress)
    
    def _handle_enrollment_result(self, success, message):
        """Handle enrollment result in main thread"""
        if success:
            logger.info(f"[SIGNIN] Face enrollment successful for {self._mfa_user}")
            self.v_face_status.set(f"✓ Enrollment successful! {message}")
            self._face_ok = True
            
            # Proceed to finalize (no second verification needed after enrollment)
            self._schedule("finalize", 1000, self._finalize_signin)
        else:
            logger.warning(f"[SIGNIN] Face enrollment failed for {self._mfa_user}: {message}")
            self.v_face_status.set(f"⚠ Enrollment failed: {message}")
            messagebox.showerror("Enrollment Failed", 
                               f"Face enrollment failed: {message}\n\nPlease try again.", 
                               parent=self)
    
    def _start_face_verification(self):
        """Start facial recognition verification with liveness checks"""
        # Prevent double-launch
        if self._face_worker_thread is not None and self._face_worker_thread.is_alive():
            logger.warning(f"[SIGNIN] Face verification already in progress for {self._mfa_user}")
            return
        
        self.v_face_status.set("Opening camera for verification...")
        self.update()
        
        logger.info(f"[SIGNIN] Starting face verification for {self._mfa_user}")
        
        # Run verification in separate thread
        def verify_thread():
            try:
                success, message = verify_face_with_liveness(self._mfa_user)
                
                # Queue result for main thread
                self._face_progress_queue.put(("verification_result", success, message))
            
            except Exception as e:
                logger.error(f"Face verification error: {e}", exc_info=True)
                self._face_progress_queue.put(("verification_result", False, str(e)))
        
        self._drain_face_queue()
        self._face_worker_thread = threading.Thread(target=verify_thread, daemon=True)
        self._face_worker_thread.start()
        
        # Start polling for results
        self._poll_face_progress()
    
    def _handle_verification_result(self, success, message):
        """Handle verification result in main thread"""
        if success:
            logger.info(f"[SIGNIN] Face verification successful for {self._mfa_user}")
            self.v_face_status.set(f"✓ Identity verified! {message}")
            self._face_ok = True
            
            # Proceed to finalize
            self._schedule("finalize", 1000, self._finalize_signin)
        else:
            logger.warning(f"[SIGNIN] Face verification failed for {self._mfa_user}: {message}")
            self.v_face_status.set(f"⚠ Verification failed: {message}")
            messagebox.showerror("Verification Failed", 
                               f"Face verification failed: {message}\n\n"
                               "Please try again or contact your administrator.", 
                               parent=self)

    def _demo_otp(self):
        user = self.v_user.get().strip()
        try: self.v_otp.set(self.engine.demo_otp(user))
        except Exception as exc: messagebox.showerror("Demo code", str(exc), parent=self)

    def _submit(self):
        user, dev = self.v_user.get().strip(), self.v_dev.get().strip()
        if not user or not dev:
            messagebox.showerror("Sign in", "Choose an employee account that has a registered device.", parent=self); return
        _save_gui_preferences({"username": user, "device": dev, "location": self.v_loc.get()})
        ok, res = self.engine.request_signin(user, self.v_pass.get(), self.v_otp.get().strip(), dev, self.v_loc.get())
        if not ok:
            messagebox.showerror("Sign-in request failed", res, parent=self); return
        self.unbind("<Return>")
        self.request_id = res
        self.app.refresh_hub()
        self._show_waiting()

    # ---- waiting for the manager
    def _show_waiting(self):
        self._clear(); self.title("ZTNA Access Workspace — Waiting for approval")
        try: row = get_signin_request(self.request_id) or {}
        except StateStoreError: row = {}
        self._band("Waiting for manager approval", "")
        wrap = ttk.Frame(self, padding=(30, 26)); wrap.pack(fill="both", expand=True)
        panel = Panel(wrap, "Sign-in request", padding=24); panel.pack(pady=4)
        body = panel.body
        self.v_wait = tk.StringVar(value="Waiting for a manager to review your request…")
        ttk.Label(body, textvariable=self.v_wait, style="Section.TLabel", wraplength=520).pack(anchor="w")
        bar = ttk.Progressbar(body, mode="indeterminate", length=520, style="Blue.Horizontal.TProgressbar")
        bar.pack(fill="x", pady=(14, 14)); bar.start(14)
        info = ttk.Frame(body); info.pack(fill="x")
        name, title, _dept = _person(row.get("user", ""))
        for i, (k, v) in enumerate((("Request ID", self.request_id), ("Employee", f"{name} ({row.get('user','')})"),
                                    ("Device", row.get("device", "")), ("Connection", row.get("location", "")),
                                    ("Submitted", _fmt_ts(row.get("ts"))))):
            ttk.Label(info, text=k, style="Strong.TLabel").grid(row=i, column=0, sticky="w", padx=(0, 18), pady=3)
            ttk.Label(info, text=v).grid(row=i, column=1, sticky="w", pady=3)
        self.v_elapsed = tk.StringVar()
        ttk.Label(body, textvariable=self.v_elapsed, style="Muted.TLabel").pack(anchor="w", pady=(12, 0))
        ttk.Separator(body).pack(fill="x", pady=14)
        ttk.Button(body, text="Cancel request", command=self._cancel_request).pack(anchor="w")
        self._poll()

    def _cancel_request(self):
        if self.request_id:
            try: cancel_signin_request(self.request_id)
            except StateStoreError: messagebox.showwarning("Cancel request", "The request could not be cancelled right now (database unavailable). It will expire on its own.", parent=self)
        self.app.refresh_hub(); self._show_login()

    def _poll(self):
        try: row = get_signin_request(self.request_id) if self.request_id else None
        except StateStoreError:                    # a transient database error must not end the loop: keep waiting and retry
            self.v_elapsed.set("Cannot reach the sign-in service right now; retrying…")
            self._schedule("poll", 2000, self._poll); return
        if not row:
            messagebox.showwarning("Sign-in request not found",
                                   "Your sign-in request could not be found, so it can no longer be approved. Please sign in again.",
                                   parent=self)
            self._show_login(); return
        st = row["status"]
        if st == "pending":
            self.v_elapsed.set(f"Waiting {int(time.time() - row['ts'])} s · requests expire after {SIGNIN_REQUEST_TTL // 60} minutes")
            self._schedule("poll", 1000, self._poll); return
        if st == "approved":
            ok, msg = self.engine.complete_signin(self.request_id)
            self.app.refresh_hub()
            if ok: self._show_workspace()
            elif "temporarily unavailable" in msg:                 # the approval is still valid: retry rather than throw it away
                self.v_elapsed.set(msg); self._schedule("poll", 2000, self._poll)
            else:
                messagebox.showerror("Sign-in", msg, parent=self); self._show_login()
            return
        text = {"denied": "A manager denied your sign-in request.", "expired": "Your request expired before a manager answered.",
                "cancelled": "This sign-in request was cancelled."}.get(st, f"Request ended: {st}")
        if st == "denied" and row.get("note"): text += f"\n\nManager note: {row['note']}"
        messagebox.showwarning("Sign-in not approved", text, parent=self)
        self._show_login()

    # ---- workspace
    def _show_workspace(self):
        """Display employee workspace with available resources after successful sign-in"""
        self._session_warning_shown = False                       # a new session: the "about to expire" prompt may show again
        self._clear()
        sid, sess = self.engine.session
        user = sess["user"]; name, title, dept = _person(user); role = USERS[user].get("role", "employee")
        self.title(f"ZTNA Access Workspace — {name}")
        right = self._band(f"Welcome, {name}", f"{title} · {dept} · Role: {role.upper()} · Device: {sess['device']} · Connection: {sess['location']}")
        ttk.Button(right, text="Sign out", style="Ghost.TButton", command=self._sign_out).pack()
        page = ScrollFrame(self); page.pack(fill="both", expand=True)
        body = page.body; body.configure(padding=(26, 20))
        # status tiles
        tiles = ttk.Frame(body); tiles.pack(fill="x", pady=(0, 18))
        self.v_tiles = {k: tk.StringVar() for k in ("score", "left", "mfa")}
        for i, (label, key) in enumerate((("Device trust", "score"), ("Session time left", "left"), ("Last MFA", "mfa"))):
            p = Panel(tiles, label, padding=(14, 10)); p.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            tiles.columnconfigure(i, weight=1, uniform="tile")
            ttk.Label(p.body, textvariable=self.v_tiles[key], style="Big.TLabel").pack(anchor="w")
        ttk.Label(body, text="Applications", style="Section.TLabel").pack(anchor="w", pady=(0, 10))
        grid = ttk.Frame(body); grid.pack(fill="x")
        self.resource_access_buttons = {}
        names = sorted(RESOURCES, key=lambda r: (not (rbac_allows(user, r) and segment_allows(user, r)), r))
        for c in range(3): grid.columnconfigure(c, weight=1, uniform="res")
        for idx, res in enumerate(names):
            assigned = rbac_allows(user, res) and segment_allows(user, res)
            p = Panel(grid, _res_title(res), padding=(14, 10))
            p.grid(row=idx // 3, column=idx % 3, sticky="nsew", padx=5, pady=5)
            ttk.Label(p.body, text=RESOURCES[res]["desc"], wraplength=215, justify="left").pack(anchor="w")
            ttk.Label(p.body, text="ASSIGNED TO YOUR ROLE" if assigned else "NOT ASSIGNED TO YOUR ROLE",
                      style="Accent.TLabel" if assigned else "Muted.TLabel").pack(anchor="w", pady=(0, 8))
            if assigned:
                btn = ttk.Button(p.body, text="Request access", style="Primary.TButton", command=lambda r=res: self._request(r))
            else:
                btn = ttk.Button(p.body, text="Request temporary exception", command=lambda r=res: self._request_exception(r))
            btn.pack(anchor="w")
            self.resource_access_buttons[res] = btn
        # decision output
        out = Panel(body, "Access decision", padding=12); out.pack(fill="x", pady=(18, 0))
        self.out = tk.Text(out.body, height=13, wrap="word", font=("Consolas", 10), background=WHITE, foreground=BLUE_TEXT,
                           relief="flat", bd=0, highlightthickness=0, padx=10, pady=8, selectbackground=BLUE_LINE)
        sb = ttk.Scrollbar(out.body, orient="vertical", command=self.out.yview); self.out.configure(yscrollcommand=sb.set)
        self.out.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        self.out.tag_configure("allow", background=BLUE, foreground=WHITE, font=("Consolas", 11, "bold"), spacing1=4, spacing3=4)
        self.out.tag_configure("stepup", background=BLUE_LINE, foreground=BLUE_DARK, font=("Consolas", 11, "bold"), spacing1=4, spacing3=4)
        self.out.tag_configure("deny", background=BLUE_DARK, foreground=WHITE, font=("Consolas", 11, "bold"), spacing1=4, spacing3=4)
        self.out.tag_configure("head", foreground=BLUE_DARK, font=("Consolas", 10, "bold"))
        self._write_out([("Choose an application above and press “Request access”. The decision and its reasons appear here.", "")])
        # Employee-only activity view: show only this identity's own recent events.
        activity = Panel(body, "My activity", padding=12); activity.pack(fill="x", pady=(14, 4))
        self.my_activity = tk.Text(activity.body, height=5, wrap="word", font=(UI_FONT, 9), background=WHITE, foreground=BLUE_TEXT, relief="flat", bd=0, highlightthickness=0)
        self.my_activity.pack(fill="x")
        own_events = [e for e in list(LOG) if e.get("user") == user][:12]
        if own_events:
            self.my_activity.insert("1.0", "\n".join(f"{_fmt_ts(e.get('ts'))} · {e.get('resource','')} · {e.get('decision','')} · {', '.join(map(str, e.get('reasons', [])))[:160]}" for e in own_events))
        else: self.my_activity.insert("1.0", "Your recent access and audit events will appear here.")
        self.my_activity.configure(state="disabled")
        # step-up
        step = Panel(body, "Step-up verification", padding=12); step.pack(fill="x", pady=(14, 4))
        self.v_step = tk.StringVar()
        ttk.Button(step.body, text="Verify MFA", style="Primary.TButton", command=self._stepup).pack(side="right")
        b2 = ttk.Button(step.body, text="Generate code", command=self._step_demo); b2.pack(side="right", padx=8)
        if not DEMO_OTP: b2.state(["disabled"])
        ttk.Entry(step.body, textvariable=self.v_step, width=11).pack(side="right")
        self._tick()

    def _write_out(self, segments):
        if not self.out.winfo_exists(): return
        self.out.configure(state="normal"); self.out.delete("1.0", "end")
        for text, tag in segments: self.out.insert("end", text, tag)
        self.out.configure(state="disabled")

    def _request_exception(self, res):
        reason = simpledialog.askstring("Request temporary access", f"Why do you need temporary access to {_res_title(res)}?\nInclude a short business justification:", parent=self)
        if not reason or not reason.strip(): return
        try:
            rid = create_access_exception_request(self.engine.user, self.engine.device, res, reason.strip())
            messagebox.showinfo("Request submitted", f"Your temporary access request ({rid}) was sent to the ZTNA manager. It does not grant access until approved.", parent=self)
        except (ValueError, StateStoreError, AuditFull, AuditTamper) as exc:
            messagebox.showerror("Request not submitted", str(exc), parent=self)

    def _request(self, res):
        result = self.engine.access(res)
        verdict, headline, lines, _tips = explain_decision(res, result)
        tag = {"ALLOW": "allow", "STEPUP": "stepup"}.get(verdict, "deny")
        seg = [(f" {headline} \n", tag),
               (f"\nApplication: {RESOURCES.get(res, {}).get('desc', res)}\nNetwork segment: {result.get('segment', SEGMENTS.get(res, '-'))}"
                f"   Risk: {result.get('risk', 'n/a')}/100   Device: {result.get('device', self.engine.device or '-')}\n", "")]
        if verdict == "ALLOW":
            pv = result.get("preview") or {}
            seg.append((f"\n{pv.get('title', '')}\n", "head"))
            cols, rows = list(pv.get("columns", ())), [list(map(str, r)) for r in pv.get("rows", ())]
            if cols:
                widths = [max(len(str(x)) for x in col) for col in zip(cols, *rows)]
                fmt = lambda r: "  " + "   ".join(str(v).ljust(w) for v, w in zip(r, widths)) + "\n"
                seg.append((fmt(cols), "head")); seg.extend((fmt(r), "") for r in rows)
            if result.get("upstream_error"): seg.append(("\nThe configured upstream is currently unavailable.\n", ""))
        self._write_out(seg)
        if verdict == "STEPUP":
            messagebox.showinfo("Extra verification needed", "Verify a fresh authenticator code in Step-up verification, then request access again.", parent=self)

    @staticmethod
    def _tips(result):
        err = str(result.get("error", ""))
        if err in ("session revoked", "session expired", "authentication required"): return ["Sign out and request sign-in again."]
        if result.get("decision") == "STEPUP": return ["Verify a fresh code under Step-up verification, then request access again."]
        tips = []
        for t in map(str, result.get("reasons", [])):
            if t.startswith(("RBAC", "micro-segmentation")): s = "This application is not part of your role. Ask your manager if you need it."
            elif t.startswith(("posture", "corporate-managed")): s = "Your device does not meet this application's health rules. Ask a ZTNA manager to review it."
            elif t.startswith("outside allowed hours"): s = "Try again during the allowed hours shown on the application card."
            elif t.startswith("location"): s = "Sign in again from an allowed connection (see the application card)."
            elif t.startswith("MFA older"): s = "Verify a fresh code under Step-up verification, then request access again."
            elif t.startswith("risk score"): s = "Risk is too high right now. Ask a ZTNA manager to review your session."
            else: continue
            if s not in tips: tips.append(s)
        return tips

    def _step_demo(self):
        try: self.v_step.set(self.engine.demo_otp(self.engine.user))
        except Exception as exc: messagebox.showerror("Demo code", str(exc), parent=self)

    def _stepup(self):
        ok, msg = self.engine.stepup(self.v_step.get().strip())
        if ok: messagebox.showinfo("MFA verified", "Fresh MFA recorded. Request the application again.", parent=self)
        else: messagebox.showerror("MFA verification failed", msg, parent=self)

    def _tick(self):
        """Live tiles; also notices when a manager revoked the session or it expired."""
        if not self.engine.session: return
        sid, sess = self.engine.session
        with LOCK: alive = sid in SESSIONS
        now = time.time()
        if not alive or sess["exp"] <= now or sess["abs_exp"] <= now:
            why = "A manager ended your session." if not alive else "Your session expired."
            self.engine.logout(); self.app.refresh_hub()
            messagebox.showwarning("Signed out", why + " Request sign-in again to continue.", parent=self)
            self._show_login(); return
        if sess.get("device") in BLOCKED_DEVICES:
            self.engine.logout(); self.app.refresh_hub()
            messagebox.showwarning("Device blocked", "The manager blocked this device. Your session has ended.", parent=self)
            self._show_login(); return
        remaining = max(0, int(sess["exp"] - now))
        if remaining <= 120 and remaining > 0 and not self._session_warning_shown:
            self._session_warning_shown = True
            if messagebox.askyesno("Session expiring", f"Your session expires in {remaining} seconds. Verify MFA now to extend it?", parent=self):
                code = simpledialog.askstring("Fresh MFA required", "Enter your current authenticator code:", parent=self)
                if code:
                    ok, msg = self.engine.stepup(code.strip())
                    if not ok: messagebox.showwarning("Session not extended", msg, parent=self)
                    else: self._session_warning_shown = False
        for resource, button in getattr(self, "resource_access_buttons", {}).items():
            assigned = rbac_allows(sess["user"], resource) and segment_allows(sess["user"], resource)
            if assigned:
                button.configure(text="Request access", command=lambda r=resource: self._request(r), style="Primary.TButton")
            else:
                button.configure(text="Request temporary exception", command=lambda r=resource: self._request_exception(r), style="TButton")
        self.v_tiles["score"].set(f"{posture(sess['device'])}/100")
        self.v_tiles["left"].set(f"{max(0, int(sess['exp'] - now))} s")
        self.v_tiles["mfa"].set(f"{int(now - sess['mfa_at'])} s ago")
        self._schedule("tick", 1000, self._tick)

    def _sign_out(self):
        try: self.engine.logout()
        finally:
            self.app.refresh_hub(); self._show_login()
    
    def _handle_remote_notification(self, event_data):
        """
        Handle cross-device notification from NotificationClient.
        
        This is called from the notification client's background thread when
        an event is broadcast from another device. We need to trigger a refresh
        on the Tk main thread.
        """
        try:
            kind = event_data.get('kind', '')
            
            # Refresh for alert events that might affect employee
            if kind.startswith(("alert-", "sessions-", "device-", "stepup-")):
                # Schedule refresh on main thread
                if self.winfo_exists():
                    self.after(0, self._safe_refresh_session)
                    logger.debug(f"Remote notification received (employee): {kind}")
        except Exception as e:
            logger.error(f"Error handling remote notification (employee): {e}")
    
    def _refresh_session(self):
        """Re-run the live session check now (_tick then reschedules itself every second)"""
        self._schedule("tick", 0, self._tick)
    
    def _safe_refresh_session(self):
        """Safe session refresh wrapper that handles exceptions"""
        try:
            if self.winfo_exists() and self.engine.session:
                # Refresh session-related UI elements
                self._refresh_session()
        except Exception as e:
            logger.warning(f"Session refresh error: {e}", exc_info=True)

    def close(self):
        # Stop notification client
        if hasattr(self, 'notification_client'):
            try:
                self.notification_client.stop()
            except Exception as e:
                logger.warning(f"Error stopping notification client (employee): {e}")
        
        try:
            if self.request_id and not self.engine.session: cancel_signin_request(self.request_id)
            if self.engine.session: self.engine.logout()
        except Exception: pass
        super().close(); self.app.refresh_hub()
