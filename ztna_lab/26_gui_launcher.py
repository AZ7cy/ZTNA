# Part 26 of ztna.py - desktop GUI: launcher (hub) window.
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

# ------------------------------------------------------------------------------ mode selector dialog
def _show_mode_selector():
    """Show the mode selector dialog at startup; Production is disabled when its files are missing."""
    # Check if production config exists
    # Use Path which is imported in part 01_config_and_runtime.py
    try:
        base_dir = Path(__file__).parent if '__file__' in globals() else Path.cwd()
    except:
        # Fallback to current directory
        base_dir = Path(os.getcwd())
    
    prod_config_path = base_dir / ".env.production"
    prod_users_path = base_dir / "production_data" / "users.json"
    
    missing = [p for p in (prod_config_path, prod_users_path) if not p.exists()]
    has_production = not missing
    
    # Debug output
    logger.info(f"Mode selector check: base_dir={base_dir}")
    logger.info(f"  .env.production exists: {prod_config_path.exists()}")
    logger.info(f"  production users exists: {prod_users_path.exists()}")
    logger.info(f"  has_production: {has_production}")
    
    # If the production setup is incomplete, the dialog still opens with Production disabled
    if not has_production:
        logger.info(f"Production setup incomplete, Production mode disabled; missing: {', '.join(str(p) for p in missing)}")
    
    logger.info("Showing mode selector dialog")
    
    # Show mode selector dialog
    root = tk.Tk()
    apply_ztna_window_icon(root)
    root.title("ZTNA Lab - Select Mode")
    root.geometry("550x600" if missing else "550x500")  # Taller to ensure buttons fit (plus the missing-file note)
    root.resizable(False, False)
    
    # Basic styling without custom styles
    root.configure(bg="white")
    
    selected_mode = tk.StringVar(value="demo" if missing else "production")
    
    # Header
    header = tk.Frame(root, bg="white")
    header.pack(fill="x", padx=20, pady=(20, 10))
    tk.Label(header, text="ZTNA Lab - Select Mode", font=("Segoe UI", 18, "bold"), 
             foreground="#1976D2", bg="white").pack()
    tk.Label(header, text="Choose which mode to start", font=("Segoe UI", 10), 
             bg="white").pack(pady=(5, 0))
    
    # Mode cards - DON'T use expand=True, it pushes buttons off screen
    cards_frame = tk.Frame(root, bg="white")
    cards_frame.pack(fill="x", padx=20, pady=10)
    
    # Demo mode card
    demo_card = tk.LabelFrame(cards_frame, text="🧪 Demo Mode", 
                             font=("Segoe UI", 10, "bold"), bg="white", padx=15, pady=10)
    demo_card.pack(fill="x", pady=(0, 10))
    
    tk.Radiobutton(demo_card, text="Demo Mode (Testing & Learning)", 
                   variable=selected_mode, value="demo", font=("Segoe UI", 10),
                   bg="white", activebackground="white").pack(anchor="w")
    
    demo_desc = tk.Label(demo_card, text=
        "• 20 pre-made test users\n"
        "• Passwords visible (not hashed)\n"
        "• Auto-rotating credentials",
        justify="left", foreground="#555", bg="white", font=("Segoe UI", 9))
    demo_desc.pack(anchor="w", padx=20, pady=(5, 0))
    
    # Production mode card
    prod_card = tk.LabelFrame(cards_frame, text="🚀 Production Mode",
                             font=("Segoe UI", 10, "bold"), bg="white", padx=15, pady=10)
    prod_card.pack(fill="x")
    
    tk.Radiobutton(prod_card, text="Production Mode (Real Deployment)", 
                   variable=selected_mode, value="production", font=("Segoe UI", 10),
                   bg="white", activebackground="white",
                   state="disabled" if missing else "normal").pack(anchor="w")
    
    prod_desc = tk.Label(prod_card, text=
        "• Real user accounts\n"
        "• Secure password hashing\n"
        "• Network-ready configuration",
        justify="left", foreground="#555", bg="white", font=("Segoe UI", 9))
    prod_desc.pack(anchor="w", padx=20, pady=(5, 0))
    
    # Production needs .env.production and production_data/users.json; name each missing file
    if missing:
        tk.Label(prod_card, text="Unavailable - missing:\n" + "\n".join(str(p) for p in missing),
                 justify="left", foreground="#C62828", bg="white", font=("Segoe UI", 9),
                 wraplength=420).pack(anchor="w", padx=20, pady=(5, 0))
    
    # Button frame - force it to bottom and prevent shrinking
    button_frame = tk.Frame(root, bg="white", height=60)
    button_frame.pack(fill="x", padx=20, pady=(10, 20), side="bottom")
    button_frame.pack_propagate(False)  # Don't let it shrink
    
    result = {"mode": None}
    
    def on_start():
        print("START BUTTON CLICKED!")  # Debug
        result["mode"] = selected_mode.get()
        logger.info(f"User selected mode: {result['mode']}")
        print(f"Selected mode: {result['mode']}")  # Debug
        root.quit()
        root.destroy()
    
    def on_cancel():
        print("CANCEL BUTTON CLICKED!")  # Debug
        result["mode"] = None
        logger.info("User cancelled mode selection")
        root.quit()
        root.destroy()
    
    # Use plain tk.Button instead of ttk.Button with custom styles
    start_btn = tk.Button(button_frame, text="Start ZTNA", command=on_start,
                         bg="#1976D2", fg="white", font=("Segoe UI", 12, "bold"),
                         padx=20, pady=10, relief="raised", cursor="hand2",
                         bd=2, activebackground="#1565C0", activeforeground="white")
    start_btn.pack(side="right", padx=(5, 0), pady=10)
    
    cancel_btn = tk.Button(button_frame, text="Cancel", command=on_cancel,
                          bg="#f0f0f0", fg="black", font=("Segoe UI", 12),
                          padx=20, pady=10, relief="raised", cursor="hand2",
                          bd=2, activebackground="#e0e0e0", activeforeground="black")
    cancel_btn.pack(side="right", pady=10)
    
    # Make sure window is on top and has focus
    root.attributes("-topmost", True)  # Stay in front of the editor and other windows while open
    root.lift()
    root.focus_force()
    root.grab_set()  # Make modal
    
    # Center window
    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (root.winfo_width() // 2)
    y = (root.winfo_screenheight() // 2) - (root.winfo_height() // 2)
    root.geometry(f"+{x}+{y}")
    
    root.mainloop()
    return result["mode"]

# ------------------------------------------------------------------------------ hub window
class App(_PortalUI, tk.Tk):
    """Launcher. Employee and manager windows are opened from here and share one policy engine and audit chain."""

    def __init__(self):
        tk.Tk.__init__(self)
        apply_ztna_window_icon(self)
        self._init_ui()
        self.title("ZTNA Access Workspace")
        self.geometry("1000x740"); self.minsize(880, 680)
        apply_blue_white_theme(self)
        self.portals = []
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self._build_hub()
        self._schedule("hub", 1500, self._hub_tick)
        if DEMO: 
            self.after(450, self._show_bootstrap_credentials)
            if not POSTURE_KEYS: POSTURE_KEYS.update(_demo_posture_keys())

    def _build_hub(self):
        self._band("Secure access to your work", "")
        page = ttk.Frame(self, padding=(26, 22)); page.pack(fill="both", expand=True)
        
        # Logo and title section at the top
        logo_section = ttk.Frame(page); logo_section.pack(fill="x", pady=(0, 20))
        
        # LOGO: Try to load and display the ZTNA logo
        logo_loaded = False
        try:
            from PIL import Image, ImageTk
            import os
            
            # Find the logo file. The challenge is that this code runs from ztna.py which
            # combines all parts, so __file__ doesn't help us. We use multiple strategies:
            # 1. Try relative to current working directory (should be ztna_files/)
            # 2. Try relative to DATA_DIR parent (DATA_DIR is in ztna_files/)
            # 3. Try in parent directory's ztna_files subdirectory
            
            possible_paths = []
            
            # Strategy 1: Assume we're running from ztna_files/ directory
            possible_paths.append(os.path.join("assets", "ztna_gui_logo.png"))
            possible_paths.append(os.path.join(os.getcwd(), "assets", "ztna_gui_logo.png"))
            
            # Strategy 2: Use DATA_DIR to find base (DATA_DIR should be a subdir of ztna_files/)
            if os.path.isabs(DATA_DIR):
                # DATA_DIR is absolute, its parent should be ztna_files/
                base_from_data = os.path.dirname(DATA_DIR)
                possible_paths.append(os.path.join(base_from_data, "assets", "ztna_gui_logo.png"))
            else:
                # DATA_DIR is relative (e.g., "production_data" or "desktop_data_gui")
                # So ztna_files/production_data or ztna_files/desktop_data_gui
                # We need to go up from current dir to find ztna_files, then into assets
                possible_paths.append(os.path.join(DATA_DIR, "..", "assets", "ztna_gui_logo.png"))
            
            # Strategy 3: If running from parent directory (ZTNA/), look in ztna_files/assets/
            possible_paths.append(os.path.join(os.getcwd(), "ztna_files", "assets", "ztna_gui_logo.png"))
            possible_paths.append(os.path.join(os.path.dirname(os.getcwd()), "ztna_files", "assets", "ztna_gui_logo.png"))
            
            logo_path = None
            logger.info(f"Searching for logo in {len(possible_paths)} locations...")
            for i, path in enumerate(possible_paths):
                abs_path = os.path.abspath(path)
                logger.info(f"  [{i+1}] Trying: {abs_path} - exists={os.path.exists(abs_path)}")
                if os.path.exists(abs_path):
                    logo_path = abs_path
                    logger.info(f"[OK] Logo found at: {logo_path}")
                    print(f"[OK] Logo found at: {logo_path}")
                    break
            
            if logo_path:
                # Load image with PIL
                pil_img = Image.open(logo_path)
                logger.info(f"Logo loaded: {pil_img.size} {pil_img.format}")
                
                # Resize to fit nicely in the UI (max width 400px)
                display_width = 400
                aspect_ratio = pil_img.height / pil_img.width
                display_height = int(display_width * aspect_ratio)
                pil_img = pil_img.resize((display_width, display_height), Image.LANCZOS)
                
                # Convert to PhotoImage
                logo_img = ImageTk.PhotoImage(pil_img)
                
                # Create label and pack
                logo_label = ttk.Label(logo_section, image=logo_img)
                logo_label.image = logo_img  # CRITICAL: Keep reference to prevent garbage collection
                logo_label.pack(anchor="center", pady=(10, 10))
                
                logo_loaded = True
                logger.info("Logo displayed successfully")
                print("[OK] ZTNA Logo loaded and displayed")
            else:
                logger.warning(f"Logo file not found in any of these paths: {possible_paths}")
                print("[WARNING] Logo file ztna_gui_logo.png not found")
                print(f"   Searched paths ({len(possible_paths)} total):")
                
        except ImportError as e:
            logger.error(f"PIL/Pillow not installed: {e}")
            print("[ERROR] PIL/Pillow not available - install with: pip install Pillow")
        except Exception as e:
            # Show detailed error for debugging
            logger.error(f"Failed to load logo: {e}")
            print(f"[ERROR] LOGO: {e}")
            print(f"   Error type: {type(e).__name__}")
        
        # Always show ZTNA title (even if logo fails)
        ztna_title = ttk.Label(logo_section, text="ZTNA", font=(UI_FONT, 24, "bold"), foreground=BLUE_DARK)
        ztna_title.pack(anchor="center", pady=(0 if logo_loaded else 20, 10))
        
        # Console cards section
        cards = ttk.Frame(page); cards.pack(fill="x", expand=True)
        cards.columnconfigure(0, weight=1, uniform="c"); cards.columnconfigure(1, weight=1, uniform="c")
        
        # Manager card first (row 0)
        mgr = Panel(cards, "Manager", padding=22); mgr.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        ttk.Label(mgr.body, text="ZTNA manager console", style="Section.TLabel").pack(anchor="w", pady=(0, 14))
        ttk.Button(mgr.body, text="Open manager console  →", style="Primary.TButton", command=self.open_manager).pack(anchor="w")
        
        # Employee card second (row 0, column 1)
        emp = Panel(cards, "Employee", padding=22); emp.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
        ttk.Label(emp.body, text="Employee access", style="Section.TLabel").pack(anchor="w", pady=(0, 14))
        ttk.Button(emp.body, text="Open employee sign-in  →", style="Primary.TButton", command=self.open_employee).pack(anchor="w")
        both = ttk.Frame(page); both.pack(fill="x", pady=(14, 0))
        ttk.Button(both, text="Open both side by side", command=self.open_both).pack(side="left")
        self.v_hub = tk.StringVar()
        ttk.Label(page, textvariable=self.v_hub, style="Accent.TLabel").pack(anchor="w", pady=(16, 0))
        self.refresh_hub()

    def refresh_hub(self):
        try:
            now = time.time()
            with LOCK: sessions = sum(1 for s in SESSIONS.values() if s.get("exp", 0) > now and s.get("abs_exp", 0) > now)
            self.v_hub.set(f"Sign-ins waiting for approval: {count_pending_signins()}   ·   Active sessions: {sessions}   ·   Open windows: {len(self.portals)}")
        except Exception: pass

    def _hub_tick(self):
        self.refresh_hub(); self._schedule("hub", 1500, self._hub_tick)

    def _track(self, win):
        self.portals.append(win); self.refresh_hub(); return win

    def portal_closed(self, win):
        if win in self.portals: self.portals.remove(win)

    def _live(self, cls):
        return next((w for w in self.portals if isinstance(w, cls) and w.winfo_exists()), None)

    def open_employee(self, geometry=None):
        win = self._track(EmployeePortal(self))
        if geometry: win.geometry(geometry)
        win.lift(); return win

    def open_manager(self, geometry=None):
        win = self._live(ManagerPortal)
        if win is None:
            win = self._track(ManagerPortal(self))
            if geometry: win.geometry(geometry)
        win.deiconify(); win.lift(); win.focus_force(); return win

    def open_both(self):
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = max(860, min(1000, sw // 2 - 10)), max(640, min(780, sh - 120))
        self.open_employee(f"{w}x{h}+0+20"); self.open_manager(f"{w}x{h}+{w + 8}+20")

    def _show_bootstrap_credentials(self):
        if not self.winfo_exists(): return
        
        lines = ["DEMO MODE - EMPLOYEE CREDENTIALS", ""]
        lines.append("All passwords are shown in PLAINTEXT for demo/testing purposes.")
        lines.append("Save these credentials for testing employee sign-in.")
        lines.append("")
        
        # Show all demo users with plaintext passwords
        for user in sorted(USERS.keys()):
            role = USERS[user].get("role", "unknown")
            secret = USERS[user].get("totp", "N/A")
            # Get plaintext password from DEMO_PLAINTEXT_PASSWORDS
            password = DEMO_PLAINTEXT_PASSWORDS.get(user, "<not available>")
            lines.append(f"{user:<10} role={role:<12} password={password:<22} TOTP={secret}")
        
        win = tk.Toplevel(self); win.title("Demo credentials"); win.geometry("900x560"); win.transient(self); win.configure(background=WHITE)
        band = ttk.Frame(win, style="Band.TFrame", padding=(20, 14)); band.pack(fill="x")
        ttk.Label(band, text="Demo Mode - Employee Credentials", style="BandTitle.TLabel", font=(UI_FONT, 16, "bold")).pack(anchor="w")
        ttk.Label(band, text="Passwords shown in plaintext for testing", style="BandSubtitle.TLabel").pack(anchor="w")
        box = Panel(win, padding=8); box.pack(fill="both", expand=True, padx=18, pady=14)
        txt = tk.Text(box.body, wrap="none", font=("Consolas", 10), background=WHITE, foreground=BLUE_TEXT, relief="flat", bd=0, highlightthickness=0)
        txt.pack(fill="both", expand=True); txt.insert("1.0", "\n".join(lines)); txt.configure(state="disabled")
        btn = ttk.Frame(win); btn.pack(fill="x", padx=18, pady=(0, 14))
        def copy_all():
            self.clipboard_clear(); self.clipboard_append("\n".join(lines)); messagebox.showinfo("Copied", "Credentials copied to the clipboard.", parent=win)
        ttk.Button(btn, text="Copy all credentials", command=copy_all).pack(side="left")
        ttk.Button(btn, text="Close", style="Primary.TButton", command=win.destroy).pack(side="right")

    def on_close(self):
        for win in list(self.portals):
            try: win.close()
            except Exception: pass
        self._cancel_jobs()
        self.destroy()
