"""
Virtual Machine Manager - VM Configuration Dialog

Dialog for creating and configuring virtual machines.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
from typing import Optional, Dict, Any

class VMConfigDialog:
    """Dialog for VM configuration."""
    
    def __init__(self, parent: tk.Widget, title: str = "Configure Virtual Machine"):
        self.parent = parent
        self.result: Optional[Dict[str, Any]] = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("500x400")
        self.dialog.resizable(False, False)
        
        # Make dialog modal
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center dialog
        self.center_dialog()
        
        # Create widgets
        self.create_widgets()
        
        # Focus on name field
        self.name_entry.focus_set()
        
        # Wait for dialog to close
        self.dialog.wait_window()
    
    def center_dialog(self):
        """Center dialog on parent window."""
        self.dialog.update_idletasks()
        
        # Get parent position and size
        parent_x = self.parent.winfo_rootx()
        parent_y = self.parent.winfo_rooty()
        parent_width = self.parent.winfo_width()
        parent_height = self.parent.winfo_height()
        
        # Calculate center position
        dialog_width = self.dialog.winfo_width()
        dialog_height = self.dialog.winfo_height()
        
        x = parent_x + (parent_width - dialog_width) // 2
        y = parent_y + (parent_height - dialog_height) // 2
        
        self.dialog.geometry(f"+{x}+{y}")
    
    def create_widgets(self):
        """Create and layout dialog widgets."""
        # Main frame
        main_frame = ttk.Frame(self.dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Create form fields
        self.create_form_fields(main_frame)
        
        # Buttons
        self.create_buttons(main_frame)
    
    def create_form_fields(self, parent):
        """Create form input fields."""
        # VM Name
        name_frame = ttk.Frame(parent)
        name_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(name_frame, text="VM Name:").pack(anchor=tk.W)
        self.name_entry = ttk.Entry(name_frame)
        self.name_entry.pack(fill=tk.X)
        
        # OS Type
        os_frame = ttk.Frame(parent)
        os_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(os_frame, text="Operating System:").pack(anchor=tk.W)
        self.os_combo = ttk.Combobox(os_frame, values=[
            "linux", "windows", "freebsd", "openbsd", "netbsd", "other"
        ], state="readonly")
        self.os_combo.set("linux")
        self.os_combo.pack(fill=tk.X)
        
        # CPU Cores
        cpu_frame = ttk.Frame(parent)
        cpu_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(cpu_frame, text="CPU Cores:").pack(anchor=tk.W)
        self.cpu_spinbox = ttk.Spinbox(cpu_frame, from_=1, to=16)
        self.cpu_spinbox.set(2)
        self.cpu_spinbox.pack(fill=tk.X)
        
        # Memory
        memory_frame = ttk.Frame(parent)
        memory_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(memory_frame, text="Memory (MB):").pack(anchor=tk.W)
        self.memory_spinbox = ttk.Spinbox(memory_frame, from_=256, to=32768, 
                                         increment=256)
        self.memory_spinbox.set(1024)
        self.memory_spinbox.pack(fill=tk.X)
        
        # Disk Size
        disk_frame = ttk.Frame(parent)
        disk_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(disk_frame, text="Disk Size (GB):").pack(anchor=tk.W)
        self.disk_spinbox = ttk.Spinbox(disk_frame, from_=1, to=1000)
        self.disk_spinbox.set(20)
        self.disk_spinbox.pack(fill=tk.X)
        
        # Advanced options frame
        advanced_frame = ttk.LabelFrame(parent, text="Advanced Options")
        advanced_frame.pack(fill=tk.X, pady=(20, 0))
        
        # Boot from ISO option
        iso_frame = ttk.Frame(advanced_frame)
        iso_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.boot_iso_var = tk.BooleanVar()
        ttk.Checkbutton(iso_frame, text="Boot from ISO image", 
                       variable=self.boot_iso_var,
                       command=self.toggle_iso_selection).pack(anchor=tk.W)
        
        # ISO file selection
        self.iso_file_frame = ttk.Frame(iso_frame)
        self.iso_file_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.iso_entry = ttk.Entry(self.iso_file_frame, state=tk.DISABLED)
        self.iso_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.iso_browse_btn = ttk.Button(self.iso_file_frame, text="Browse", 
                                        command=self.browse_iso_file, state=tk.DISABLED)
        self.iso_browse_btn.pack(side=tk.RIGHT, padx=(5, 0))
    
    def create_buttons(self, parent):
        """Create dialog action buttons."""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        # Cancel button
        ttk.Button(button_frame, text="Cancel", 
                  command=self.cancel).pack(side=tk.RIGHT, padx=(5, 0))
        
        # Create button
        ttk.Button(button_frame, text="Create VM", 
                  command=self.create_vm).pack(side=tk.RIGHT)
    
    def toggle_iso_selection(self):
        """Toggle ISO file selection based on checkbox."""
        if self.boot_iso_var.get():
            self.iso_entry.config(state=tk.NORMAL)
            self.iso_browse_btn.config(state=tk.NORMAL)
        else:
            self.iso_entry.config(state=tk.DISABLED)
            self.iso_browse_btn.config(state=tk.DISABLED)
            self.iso_entry.delete(0, tk.END)
    
    def browse_iso_file(self):
        """Browse for ISO file."""
        filename = filedialog.askopenfilename(
            title="Select ISO Image",
            filetypes=[
                ("ISO Images", "*.iso"),
                ("All Files", "*.*")
            ]
        )
        
        if filename:
            self.iso_entry.delete(0, tk.END)
            self.iso_entry.insert(0, filename)
    
    def validate_inputs(self) -> bool:
        """Validate form inputs."""
        # Check VM name
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showerror("Validation Error", "VM name is required.")
            self.name_entry.focus_set()
            return False
        
        # Check for invalid characters in name
        invalid_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        if any(char in name for char in invalid_chars):
            messagebox.showerror("Validation Error", 
                               f"VM name cannot contain: {' '.join(invalid_chars)}")
            self.name_entry.focus_set()
            return False
        
        # Check CPU cores
        try:
            cpu_cores = int(self.cpu_spinbox.get())
            if cpu_cores < 1 or cpu_cores > 16:
                raise ValueError("CPU cores must be between 1 and 16")
        except ValueError:
            messagebox.showerror("Validation Error", "Invalid CPU cores value.")
            self.cpu_spinbox.focus_set()
            return False
        
        # Check memory
        try:
            memory_mb = int(self.memory_spinbox.get())
            if memory_mb < 256:
                raise ValueError("Memory must be at least 256 MB")
        except ValueError:
            messagebox.showerror("Validation Error", "Invalid memory value.")
            self.memory_spinbox.focus_set()
            return False
        
        # Check disk size
        try:
            disk_size_gb = int(self.disk_spinbox.get())
            if disk_size_gb < 1:
                raise ValueError("Disk size must be at least 1 GB")
        except ValueError:
            messagebox.showerror("Validation Error", "Invalid disk size value.")
            self.disk_spinbox.focus_set()
            return False
        
        # Check ISO file if selected
        if self.boot_iso_var.get():
            iso_path = self.iso_entry.get().strip()
            if not iso_path:
                messagebox.showerror("Validation Error", "Please select an ISO file.")
                self.iso_entry.focus_set()
                return False
            
            if not os.path.exists(iso_path):
                messagebox.showerror("Validation Error", "Selected ISO file does not exist.")
                self.iso_entry.focus_set()
                return False
        
        return True
    
    def create_vm(self):
        """Create VM with specified configuration."""
        if not self.validate_inputs():
            return
        
        try:
            # Collect configuration
            config = {
                'name': self.name_entry.get().strip(),
                'os_type': self.os_combo.get(),
                'cpu_cores': int(self.cpu_spinbox.get()),
                'memory_mb': int(self.memory_spinbox.get()),
                'disk_size_gb': int(self.disk_spinbox.get())
            }
            
            # Add ISO file if specified
            if self.boot_iso_var.get():
                config['iso_file'] = self.iso_entry.get().strip()
            
            # Set result and close dialog
            self.result = config
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create VM configuration: {e}")
    
    def cancel(self):
        """Cancel dialog."""
        self.result = None
        self.dialog.destroy()


class VMEditDialog(VMConfigDialog):
    """Dialog for editing existing VM configuration."""
    
    def __init__(self, parent: tk.Widget, vm_config, title: str = "Edit Virtual Machine"):
        self.vm_config = vm_config
        super().__init__(parent, title)
    
    def create_widgets(self):
        """Create widgets and populate with existing config."""
        super().create_widgets()
        
        # Populate fields with existing configuration
        self.name_entry.insert(0, self.vm_config.name)
        self.os_combo.set(self.vm_config.os_type)
        self.cpu_spinbox.set(self.vm_config.cpu_cores)
        self.memory_spinbox.set(self.vm_config.memory_mb)
        self.disk_spinbox.set(self.vm_config.disk_size_gb)
        
        # Disable disk size (cannot be changed after creation)
        self.disk_spinbox.config(state=tk.DISABLED)
        
        # Change button text
        for widget in self.dialog.winfo_children():
            if isinstance(widget, ttk.Frame):
                for child in widget.winfo_children():
                    if isinstance(child, ttk.Frame):
                        for button in child.winfo_children():
                            if isinstance(button, ttk.Button) and button.cget('text') == 'Create VM':
                                button.config(text='Save Changes')
    
    def create_vm(self):
        """Save VM configuration changes."""
        if not self.validate_inputs():
            return
        
        try:
            # Collect updated configuration
            config = {
                'vm_id': self.vm_config.vm_id,
                'name': self.name_entry.get().strip(),
                'os_type': self.os_combo.get(),
                'cpu_cores': int(self.cpu_spinbox.get()),
                'memory_mb': int(self.memory_spinbox.get()),
                'disk_size_gb': self.vm_config.disk_size_gb,  # Keep original
                'disk_path': self.vm_config.disk_path,  # Keep original
                'created_at': self.vm_config.created_at  # Keep original
            }
            
            # Set result and close dialog
            self.result = config
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save VM configuration: {e}")
