"""
Virtual Machine Manager - Main GUI Window

Main application window with VM list, controls, and status display.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import logging
from typing import Optional

from gui.vm_config_dialog import VMConfigDialog
from gui.console_window import ConsoleWindow
from vm_manager import VMManager, VMStatus
from config.settings import Settings

class MainWindow:
    """Main application window."""
    
    def __init__(self, root: tk.Tk, vm_manager: VMManager, settings: Settings):
        self.root = root
        self.vm_manager = vm_manager
        self.settings = settings
        self.logger = logging.getLogger(__name__)
        self.console_windows = {}
        
        # Setup window
        self.setup_window()
        self.create_widgets()
        self.setup_bindings()
        
        # Register for status updates
        self.vm_manager.add_status_callback(self.refresh_vm_list)
        
        # Initial refresh
        self.refresh_vm_list()
        
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_window(self):
        """Setup main window properties."""
        self.root.title("Virtual Machine Manager")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)
        
        # Center window
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - self.root.winfo_width()) // 2
        y = (self.root.winfo_screenheight() - self.root.winfo_height()) // 2
        self.root.geometry(f"+{x}+{y}")
    
    def create_widgets(self):
        """Create and layout all widgets."""
        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Toolbar
        self.create_toolbar(main_frame)
        
        # Main content area
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # VM list
        self.create_vm_list(content_frame)
        
        # Status bar
        self.create_status_bar(main_frame)
    
    def create_toolbar(self, parent):
        """Create toolbar with VM operation buttons."""
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill=tk.X)
        
        # VM operations
        ttk.Button(toolbar, text="Create VM", command=self.create_vm).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Start", command=self.start_vm).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Stop", command=self.stop_vm).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Restart", command=self.restart_vm).pack(side=tk.LEFT, padx=(0, 5))
        
        # Separator
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        # Additional operations
        ttk.Button(toolbar, text="Console", command=self.open_console).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Delete", command=self.delete_vm).pack(side=tk.LEFT, padx=(0, 5))
        
        # Separator
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        # Refresh and settings
        ttk.Button(toolbar, text="Refresh", command=self.refresh_vm_list).pack(side=tk.LEFT, padx=(0, 5))
        
        # Status indicator
        self.status_var = tk.StringVar(value="Ready")
        status_label = ttk.Label(toolbar, textvariable=self.status_var)
        status_label.pack(side=tk.RIGHT)
    
    def create_vm_list(self, parent):
        """Create VM list with details."""
        # Create notebook for different views
        notebook = ttk.Notebook(parent)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # VM List tab
        list_frame = ttk.Frame(notebook)
        notebook.add(list_frame, text="Virtual Machines")
        
        # Treeview for VM list
        columns = ('Name', 'Status', 'CPU', 'Memory', 'Uptime', 'PID')
        self.vm_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)
        
        # Configure columns
        self.vm_tree.heading('Name', text='VM Name')
        self.vm_tree.heading('Status', text='Status')
        self.vm_tree.heading('CPU', text='CPU %')
        self.vm_tree.heading('Memory', text='Memory (MB)')
        self.vm_tree.heading('Uptime', text='Uptime')
        self.vm_tree.heading('PID', text='PID')
        
        # Configure column widths
        self.vm_tree.column('Name', width=150)
        self.vm_tree.column('Status', width=80)
        self.vm_tree.column('CPU', width=80)
        self.vm_tree.column('Memory', width=100)
        self.vm_tree.column('Uptime', width=100)
        self.vm_tree.column('PID', width=80)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.vm_tree.yview)
        h_scrollbar = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=self.vm_tree.xview)
        self.vm_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview and scrollbars
        self.vm_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Details panel
        details_frame = ttk.LabelFrame(parent, text="VM Details")
        details_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.details_text = tk.Text(details_frame, height=8, wrap=tk.WORD)
        details_scroll = ttk.Scrollbar(details_frame, orient=tk.VERTICAL, command=self.details_text.yview)
        self.details_text.configure(yscrollcommand=details_scroll.set)
        
        self.details_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        details_scroll.pack(side=tk.RIGHT, fill=tk.Y)
    
    def create_status_bar(self, parent):
        """Create status bar."""
        status_frame = ttk.Frame(parent)
        status_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Separator(status_frame, orient=tk.HORIZONTAL).pack(fill=tk.X)
        
        status_content = ttk.Frame(status_frame)
        status_content.pack(fill=tk.X, pady=(5, 0))
        
        # VM count
        self.vm_count_var = tk.StringVar(value="VMs: 0")
        ttk.Label(status_content, textvariable=self.vm_count_var).pack(side=tk.LEFT)
        
        # Running count
        self.running_count_var = tk.StringVar(value="Running: 0")
        ttk.Label(status_content, textvariable=self.running_count_var).pack(side=tk.LEFT, padx=(20, 0))
        
        # System resources
        self.system_resources_var = tk.StringVar(value="System: OK")
        ttk.Label(status_content, textvariable=self.system_resources_var).pack(side=tk.RIGHT)
    
    def setup_bindings(self):
        """Setup event bindings."""
        # VM tree selection
        self.vm_tree.bind('<<TreeviewSelect>>', self.on_vm_select)
        
        # Double-click to open console
        self.vm_tree.bind('<Double-1>', lambda e: self.open_console())
        
        # Context menu
        self.vm_tree.bind('<Button-3>', self.show_context_menu)
        
        # Keyboard shortcuts
        self.root.bind('<F5>', lambda e: self.refresh_vm_list())
        self.root.bind('<Delete>', lambda e: self.delete_vm())
    
    def create_vm(self):
        """Show create VM dialog."""
        try:
            dialog = VMConfigDialog(self.root, "Create Virtual Machine")
            if dialog.result:
                config = dialog.result
                
                # Show progress
                self.status_var.set("Creating VM...")
                self.root.update()
                
                # Create VM in background thread
                def create_thread():
                    try:
                        vm_id = self.vm_manager.create_vm(
                            name=config['name'],
                            cpu_cores=config['cpu_cores'],
                            memory_mb=config['memory_mb'],
                            disk_size_gb=config['disk_size_gb'],
                            os_type=config['os_type']
                        )
                        
                        # Update UI in main thread
                        self.root.after(0, lambda: self.on_vm_created(config['name']))
                        
                    except Exception as e:
                        self.logger.error(f"Error creating VM: {e}")
                        self.root.after(0, lambda: messagebox.showerror(
                            "Error", f"Failed to create VM: {e}"
                        ))
                    finally:
                        self.root.after(0, lambda: self.status_var.set("Ready"))
                
                threading.Thread(target=create_thread, daemon=True).start()
                
        except Exception as e:
            self.logger.error(f"Error in create VM dialog: {e}")
            messagebox.showerror("Error", f"Failed to open create VM dialog: {e}")
    
    def on_vm_created(self, vm_name: str):
        """Handle successful VM creation."""
        messagebox.showinfo("Success", f"VM '{vm_name}' created successfully!")
        self.refresh_vm_list()
    
    def start_vm(self):
        """Start selected VM."""
        vm_id = self.get_selected_vm_id()
        if not vm_id:
            messagebox.showwarning("Warning", "Please select a VM to start.")
            return
        
        try:
            self.status_var.set("Starting VM...")
            self.root.update()
            
            def start_thread():
                try:
                    success = self.vm_manager.start_vm(vm_id)
                    if success:
                        self.root.after(0, lambda: messagebox.showinfo(
                            "Success", "VM started successfully!"
                        ))
                    else:
                        self.root.after(0, lambda: messagebox.showwarning(
                            "Warning", "VM is already running."
                        ))
                except Exception as e:
                    self.logger.error(f"Error starting VM: {e}")
                    self.root.after(0, lambda: messagebox.showerror(
                        "Error", f"Failed to start VM: {e}"
                    ))
                finally:
                    self.root.after(0, lambda: self.status_var.set("Ready"))
            
            threading.Thread(target=start_thread, daemon=True).start()
            
        except Exception as e:
            self.logger.error(f"Error starting VM: {e}")
            messagebox.showerror("Error", f"Failed to start VM: {e}")
    
    def stop_vm(self):
        """Stop selected VM."""
        vm_id = self.get_selected_vm_id()
        if not vm_id:
            messagebox.showwarning("Warning", "Please select a VM to stop.")
            return
        
        # Confirm stop
        vm_config = self.vm_manager.get_vm_config(vm_id)
        if vm_config and not messagebox.askyesno("Confirm", f"Stop VM '{vm_config.name}'?"):
            return
        
        try:
            self.status_var.set("Stopping VM...")
            self.root.update()
            
            def stop_thread():
                try:
                    success = self.vm_manager.stop_vm(vm_id)
                    if success:
                        self.root.after(0, lambda: messagebox.showinfo(
                            "Success", "VM stopped successfully!"
                        ))
                    else:
                        self.root.after(0, lambda: messagebox.showwarning(
                            "Warning", "VM is not running."
                        ))
                except Exception as e:
                    self.logger.error(f"Error stopping VM: {e}")
                    self.root.after(0, lambda: messagebox.showerror(
                        "Error", f"Failed to stop VM: {e}"
                    ))
                finally:
                    self.root.after(0, lambda: self.status_var.set("Ready"))
            
            threading.Thread(target=stop_thread, daemon=True).start()
            
        except Exception as e:
            self.logger.error(f"Error stopping VM: {e}")
            messagebox.showerror("Error", f"Failed to stop VM: {e}")
    
    def restart_vm(self):
        """Restart selected VM."""
        vm_id = self.get_selected_vm_id()
        if not vm_id:
            messagebox.showwarning("Warning", "Please select a VM to restart.")
            return
        
        # Confirm restart
        vm_config = self.vm_manager.get_vm_config(vm_id)
        if vm_config and not messagebox.askyesno("Confirm", f"Restart VM '{vm_config.name}'?"):
            return
        
        try:
            self.status_var.set("Restarting VM...")
            self.root.update()
            
            def restart_thread():
                try:
                    success = self.vm_manager.restart_vm(vm_id)
                    if success:
                        self.root.after(0, lambda: messagebox.showinfo(
                            "Success", "VM restarted successfully!"
                        ))
                except Exception as e:
                    self.logger.error(f"Error restarting VM: {e}")
                    self.root.after(0, lambda: messagebox.showerror(
                        "Error", f"Failed to restart VM: {e}"
                    ))
                finally:
                    self.root.after(0, lambda: self.status_var.set("Ready"))
            
            threading.Thread(target=restart_thread, daemon=True).start()
            
        except Exception as e:
            self.logger.error(f"Error restarting VM: {e}")
            messagebox.showerror("Error", f"Failed to restart VM: {e}")
    
    def delete_vm(self):
        """Delete selected VM."""
        vm_id = self.get_selected_vm_id()
        if not vm_id:
            messagebox.showwarning("Warning", "Please select a VM to delete.")
            return
        
        # Confirm deletion
        vm_config = self.vm_manager.get_vm_config(vm_id)
        if vm_config and not messagebox.askyesno(
            "Confirm Deletion", 
            f"Delete VM '{vm_config.name}'?\n\nThis will permanently delete the VM and its disk image."
        ):
            return
        
        try:
            self.status_var.set("Deleting VM...")
            self.root.update()
            
            def delete_thread():
                try:
                    success = self.vm_manager.delete_vm(vm_id)
                    if success:
                        self.root.after(0, lambda: messagebox.showinfo(
                            "Success", "VM deleted successfully!"
                        ))
                except Exception as e:
                    self.logger.error(f"Error deleting VM: {e}")
                    self.root.after(0, lambda: messagebox.showerror(
                        "Error", f"Failed to delete VM: {e}"
                    ))
                finally:
                    self.root.after(0, lambda: self.status_var.set("Ready"))
            
            threading.Thread(target=delete_thread, daemon=True).start()
            
        except Exception as e:
            self.logger.error(f"Error deleting VM: {e}")
            messagebox.showerror("Error", f"Failed to delete VM: {e}")
    
    def open_console(self):
        """Open console window for selected VM."""
        vm_id = self.get_selected_vm_id()
        if not vm_id:
            messagebox.showwarning("Warning", "Please select a VM to open console.")
            return
        
        vm_status = self.vm_manager.get_vm_status(vm_id)
        if vm_status and vm_status.state != 'running':
            messagebox.showwarning("Warning", "VM must be running to open console.")
            return
        
        # Check if console already open
        if vm_id in self.console_windows:
            # Bring to front
            self.console_windows[vm_id].focus()
            return
        
        try:
            # Open console window
            console_window = ConsoleWindow(self.root, vm_id, self.vm_manager)
            self.console_windows[vm_id] = console_window
            
            # Remove from tracking when closed
            def on_console_close():
                if vm_id in self.console_windows:
                    del self.console_windows[vm_id]
            
            console_window.on_close_callback = on_console_close
            
        except Exception as e:
            self.logger.error(f"Error opening console: {e}")
            messagebox.showerror("Error", f"Failed to open console: {e}")
    
    def get_selected_vm_id(self) -> Optional[str]:
        """Get selected VM ID from tree."""
        selection = self.vm_tree.selection()
        if not selection:
            return None
        
        # VM ID is stored as the item identifier
        return selection[0]
    
    def refresh_vm_list(self):
        """Refresh the VM list display."""
        try:
            # Clear existing items
            for item in self.vm_tree.get_children():
                self.vm_tree.delete(item)
            
            # Get VM list
            vm_list = self.vm_manager.get_vm_list()
            
            # Add VMs to tree
            for vm_status in vm_list:
                # Format uptime
                uptime_str = self.format_uptime(vm_status.uptime)
                
                # Format memory
                memory_str = f"{vm_status.memory_usage}"
                
                # Format CPU
                cpu_str = f"{vm_status.cpu_usage:.1f}"
                
                # Insert into tree
                self.vm_tree.insert('', tk.END, iid=vm_status.vm_id, values=(
                    vm_status.name,
                    vm_status.state.capitalize(),
                    cpu_str,
                    memory_str,
                    uptime_str,
                    vm_status.pid or ""
                ))
            
            # Update status bar
            total_vms = len(vm_list)
            running_vms = sum(1 for vm in vm_list if vm.state == 'running')
            
            self.vm_count_var.set(f"VMs: {total_vms}")
            self.running_count_var.set(f"Running: {running_vms}")
            
        except Exception as e:
            self.logger.error(f"Error refreshing VM list: {e}")
    
    def format_uptime(self, uptime_seconds: int) -> str:
        """Format uptime in human readable format."""
        if uptime_seconds == 0:
            return ""
        
        hours = uptime_seconds // 3600
        minutes = (uptime_seconds % 3600) // 60
        
        if hours > 0:
            return f"{hours}h {minutes}m"
        elif minutes > 0:
            return f"{minutes}m"
        else:
            return f"{uptime_seconds}s"
    
    def on_vm_select(self, event):
        """Handle VM selection change."""
        vm_id = self.get_selected_vm_id()
        if not vm_id:
            self.details_text.delete(1.0, tk.END)
            return
        
        # Get VM details
        vm_config = self.vm_manager.get_vm_config(vm_id)
        vm_status = self.vm_manager.get_vm_status(vm_id)
        
        if not vm_config or not vm_status:
            return
        
        # Format details
        details = f"""VM Configuration:
