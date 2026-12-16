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
        
        if not user or not dev:
            messagebox.showerror("Sign in", "Choose an employee account that has a registered device.", parent=self); return
        
        # Verify password
        if user not in USERS:
            messagebox.showerror("Sign in", "Invalid username or password", parent=self); return
        
        user_data = USERS[user]
        pw_data = user_data.get("pw", {})
        if not _pw_matches(password, pw_data):
            messagebox.showerror("Sign in", "Invalid username or password", parent=self); return
        
        # Save credentials for later steps
        self._mfa_user = user
        self._mfa_password = password
        self._mfa_device = dev
        self._mfa_location = loc
        _save_gui_preferences({"username": user, "device": dev, "location": loc})
        
        # Check which MFA methods are required
        mfa_methods = user_data.get("mfa_methods", ["totp"])
        
        # Production mode: Show OTP delivery method choice before MFA
        if not DEMO and "totp" in mfa_methods:
            self._show_otp_delivery_choice(mfa_methods)
        else:
            # Demo mode or no TOTP: Go directly to MFA verification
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
        """Show MFA verification screen with all required methods"""
        self._clear(); self.title("ZTNA Access Workspace — Multi-Factor Authentication")
        self.unbind("<Return>")
        
        name, title, _dept = _person(self._mfa_user)
        self._band("Multi-Factor Authentication", f"{name} ({self._mfa_user})")
        
        wrap = ttk.Frame(self, padding=(30, 22)); wrap.pack(fill="both", expand=True)
        
        # Header
        ttk.Label(wrap, text="Please complete all verification steps below", 
                  font=(UI_FONT, 12, "bold")).pack(anchor="w", pady=(0, 20))
        
        # Email MFA
        if "email" in mfa_methods:
            self._add_email_mfa_panel(wrap)
        
        # TOTP MFA
        if "totp" in mfa_methods:
            self._add_totp_mfa_panel(wrap)
            # In production mode, automatically send TOTP code via email/SMS
            if not DEMO:
                self.after(100, self._auto_send_production_otp)
        
        # SMS MFA
        if "sms" in mfa_methods:
            self._add_sms_mfa_panel(wrap)
        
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

    def _add_email_mfa_panel(self, parent):
        """Add Email MFA verification panel"""
        panel = Panel(parent, "📧 Email Verification", padding=16)
        panel.pack(fill="x", pady=(0, 14))
        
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

    def _add_totp_mfa_panel(self, parent):
        """Add TOTP MFA verification panel"""
        panel = Panel(parent, "🔐 Authenticator App (TOTP)", padding=16)
        panel.pack(fill="x", pady=(0, 14))
        
        # In production mode, offer to send TOTP code via email/SMS
        if not DEMO:
            ttk.Label(panel.body, text="A verification code has been sent to your registered email and phone.", 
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

    def _add_sms_mfa_panel(self, parent):
        """Add SMS MFA verification panel"""
        panel = Panel(parent, "📱 SMS Verification", padding=16)
        panel.pack(fill="x", pady=(0, 14))
        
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
            user_record = USERS.get(self._mfa_user, {})
            email = user_record.get('email')
            phone = user_record.get('phone')
            
            # Generate TOTP code
            import pyotp
            secret = user_record.get('totp', '')
            if not secret:
                self.v_totp_status.set("[WARNING] No TOTP secret configured for this user")
                return
            
            totp = pyotp.TOTP(secret)
            code = totp.now()
            
            # Send via email and SMS
            sent_via = []
            
            # Send via email
            if email and os.environ.get('ZTNA_SMTP_HOST'):
                try:
                    send_production_otp_email(self._mfa_user, email, code)
                    sent_via.append("email")
                except Exception as e:
                    logger.error(f"Failed to send OTP email: {e}")
            
            # Send via SMS
            if phone and os.environ.get('TWILIO_ACCOUNT_SID'):
                try:
                    send_production_otp_sms(self._mfa_user, phone, code)
                    sent_via.append("SMS")
                except Exception as e:
                    logger.error(f"Failed to send OTP SMS: {e}")
            
            if sent_via:
                self.v_totp_status.set(f"[OK] Verification code resent via {' and '.join(sent_via)}")
            else:
                self.v_totp_status.set("[WARNING] Could not send code - email/SMS not configured")
        
        except Exception as exc:
            logger.error(f"Error resending production OTP: {exc}")
            self.v_totp_status.set("[WARNING] Failed to resend code")
            messagebox.showerror("Resend Failed", f"Could not resend verification code: {exc}", parent=self)
    
    def _auto_send_production_otp(self):
        """Automatically send TOTP code via email/SMS when MFA screen loads in production"""
        if DEMO:
            return
        
        try:
            user_record = USERS.get(self._mfa_user, {})
            email = user_record.get('email')
            phone = user_record.get('phone')
            
            # Generate TOTP code
            import pyotp
            secret = user_record.get('totp', '')
            if not secret:
                logger.warning(f"No TOTP secret for user {self._mfa_user}")
                return
            
            totp = pyotp.TOTP(secret)
            code = totp.now()
            
            # Send via email and SMS
            sent_via = []
            
            # Send via email
            if email and os.environ.get('ZTNA_SMTP_HOST'):
                try:
                    send_production_otp_email(self._mfa_user, email, code)
                    sent_via.append("email")
                except Exception as e:
                    logger.error(f"Failed to auto-send OTP email: {e}")
            
            # Send via SMS
            if phone and os.environ.get('TWILIO_ACCOUNT_SID'):
                try:
                    send_production_otp_sms(self._mfa_user, phone, code)
                    sent_via.append("SMS")
                except Exception as e:
                    logger.error(f"Failed to auto-send OTP SMS: {e}")
            
            if sent_via:
                logger.info(f"Auto-sent production OTP to {self._mfa_user} via {', '.join(sent_via)}")
        
        except Exception as exc:
            logger.error(f"Error auto-sending production OTP: {exc}")

    def _update_mfa_progress(self, required_methods):
        """Update progress indicator"""
        total = len(required_methods)
        completed = len(self._mfa_steps_completed)
        self.v_mfa_progress.set(f"Progress: {completed}/{total} verification steps completed")

    def _complete_mfa(self):
        """Complete MFA and proceed to facial recognition (production) or sign-in (demo)"""
        required_methods = USERS[self._mfa_user].get("mfa_methods", ["totp"])
        
        # Check all required methods are verified
        for method in required_methods:
            if method not in self._mfa_steps_completed:
                messagebox.showerror("Verification Incomplete", 
                                   f"Please complete {method.upper()} verification before continuing", 
                                   parent=self)
                return
        
        # Production mode: Show facial recognition option (always show consent UI)
        if not DEMO:
            logger.info(f"[DEBUG] Production mode detected - showing facial recognition UI")
            self._show_facial_recognition()
        else:
            # Demo mode: Skip facial recognition, go straight to sign-in
            logger.info(f"[DEBUG] Demo mode detected - skipping facial recognition")
            self._finalize_signin()
    
    def _finalize_signin(self):
        """Final step: Submit sign-in request after all verifications"""
        # All MFA steps completed - generate TOTP for the actual signin
        # We need to get a valid TOTP code for the engine.request_signin call
        user_data = USERS[self._mfa_user]
        totp_secret = user_data.get("totp", "")
        
        # Generate current TOTP
        try:
            import hmac, struct
            secret_bytes = base64.b32decode(totp_secret + "=" * ((8 - len(totp_secret) % 8) % 8), casefold=True)
            counter = int(time.time() // 30)
            msg = struct.pack(">Q", counter)
            digest = hmac.new(secret_bytes, msg, hashlib.sha1).digest()
            o = digest[-1] & 0x0f
            token_int = struct.unpack(">I", digest[o:o+4])[0] & 0x7fffffff
            totp_code = f"{token_int % 1000000:06d}"
        except Exception:
            totp_code = ""
        
        # Submit signin request
        ok, res = self.engine.request_signin(self._mfa_user, self._mfa_password, totp_code, 
                                            self._mfa_device, self._mfa_location)
        if not ok:
            messagebox.showerror("Sign-in request failed", res, parent=self)
            return
        
        self.request_id = res
        self.app.refresh_hub()
        self._show_waiting()
    
    def _show_facial_recognition(self):
        """Step 3 (Production only): Facial recognition with liveness detection"""
        logger.info(f"[DEBUG] _show_facial_recognition called for user: {self._mfa_user}")
        logger.info(f"[DEBUG] DEMO mode: {DEMO}")
        self._clear(); self.title("ZTNA Access Workspace — Facial Recognition")
        self.unbind("<Return>")
        
        name, title, _dept = _person(self._mfa_user)
        self._band("Facial Recognition", f"{name} ({self._mfa_user})")
        
        wrap = ttk.Frame(self, padding=(30, 22)); wrap.pack(fill="both", expand=True)
        
        # Check camera availability
        camera_available = is_face_recognition_available()
        logger.info(f"[DEBUG] Camera available: {camera_available}")
        
        # Check if user has enrolled face
        try:
            has_face = has_enrolled_face(self._mfa_user)
            logger.info(f"[DEBUG] User {self._mfa_user} has enrolled face: {has_face}")
        except Exception as e:
            logger.error(f"Error checking face enrollment: {e}")
            has_face = False
        
        # Show camera warning if not available
        if not camera_available:
            warning_frame = ttk.Frame(wrap, relief="solid", borderwidth=2, padding=15)
            warning_frame.pack(fill="x", pady=(0, 20))
            
            ttk.Label(warning_frame, text="[WARNING] Camera Not Detected", 
                     font=(UI_FONT, 11, "bold"), foreground="#f39c12").pack(anchor="w", pady=(0, 10))
            
            warning_text = (
                "No camera was detected on this system.\n\n"
                "To use facial recognition:\n"
                "• Connect a webcam or enable your built-in camera\n"
                "• Ensure camera drivers are installed\n"
                "• Check camera permissions in Windows Settings\n\n"
                "You can skip facial recognition for now and complete enrollment later."
            )
            ttk.Label(warning_frame, text=warning_text, 
                     font=(UI_FONT, 9), wraplength=580, justify="left").pack(anchor="w")
        
        if not has_face:
            # First time: Enrollment
            logger.info(f"[DEBUG] Showing enrollment UI (user has not enrolled face)")
            ttk.Label(wrap, text="First Time Setup: Face Enrollment", 
                      font=(UI_FONT, 14, "bold")).pack(anchor="w", pady=(0, 20))
            
            # Biometric consent requirement
            logger.info(f"[DEBUG] Creating biometric consent checkbox...")
            consent_frame = ttk.Frame(wrap, relief="solid", borderwidth=2, padding=15)
            consent_frame.pack(fill="x", pady=(0, 20))
            
            ttk.Label(consent_frame, text="⚠️ BIOMETRIC DATA CONSENT REQUIRED", 
                     font=(UI_FONT, 11, "bold"), foreground="#d9534f").pack(anchor="w", pady=(0, 10))
            
            consent_text = (
                "Before enrolling your face, please read and consent to the following:\n\n"
                "• Your facial biometric data will be collected and stored securely\n"
                "• Data is encrypted and stored in Windows TPM (Trusted Platform Module)\n"
                "• Biometric data is used ONLY for identity verification\n"
                "• Data will NOT be shared with third parties\n"
                "• You can revoke consent by contacting your administrator\n"
                "• Enrollment is voluntary but required for production access"
            )
            ttk.Label(consent_frame, text=consent_text, 
                     font=(UI_FONT, 9), wraplength=580, justify="left").pack(anchor="w", pady=(0, 15))
            
            self.v_biometric_consent = tk.BooleanVar(value=False)
            consent_check = ttk.Checkbutton(consent_frame, 
                                           text="✓ I consent to biometric data collection and storage",
                                           variable=self.v_biometric_consent,
                                           style="Primary.TCheckbutton")
            consent_check.pack(anchor="w")
            
            ttk.Separator(wrap).pack(fill="x", pady=15)
            
            ttk.Label(wrap, text="Enrollment Steps:", 
                      font=(UI_FONT, 10, "bold")).pack(anchor="w", pady=(0, 10))
            
            steps = [
                "1. Position your face in the camera view",
                "2. Follow the on-screen liveness checks (blink, head movement)",
                "3. Your face will be enrolled for future logins"
            ]
            for step in steps:
                ttk.Label(wrap, text=step, font=(UI_FONT, 10)).pack(anchor="w", pady=3)
            
            ttk.Separator(wrap).pack(fill="x", pady=15)
            
            self.v_face_status = tk.StringVar(value="Please check the consent box to enable enrollment")
            ttk.Label(wrap, textvariable=self.v_face_status, style="Muted.TLabel", 
                     wraplength=600).pack(anchor="w", pady=(0, 20))
            
            # Action buttons
            actions = ttk.Frame(wrap); actions.pack(fill="x")
            ttk.Button(actions, text="← Back", command=self._show_login).pack(side="left")
            
            # Skip button (always available, but show warning if skipping)
            ttk.Button(actions, text="Skip for Now", 
                      command=lambda: self._skip_facial_recognition_with_warning()).pack(side="left", padx=10)
            
            self.enroll_btn = ttk.Button(actions, text="Start Enrollment", style="Primary.TButton", 
                      command=self._start_face_enrollment, state="disabled")
            self.enroll_btn.pack(side="right")
            
            # Enable/disable enrollment button based on consent AND camera
            def on_consent_change():
                if self.v_biometric_consent.get():
                    if camera_available:
                        self.enroll_btn.configure(state="normal")
                        self.v_face_status.set("Click 'Start Enrollment' to begin")
                    else:
                        self.enroll_btn.configure(state="disabled")
                        self.v_face_status.set("[WARNING] Camera not available - cannot enroll. Click 'Skip for Now' to proceed.")
                else:
                    self.enroll_btn.configure(state="disabled")
                    self.v_face_status.set("Please check the consent box to enable enrollment")
            
            self.v_biometric_consent.trace_add("write", lambda *args: on_consent_change())
        else:
            # Subsequent logins: Verification
            ttk.Label(wrap, text="Face Verification Required", 
                      font=(UI_FONT, 14, "bold")).pack(anchor="w", pady=(0, 20))
            
            ttk.Label(wrap, text="Please complete the liveness checks to verify your identity:", 
                      style="Muted.TLabel", wraplength=600).pack(anchor="w", pady=(0, 15))
            
            checks = [
                "✓ Blink detection - You'll be asked to blink",
                "✓ Head movement - Turn your head as directed",
                "✓ Challenge-response - Follow random prompts"
            ]
            for check in checks:
                ttk.Label(wrap, text=check, font=(UI_FONT, 10)).pack(anchor="w", pady=3)
            
            ttk.Separator(wrap).pack(fill="x", pady=20)
            
            self.v_face_status = tk.StringVar(value="Click 'Start Verification' to begin")
            ttk.Label(wrap, textvariable=self.v_face_status, style="Muted.TLabel", 
                     wraplength=600).pack(anchor="w", pady=(0, 20))
            
            # Action buttons
            actions = ttk.Frame(wrap); actions.pack(fill="x")
            ttk.Button(actions, text="← Back", command=self._show_login).pack(side="left")
            
            # Skip button for users who don't want to verify face right now
            ttk.Button(actions, text="Skip Face Verification", 
                      command=lambda: self._skip_facial_recognition_with_warning()).pack(side="left", padx=10)
            
            ttk.Button(actions, text="Start Verification", style="Primary.TButton", 
                      command=self._start_face_verification).pack(side="right")
    
    def _skip_facial_recognition_with_warning(self):
        """Skip facial recognition and proceed to workspace"""
        result = messagebox.askyesno(
            "Skip Facial Recognition",
            "Are you sure you want to skip facial recognition?\n\n"
            "• You can enroll your face later from Settings\n"
            "• Facial recognition adds an extra layer of security\n"
            "• You will still have access to the workspace\n\n"
            "Skip facial recognition now?",
            parent=self
        )
        
        if result:
            logger.info(f"User {self._mfa_user} skipped facial recognition")
            self._finalize_signin()
    
    def _start_face_enrollment(self):
        """Start facial recognition enrollment process"""
        # Check consent
        if not hasattr(self, 'v_biometric_consent') or not self.v_biometric_consent.get():
            messagebox.showerror("Consent Required", 
                               "You must consent to biometric data collection before enrollment.",
                               parent=self)
            return
        
        self.v_face_status.set("Opening camera for enrollment...")
        self.update()
        
        try:
            # Run enrollment in a separate thread to avoid blocking GUI
            def enroll_thread():
                try:
                    # Pass consent_given=True since user checked the checkbox
                    success, message = enroll_face_interactive(self._mfa_user, consent_given=True)
                    # Update GUI from main thread
                    self.after(0, lambda: self._handle_enrollment_result(success, message))
                except Exception as e:
                    self.after(0, lambda: self._handle_enrollment_result(False, str(e)))
            
            import threading
            thread = threading.Thread(target=enroll_thread, daemon=True)
            thread.start()
            
        except Exception as e:
            logger.error(f"Error starting face enrollment: {e}")
            messagebox.showerror("Enrollment Error", f"Could not start enrollment: {e}", parent=self)
            self.v_face_status.set("Enrollment failed - click to retry")
    
    def _handle_enrollment_result(self, success, message):
        """Handle enrollment result from background thread"""
        if success:
            self.v_face_status.set("✓ Face enrolled successfully!")
            messagebox.showinfo("Enrollment Complete", 
                              "Your face has been enrolled successfully. You can now sign in.", 
                              parent=self)
            # Proceed to sign-in
            self._finalize_signin()
        else:
            self.v_face_status.set(f"⚠️ Enrollment failed: {message}")
            messagebox.showerror("Enrollment Failed", 
                               f"Face enrollment failed: {message}\n\nPlease try again.", 
                               parent=self)
    
    def _start_face_verification(self):
        """Start facial recognition verification with liveness checks"""
        self.v_face_status.set("Opening camera for verification...")
        self.update()
        
        try:
            # Run verification in a separate thread to avoid blocking GUI
            def verify_thread():
                try:
                    success, message = verify_face_with_liveness(self._mfa_user)
                    # Update GUI from main thread
                    self.after(0, lambda: self._handle_verification_result(success, message))
                except Exception as e:
                    self.after(0, lambda: self._handle_verification_result(False, str(e)))
            
            import threading
            thread = threading.Thread(target=verify_thread, daemon=True)
            thread.start()
            
        except Exception as e:
            logger.error(f"Error starting face verification: {e}")
            messagebox.showerror("Verification Error", f"Could not start verification: {e}", parent=self)
            self.v_face_status.set("Verification failed - click to retry")
    
    def _handle_verification_result(self, success, message):
        """Handle verification result from background thread"""
        if success:
            self.v_face_status.set("✓ Face verified successfully!")
            messagebox.showinfo("Verification Complete", 
                              "Your identity has been verified successfully.", 
                              parent=self)
            # Proceed to sign-in
            self._finalize_signin()
        else:
            self.v_face_status.set(f"⚠️ Verification failed: {message}")
            messagebox.showerror("Verification Failed", 
                               f"Face verification failed: {message}\n\nPlease try again or contact your administrator.", 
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
        if not row: self._show_login(); return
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
    
    def _safe_refresh_session(self):
        """Safe session refresh wrapper that handles exceptions"""
        try:
            if self.winfo_exists() and self.engine.session:
                # Refresh session-related UI elements
                self._refresh_session()
        except (tk.TclError, sqlite3.Error) as e:
            logger.warning(f"Session refresh error: {e}")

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
