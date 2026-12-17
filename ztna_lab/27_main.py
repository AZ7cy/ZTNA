# Part 27 of ztna.py - command-line entry point main().
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

def _show_mode_selector():
    """
    Show dialog to let user choose between demo and production mode.
    Returns "demo", "production", or None if user cancels.
    """
    from pathlib import Path
    
    # Check if production config exists
    prod_env_path = Path.cwd() / ".env.production"
    if not prod_env_path.exists():
        # No production setup, default to demo mode
        return "demo"
    
    # Production config exists, show dialog
    try:
        import tkinter as tk
        from tkinter import messagebox
        
        # Create hidden root window for dialog
        root = tk.Tk()
        root.withdraw()  # Hide the window
        root.attributes('-topmost', True)  # Bring dialog to front
        
        # Show choice dialog
        result = messagebox.askyesno(
            "ZTNA Mode Selection",
            "Production configuration found (.env.production)\n\n"
            "Yes = Production Mode\n"
            "No = Demo Mode",
            parent=root
        )
        
        root.destroy()
        
        if result is None:
            return None  # User cancelled
        
        return "production" if result else "demo"
    except Exception as e:
        # If dialog fails, default to demo
        logger.warning(f"Failed to show mode selector dialog: {e}, defaulting to demo mode")
        return "demo"

