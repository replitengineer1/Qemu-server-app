"""
Virtual Machine Manager - Console Window

VNC/Console access window for virtual machines.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import threading
import logging
import os
from typing import Optional, Callable

from vm_manager import VMManager

class ConsoleWindow:
    """Console/VNC window for VM access."""
    
    def __init__(self, parent: tk.Widget, vm_id: str, vm_manager: VMManager):
        self.parent = parent
        self.vm_id = vm_id
        self.vm_manager = vm_manager
        self.logger = logging.getLogger(__name__)
        self.vnc_process: Optional[subprocess.Popen] = None
        self.on_close_callback: Optional[Callable] = None
        
        # Get VM configuration
        self.vm_config = vm_manager.get_vm_config(vm_id)
        if not self.vm_config:
            raise ValueError(f"VM {vm_id} not found")
        
        # Create console window
        self.window = tk.Toplevel(parent)
        self.window.title(f"Console - {self.vm_config.name}")
        self.window.geometry("800x600")
        
        # Setup window
        self.setup_window()
        self.create_widgets()
        
        # Start VNC viewer
        self.start_vnc_viewer()
        
        # Handle window close
        self.window.protocol("WM_DELETE_WINDOW", self.close)
    
    def setup_window(self):
        """Setup console window properties."""
        # Make window resizable
        self.window.resizable(True, True)
        
        # Set minimum size
        self.window.minsize(640, 480)
        
        # Center window
        self.center_window()
    
    def center_window(self):
        """Center window on screen."""
        self.window.update_idletasks()
        
        # Get screen dimensions
        screen_width = self.window.winfo_screenwidth()
        screen_height = self.window.winfo_screenheight()
        
        # Calculate center position
        window_width = self.window.winfo_width()
        window_height = self.window.winfo_height()
        
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        self.window.geometry(f"+{x}+{y}")
    
    def create_widgets(self):
        """Create console window widgets."""
        # Main frame
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Toolbar
        self.create_toolbar(main_frame)
        
        # Console area
        self.create_console_area(main_frame)
        
        # Status bar
        self.create_status_bar(main_frame)
    
    def create_toolbar(self, parent):
        """Create console toolbar."""
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill=tk.X, pady=(0, 5))
        
        # VM info
        vm_info = f"VM: {self.vm_config.name} | Status: Running"
        ttk.Label(toolbar, text=vm_info).pack(side=tk.LEFT)
        
        # Control buttons
        button_frame = ttk.Frame(toolbar)
        button_frame.pack(side=tk.RIGHT)
        
        ttk.Button(button_frame, text="Send Ctrl+Alt+Del", 
                  command=self.send_ctrl_alt_del).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(button_frame, text="Screenshot", 
                  command=self.take_screenshot).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(button_frame, text="Fullscreen", 
                  command=self.toggle_fullscreen).pack(side=tk.LEFT)
    
    def create_console_area(self, parent):
        """Create main console display area."""
        # Console frame
        console_frame = ttk.LabelFrame(parent, text="Virtual Machine Display")
        console_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        
        # Info text (shown when VNC is not available)
        self.info_frame = ttk.Frame(console_frame)
        self.info_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        info_text = f"""Console Access for {self.vm_config.name}

VNC Display: :{self._get_vnc_display()}
Status: Attempting to connect...

If you have a VNC viewer installed, you can connect to:
localhost:{5900 + self._get_vnc_display()}

Supported VNC viewers:
• TigerVNC Viewer
• RealVNC Viewer  
• TightVNC Viewer
• Built-in VNC clients