Name: {vm_config.name}
ID: {vm_config.vm_id}
CPU Cores: {vm_config.cpu_cores}
Memory: {vm_config.memory_mb} MB
Disk Size: {vm_config.disk_size_gb} GB
OS Type: {vm_config.os_type}
Disk Path: {vm_config.disk_path}
Created: {vm_config.created_at}

Current Status:
State: {vm_status.state.capitalize()}
PID: {vm_status.pid or 'N/A'}
CPU Usage: {vm_status.cpu_usage:.1f}%
Memory Usage: {vm_status.memory_usage} MB
Last Updated: {vm_status.last_updated}
"""
        
        # Update details display
        self.details_text.delete(1.0, tk.END)
        self.details_text.insert(1.0, details)
    
    def show_context_menu(self, event):
        """Show context menu for VM operations."""
        # Select item under cursor
        item = self.vm_tree.identify_row(event.y)
        if item:
            self.vm_tree.selection_set(item)
            
            # Create context menu
            context_menu = tk.Menu(self.root, tearoff=0)
            context_menu.add_command(label="Start", command=self.start_vm)
            context_menu.add_command(label="Stop", command=self.stop_vm)
            context_menu.add_command(label="Restart", command=self.restart_vm)
            context_menu.add_separator()
            context_menu.add_command(label="Console", command=self.open_console)
            context_menu.add_separator()
            context_menu.add_command(label="Delete", command=self.delete_vm)
            
            # Show menu
            try:
                context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                context_menu.grab_release()
    
    def on_closing(self):
        """Handle application closing."""
        try:
            # Close all console windows
            for console_window in list(self.console_windows.values()):
                console_window.close()
            
            # Shutdown VM manager
            self.vm_manager.shutdown()
            
            # Destroy root window
            self.root.destroy()
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}")
            self.root.destroy()