def main(argv=None):
    global REQUESTED_MODE, DEMO
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        argv = ["gui"]
    if argv[0] in {"-h", "--help"}:
        print(USAGE)
        return 0

    mode = argv[0].lower()
    mode = "enterprise" if mode == "api" else mode
    if mode not in VALID_MODES:
        print(USAGE)
        return 2

    REQUESTED_MODE = mode
    _configure_logging()
    if mode == "probe":
        return run_probe(argv[1:])
    if mode == "dns":
        return run_dns_cli(argv[1:])
    if mode == "cli":
        return run_admin_cli(argv[1:])
    if mode == "systemd":
        return print_systemd_unit(argv[1:])

    # GUI checks happen before init_runtime(): a missing Tk package or display
    # must not create databases, audit files, or other persistent state.
    if mode == "gui":
        if ttk is None or messagebox is None:
            raise SystemExit("tkinter is not available (install python3-tk)")

        # Show mode selector UNLESS ZTNA_SKIP_MODE_SELECTOR is set
        # This allows batch files to run demo/production mode directly
        if os.environ.get("ZTNA_SKIP_MODE_SELECTOR") == "1":
            selected_mode = "demo" if os.environ.get("ZTNA_DEMO") == "1" else "production"
            logger.info(f"Mode selector skipped (ZTNA_SKIP_MODE_SELECTOR=1), using: {selected_mode}")
        else:
            selected_mode = _show_mode_selector()
            logger.info(f"Mode selector returned: {selected_mode}")
        
        if selected_mode is None:
            logger.info("User cancelled, exiting")
            return 0  # User cancelled
        
        # Configure environment based on selected mode
        if selected_mode == "demo":
            logger.info("Configuring DEMO mode environment")
            os.environ["ZTNA_DEMO"] = "1"
            os.environ["ZTNA_DEMO_OTP"] = "1"
            os.environ["ZTNA_DATA_DIR"] = "desktop_data_gui"
            # Demo accounts require cryptography for TOTP encryption
            if not _cryptography_available():
                raise SystemExit(f"The desktop GUI cannot start: {CRYPTOGRAPHY_MISSING}")
        else:  # production
            logger.info("Configuring PRODUCTION mode environment")
            
            # Load production environment from .env.production
            # Try multiple possible locations for the .env.production file
            possible_paths = []
            
            # Strategy 1: If __file__ is available, go up from ztna_lab/ to ztna_files/
            if '__file__' in globals():
                possible_paths.append(Path(__file__).parent.parent / ".env.production")
            
            # Strategy 2: Current working directory
            possible_paths.append(Path.cwd() / ".env.production")
            
            # Strategy 3: If running from parent directory, look in ztna_files/
            possible_paths.append(Path.cwd() / "ztna_files" / ".env.production")
            
            # Strategy 4: Relative path
            possible_paths.append(Path(".env.production"))
            
            # Find the first existing .env.production file
            prod_env_file = None
            for path in possible_paths:
                logger.info(f"  Checking: {path}")
                if path.exists():
                    prod_env_file = path
                    logger.info(f"  [OK] Found .env.production at: {prod_env_file}")
                    break
            
            if prod_env_file and prod_env_file.exists():
                logger.info(f"Loading production config from: {prod_env_file}")
                env_vars_loaded = 0
                with open(prod_env_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            key, value = line.split("=", 1)
                            key = key.strip()
                            value = value.strip()
                            os.environ[key] = value
                            env_vars_loaded += 1
                            # Log important vars (hide passwords/keys)
                            if 'PASS' not in key and 'KEY' not in key and 'TOKEN' not in key:
                                logger.info(f"  Loaded: {key}={value}")
                            else:
                                logger.info(f"  Loaded: {key}=*** (hidden)")
                
                logger.info(f"[SUCCESS] Production config loaded: {env_vars_loaded} variables")
                
                # Resolve relative paths against ztna_files folder
                base_dir = prod_env_file.parent
                if os.environ.get('ZTNA_DATA_DIR') and not os.path.isabs(os.environ['ZTNA_DATA_DIR']):
                    os.environ['ZTNA_DATA_DIR'] = str(base_dir / os.environ['ZTNA_DATA_DIR'])
                if os.environ.get('ZTNA_AUDIT_EXTERNAL_ANCHOR_FILE') and not os.path.isabs(os.environ['ZTNA_AUDIT_EXTERNAL_ANCHOR_FILE']):
                    os.environ['ZTNA_AUDIT_EXTERNAL_ANCHOR_FILE'] = str(base_dir / os.environ['ZTNA_AUDIT_EXTERNAL_ANCHOR_FILE'])
                
                logger.info(f"[OK] Data directory (absolute): {os.environ.get('ZTNA_DATA_DIR')}")
                
                # Verify critical email settings were loaded
                if os.environ.get('ZTNA_ALERT_EMAIL_ENABLED') == '1':
                    logger.info(f"[OK] Email alerts enabled")
                    logger.info(f"[OK] SMTP Host: {os.environ.get('ZTNA_SMTP_HOST')}")
                    logger.info(f"[OK] Email From: {os.environ.get('ZTNA_EMAIL_FROM')}")
                else:
                    logger.warning("[WARNING] Email alerts not enabled in config")
                    
            else:
                logger.error("[ERROR] Production config NOT found in any location!")
                logger.error(f"  Searched paths:")
                for path in possible_paths:
                    logger.error(f"    - {path}")
                logger.error(f"  Current working directory: {os.getcwd()}")
                
            os.environ["ZTNA_DEMO"] = "0"
            os.environ.setdefault("ZTNA_DATA_DIR", "production_data")

    init_runtime(mode)
    
    # Update DEMO global after init_runtime (it reads from environment)
    if mode == "gui":
        DEMO = os.environ.get("ZTNA_DEMO") == "1"
        logger.info(f"After init_runtime: DEMO={DEMO}, ZTNA_DEMO={os.environ.get('ZTNA_DEMO')}, DATA_DIR={os.environ.get('ZTNA_DATA_DIR')}")

    if mode == "gui" and DEMO:
        logger.warning("LOCAL DEMO MODE enabled: preset lab credentials are active")
        if DEMO_OTP:
            logger.warning(
                "DEMO OTP GENERATOR enabled: use only for an isolated local lab"
            )

    if mode == "adduser":
        add_user_cli(argv[1:])
    elif mode == "enterprise":
        run_enterprise_api()
    elif mode == "gui":
        try:
            logger.info(f"Starting GUI in {'DEMO' if DEMO else 'PRODUCTION'} mode")
            
            # Load persisted devices from production_data/devices.json
            try:
                load_persisted_devices()
                logger.info(f"[OK] Loaded {len(DEVICES)} persisted device(s)")
            except RuntimeError as e:
                logger.warning(f"[WARNING] Could not load persisted devices: {e}")
            
            app = App()
        except tk.TclError as exc:
            logger.error(f"Cannot open display for GUI: {exc}")
            raise SystemExit(
                f"cannot open a display for the GUI: {exc}"
            ) from None
        except Exception as exc:
            logger.error(f"Error starting GUI: {exc}", exc_info=True)
            raise SystemExit(f"GUI startup failed: {exc}") from None
        
        logger.info("Starting GUI mainloop")
        app.mainloop()
        logger.info("GUI closed")
    elif mode == "server":
        run_legacy_server()
    elif mode == "attack":
        ok = attack(
            argv[1] if len(argv) > 1
            else f"{'http' if DEMO else 'https'}://{HOST_ENV}:{PORT}"
        )
        return 0 if ok else 1
    elif mode == "bench":
        bench(
            argv[1] if len(argv) > 1
            else f"{'http' if DEMO else 'https'}://{HOST_ENV}:{PORT}"
        )
    elif mode == "agent":
        if len(argv) < 3:
            raise SystemExit("usage: agent DEVICE key=value ... [URL]")
        has_url = argv[-1].startswith(("http://", "https://"))
        base = argv[-1] if has_url else f"{'http' if DEMO else 'https'}://{HOST_ENV}:{PORT}"
        kv = argv[2:-1] if has_url else argv[2:]
        return 0 if agent(argv[1], kv, base) else 1
    elif mode == "iptables":
        print("\n".join(firewall_rules()))
    elif mode == "compose":
        out = Path(os.environ.get("ZTNA_COMPOSE_FILE", "docker-compose.yml"))
        if out.exists() and os.environ.get("ZTNA_COMPOSE_FORCE") != "1":
            raise SystemExit(
                f"{out} exists; set ZTNA_COMPOSE_FORCE=1 to overwrite"
            )
        out.write_text(
            COMPOSE.replace("%SCRIPT%", os.path.basename(__file__)),
            encoding="utf-8",
        )
        print(out)
    elif mode == "verify":
        result = verify_chain()
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1
    elif mode == "selftest":
        return 0 if selftest() else 1
    return 0
