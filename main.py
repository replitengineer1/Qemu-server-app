#!/usr/bin/env python3
"""
Virtual Machine Manager - Main Entry Point

A desktop application for creating and managing virtual machines
with basic lifecycle operations using QEMU/KVM backend.
"""

import sys
import os
import tkinter as tk
from tkinter import messagebox
import logging
import threading
import json

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui.main_window import MainWindow
from config.settings import Settings
from vm_manager import VMManager

def setup_logging():
    """Setup logging configuration for the application."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('vm_manager.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )

def check_prerequisites():
    """Check if required system components are available."""
    import subprocess
    
    # Check if QEMU is installed
    try:
        subprocess.run(['qemu-system-x86_64', '--version'], 
                      capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        messagebox.showerror(
            "Missing Prerequisites",
            "QEMU is not installed or not found in PATH.\n"
            "Please install QEMU/KVM to use this application."
        )
        return False
    
    # Check if KVM is available
    if not os.path.exists('/dev/kvm'):
        messagebox.showwarning(
            "KVM Not Available",
            "KVM acceleration is not available.\n"
            "VMs will run without hardware acceleration (slower)."
        )
    
    return True

def main():
    """Main application entry point."""
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("Starting VM Manager Application")
    
    # Create data directory if it doesn't exist
    os.makedirs('data', exist_ok=True)
    os.makedirs('vms', exist_ok=True)  # Directory for VM images
    
    # Initialize Tkinter root
    root = tk.Tk()
    root.withdraw()  # Hide root window initially
    
    # Check prerequisites
    if not check_prerequisites():
        root.destroy()
        sys.exit(1)
    
    try:
        # Initialize settings
        settings = Settings()
        
        # Initialize VM manager
        vm_manager = VMManager()
        
        # Create and show main window
        app = MainWindow(root, vm_manager, settings)
        root.deiconify()  # Show the main window
        
        # Start the GUI event loop
        root.mainloop()
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        messagebox.showerror("Fatal Error", f"Application failed to start: {e}")
        sys.exit(1)
    
    logger.info("VM Manager Application stopped")

if __name__ == "__main__":
    main()
