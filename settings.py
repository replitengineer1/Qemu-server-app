"""
Virtual Machine Manager - Application Settings

Manages application configuration and user preferences.
"""

import json
import os
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict

@dataclass
class AppSettings:
    """Application settings data class."""
    # Window settings
    window_width: int = 900
    window_height: int = 600
    window_x: Optional[int] = None
    window_y: Optional[int] = None
    window_maximized: bool = False
    
    # VM settings
    default_cpu_cores: int = 2
    default_memory_mb: int = 1024
    default_disk_size_gb: int = 20
    default_os_type: str = "linux"
    
    # Paths
    vm_storage_path: str = "vms"
    iso_storage_path: str = "iso"
    screenshot_path: str = "screenshots"
    
    # VNC settings
    vnc_port_range_start: int = 5900
    vnc_port_range_end: int = 5999
    
    # Monitoring settings
    monitoring_interval: int = 5  # seconds
    enable_resource_monitoring: bool = True
    
    # Logging settings
    log_level: str = "INFO"
    log_file: str = "vm_manager.log"
    max_log_files: int = 5

class Settings:
    """Settings manager class."""
    
    def __init__(self, config_file: str = "data/settings.json"):
        self.config_file = config_file
        self.logger = logging.getLogger(__name__)
        self.settings = AppSettings()
        
        # Ensure data directory exists
        os.makedirs(os.path.dirname(config_file), exist_ok=True)
        
        # Load settings
        self.load_settings()
    
    def load_settings(self):
        """Load settings from file."""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                    
                    # Update settings with loaded data
                    for key, value in data.items():
                        if hasattr(self.settings, key):
                            setattr(self.settings, key, value)
                
                self.logger.info("Settings loaded successfully")
            else:
                # Create default settings file
                self.save_settings()
                self.logger.info("Created default settings file")
                
        except Exception as e:
            self.logger.error(f"Error loading settings: {e}")
            # Use default settings
            self.settings = AppSettings()
    
    def save_settings(self):
        """Save settings to file."""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(asdict(self.settings), f, indent=2)
            
            self.logger.info("Settings saved successfully")
            
        except Exception as e:
            self.logger.error(f"Error saving settings: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get setting value."""
        return getattr(self.settings, key, default)
    
    def set(self, key: str, value: Any):
        """Set setting value."""
        if hasattr(self.settings, key):
            setattr(self.settings, key, value)
        else:
            self.logger.warning(f"Unknown setting: {key}")
    
    def get_vm_storage_path(self) -> str:
        """Get VM storage directory path."""
        path = self.settings.vm_storage_path
        os.makedirs(path, exist_ok=True)
        return path
    
    def get_iso_storage_path(self) -> str:
        """Get ISO storage directory path."""
        path = self.settings.iso_storage_path
        os.makedirs(path, exist_ok=True)
        return path
    
    def get_screenshot_path(self) -> str:
        """Get screenshot directory path."""
        path = self.settings.screenshot_path
        os.makedirs(path, exist_ok=True)
        return path
    
    def get_next_vnc_port(self) -> int:
        """Get next available VNC port."""
        import socket
        
        for port in range(self.settings.vnc_port_range_start, 
                         self.settings.vnc_port_range_end + 1):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.bind(('localhost', port))
                    return port
            except OSError:
                continue
        
        # If no port available, return default
        return self.settings.vnc_port_range_start
    
    def update_window_geometry(self, width: int, height: int, x: int, y: int, maximized: bool = False):
        """Update window geometry settings."""
        self.settings.window_width = width
        self.settings.window_height = height
        self.settings.window_x = x
        self.settings.window_y = y
        self.settings.window_maximized = maximized
        
        # Save immediately
        self.save_settings()
    
    def get_window_geometry(self) -> tuple:
        """Get window geometry settings."""
        return (
            self.settings.window_width,
            self.settings.window_height,
            self.settings.window_x,
            self.settings.window_y,
            self.settings.window_maximized
        )
    
    def reset_to_defaults(self):
        """Reset all settings to defaults."""
        self.settings = AppSettings()
        self.save_settings()
        self.logger.info("Settings reset to defaults")
    
    def export_settings(self, file_path: str):
        """Export settings to specified file."""
        try:
            with open(file_path, 'w') as f:
                json.dump(asdict(self.settings), f, indent=2)
            
            self.logger.info(f"Settings exported to {file_path}")
            
        except Exception as e:
            self.logger.error(f"Error exporting settings: {e}")
            raise
    
    def import_settings(self, file_path: str):
        """Import settings from specified file."""
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            # Validate and update settings
            new_settings = AppSettings()
            for key, value in data.items():
                if hasattr(new_settings, key):
                    setattr(new_settings, key, value)
            
            self.settings = new_settings
            self.save_settings()
            
            self.logger.info(f"Settings imported from {file_path}")
            
        except Exception as e:
            self.logger.error(f"Error importing settings: {e}")
            raise
