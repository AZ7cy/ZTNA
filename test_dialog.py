#!/usr/bin/env python3
"""Test mode selector dialog to see what's visible"""

import tkinter as tk

def test_dialog():
    root = tk.Tk()
    root.title("ZTNA Lab - Select Mode")
    root.geometry("550x400")
    root.resizable(False, False)
    root.configure(bg="white")
    
    selected_mode = tk.StringVar(value="demo")
    
    # Header
    header = tk.Frame(root, bg="white")
    header.pack(fill="x", padx=20, pady=(20, 10))
    tk.Label(header, text="ZTNA Lab - Select Mode", font=("Segoe UI", 18, "bold"), 
             foreground="#1976D2", bg="white").pack()
    tk.Label(header, text="Choose which mode to start", font=("Segoe UI", 10), 
             bg="white").pack(pady=(5, 0))
    
    # Mode cards - simplified
    cards_frame = tk.Frame(root, bg="white")
    cards_frame.pack(fill="x", padx=20, pady=10)
    
    # Demo mode card
    demo_card = tk.LabelFrame(cards_frame, text="Demo Mode", 
                             font=("Segoe UI", 10, "bold"), bg="white", padx=15, pady=10)
    demo_card.pack(fill="x", pady=(0, 10))
    
    tk.Radiobutton(demo_card, text="Demo Mode (Testing)", 
                   variable=selected_mode, value="demo", font=("Segoe UI", 10),
                   bg="white").pack(anchor="w")
    
    # Production mode card
    prod_card = tk.LabelFrame(cards_frame, text="Production Mode",
                             font=("Segoe UI", 10, "bold"), bg="white", padx=15, pady=10)
    prod_card.pack(fill="x")
    
    tk.Radiobutton(prod_card, text="Production Mode (Real)", 
                   variable=selected_mode, value="production", font=("Segoe UI", 10),
                   bg="white").pack(anchor="w")
    
    # Button frame - THIS IS THE KEY PART
    button_frame = tk.Frame(root, bg="yellow", height=60)  # Yellow so we can see it!
    button_frame.pack(fill="x", padx=20, pady=(10, 20), side="bottom")
    button_frame.pack_propagate(False)  # Don't shrink
    
    def on_start():
        print(f"Selected: {selected_mode.get()}")
        root.quit()
        root.destroy()
    
    def on_cancel():
        print("Cancelled")
        root.quit()
        root.destroy()
    
    # Buttons
    start_btn = tk.Button(button_frame, text="Start ZTNA", command=on_start,
                         bg="#1976D2", fg="white", font=("Segoe UI", 12, "bold"),
                         padx=20, pady=8, relief="raised", cursor="hand2")
    start_btn.pack(side="right", padx=(5, 0), pady=10)
    
    cancel_btn = tk.Button(button_frame, text="Cancel", command=on_cancel,
                          bg="#f0f0f0", fg="black", font=("Segoe UI", 12),
                          padx=20, pady=8, relief="raised", cursor="hand2")
    cancel_btn.pack(side="right", pady=10)
    
    # Debug info
    print("Dialog created with:")
    print(f"  Window size: 550x400")
    print(f"  Button frame: yellow background (so you can see it)")
    print(f"  Buttons: 'Cancel' and 'Start ZTNA'")
    print("\nIf you can't see the yellow bar at the bottom, the buttons are off-screen!")
    
    root.mainloop()
    return selected_mode.get()

if __name__ == "__main__":
    result = test_dialog()
    print(f"\nResult: {result}")