Keyboard shortcuts when connected:
• Ctrl+Alt+Del: Send to VM
• Ctrl+Alt+F: Toggle fullscreen
• Ctrl+Alt+R: Refresh display"""
        
        self.info_text = tk.Text(self.info_frame, wrap=tk.WORD, height=15)
        self.info_text.insert(1.0, info_text)
        self.info_text.config(state=tk.DISABLED)
        
        # Scrollbar for info text
        scrollbar = ttk.Scrollbar(self.info_frame, orient=tk.VERTICAL, 
                                 command=self.info_text.yview)
        self.info_text.configure(yscrollcommand=scrollbar.set)
        
        self.info_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def create_status_bar(self, parent):
        """Create status bar."""
        status_frame = ttk.Frame(parent)
        status_frame.pack(fill=tk.X)
        
        ttk.Separator(status_frame, orient=tk.HORIZONTAL).pack(fill=tk.X)
        
        status_content = ttk.Frame(status_frame)
        status_content.pack(fill=tk.X, pady=(2, 0))
        
        # Connection status
        self.connection_status = tk.StringVar(value="Connecting to VNC...")
        ttk.Label(status_content, textvariable=self.connection_status).pack(side=tk.LEFT)
        
        # VNC info
        vnc_info = f"VNC: localhost:{5900 + self._get_vnc_display()}"
        ttk.Label(status_content, text=vnc_info).pack(side=tk.RIGHT)
    
    def _get_vnc_display(self) -> int:
        """Get VNC display number for this VM."""
        return hash(self.vm_id) % 100
    
    def start_vnc_viewer(self):
        """Start VNC viewer in background."""
        def start_viewer():
            try:
                # Check for available VNC viewers
                vnc_viewers = [
                    'vncviewer',  # TigerVNC
                    'xvncviewer', # TightVNC
                    'gvncviewer', # GTK VNC Viewer
                    'krdc'        # KDE Remote Desktop
                ]
                
                vnc_viewer = None
                for viewer in vnc_viewers:
                    try:
                        subprocess.run(['which', viewer], capture_output=True, check=True)
                        vnc_viewer = viewer
                        break
                    except subprocess.CalledProcessError:
                        continue
                
                if vnc_viewer:
                    # Start VNC viewer
                    display_num = self._get_vnc_display()
                    vnc_address = f"localhost:{display_num}"
                    
                    self.vnc_process = subprocess.Popen([
                        vnc_viewer, vnc_address
                    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    
                    # Update status
                    self.window.after(0, lambda: self.connection_status.set(
                        f"VNC viewer started ({vnc_viewer})"
                    ))
                    
                    self.logger.info(f"Started VNC viewer: {vnc_viewer} for VM {self.vm_id}")
                    
                else:
                    # No VNC viewer found
                    self.window.after(0, lambda: self.connection_status.set(
                        "No VNC viewer found - see connection info above"
                    ))
                    
                    self.logger.warning("No VNC viewer found")
                
            except Exception as e:
                self.logger.error(f"Error starting VNC viewer: {e}")
                self.window.after(0, lambda: self.connection_status.set(
                    f"VNC connection failed: {e}"
                ))
        
        # Start in background thread
        threading.Thread(target=start_viewer, daemon=True).start()
    
    def send_ctrl_alt_del(self):
        """Send Ctrl+Alt+Del to VM via monitor."""
        try:
            # Send via QEMU monitor
            self.vm_manager._send_monitor_command(self.vm_id, 'sendkey ctrl-alt-delete')
            
            # Update status temporarily
            original_status = self.connection_status.get()
            self.connection_status.set("Sent Ctrl+Alt+Del")
            
            # Restore status after 2 seconds
            self.window.after(2000, lambda: self.connection_status.set(original_status))
            
        except Exception as e:
            self.logger.error(f"Error sending Ctrl+Alt+Del: {e}")
            messagebox.showerror("Error", f"Failed to send Ctrl+Alt+Del: {e}")
    
    def take_screenshot(self):
        """Take VM screenshot."""
        try:
            # Create screenshots directory
            os.makedirs('screenshots', exist_ok=True)
            
            # Generate filename
            import datetime
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshots/{self.vm_config.name}_{timestamp}.png"
            
            # Send screenshot command via monitor
            self.vm_manager._send_monitor_command(
                self.vm_id, f'screendump {filename}'
            )
            
            # Update status
            original_status = self.connection_status.get()
            self.connection_status.set(f"Screenshot saved: {filename}")
            
            # Restore status after 3 seconds
            self.window.after(3000, lambda: self.connection_status.set(original_status))
            
            self.logger.info(f"Screenshot saved: {filename}")
            
        except Exception as e:
            self.logger.error(f"Error taking screenshot: {e}")
            messagebox.showerror("Error", f"Failed to take screenshot: {e}")
    
    def toggle_fullscreen(self):
        """Toggle console window fullscreen."""
        try:
            # Toggle fullscreen state
            current_state = self.window.attributes('-fullscreen')
            self.window.attributes('-fullscreen', not current_state)
            
            # Update button text based on state
            # This is a simple implementation - in practice you'd track the button reference
            
        except Exception as e:
            self.logger.error(f"Error toggling fullscreen: {e}")
    
    def focus(self):
        """Bring console window to front."""
        self.window.lift()
        self.window.focus_force()
    
    def close(self):
        """Close console window."""
        try:
            # Stop VNC viewer if running
            if self.vnc_process and self.vnc_process.poll() is None:
                self.vnc_process.terminate()
                try:
                    self.vnc_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.vnc_process.kill()
            
            # Call close callback
            if self.on_close_callback:
                self.on_close_callback()
            
            # Destroy window
            self.window.destroy()
            
            self.logger.info(f"Closed console for VM {self.vm_id}")
            
        except Exception as e:
            self.logger.error(f"Error closing console: {e}")
            self.window.destroy()
