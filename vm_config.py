"""
Virtual Machine Manager - VM Configuration

VM configuration data structures and utilities.
"""

import json
import os
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional
from datetime import datetime

@dataclass
class VMConfig:
    """Virtual Machine configuration."""
    vm_id: str
    name: str
    cpu_cores: int
    memory_mb: int
    disk_size_gb: int
    os_type: str
    disk_path: str
    created_at: str
    
    # Optional fields
    description: str = ""
    boot_order: str = "cd"  # cd = CD/DVD first, then hard disk
    iso_file: Optional[str] = None
    network_type: str = "user"  # user, bridge, none
    vnc_port: Optional[int] = None
    monitor_port: Optional[int] = None
    
    # Advanced settings
    enable_kvm: bool = True
    enable_audio: bool = False
    usb_support: bool = False
    
    # Resource limits
    cpu_limit: Optional[float] = None  # CPU usage limit percentage
    memory_balloon: bool = False  # Enable memory ballooning
    
    # Snapshot settings
    snapshot_enabled: bool = True
    auto_snapshot: bool = False
    snapshot_interval: int = 24  # hours
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'VMConfig':
        """Create from dictionary."""
        # Handle missing fields with defaults
        defaults = {
            'description': "",
            'boot_order': "cd",
            'iso_file': None,
            'network_type': "user",
            'vnc_port': None,
            'monitor_port': None,
            'enable_kvm': True,
            'enable_audio': False,
            'usb_support': False,
            'cpu_limit': None,
            'memory_balloon': False,
            'snapshot_enabled': True,
            'auto_snapshot': False,
            'snapshot_interval': 24
        }
        
        # Merge with defaults
        config_data = {**defaults, **data}
        
        return cls(**config_data)
    
    def validate(self) -> bool:
        """Validate VM configuration."""
        errors = []
        
        # Check required fields
        if not self.vm_id:
            errors.append("VM ID is required")
        
        if not self.name:
            errors.append("VM name is required")
        
        if self.cpu_cores < 1 or self.cpu_cores > 32:
            errors.append("CPU cores must be between 1 and 32")
        
        if self.memory_mb < 128:
            errors.append("Memory must be at least 128 MB")
        
        if self.disk_size_gb < 1:
            errors.append("Disk size must be at least 1 GB")
        
        # Check OS type
        valid_os_types = ['linux', 'windows', 'freebsd', 'openbsd', 'netbsd', 'other']
        if self.os_type not in valid_os_types:
            errors.append(f"OS type must be one of: {', '.join(valid_os_types)}")
        
        # Check ISO file if specified
        if self.iso_file and not os.path.exists(self.iso_file):
            errors.append(f"ISO file not found: {self.iso_file}")
        
        # Check network type
        valid_network_types = ['user', 'bridge', 'none']
        if self.network_type not in valid_network_types:
            errors.append(f"Network type must be one of: {', '.join(valid_network_types)}")
        
        if errors:
            raise ValueError(f"VM configuration errors: {'; '.join(errors)}")
        
        return True
    
    def get_qemu_args(self) -> list:
        """Generate QEMU command line arguments."""
        args = []
        
        # Basic system configuration
        args.extend(['-m', str(self.memory_mb)])
        args.extend(['-smp', str(self.cpu_cores)])
        
        # Disk configuration
        args.extend(['-drive', f'file={self.disk_path},format=qcow2,if=virtio'])
        
        # Boot order
        if self.iso_file and os.path.exists(self.iso_file):
            args.extend(['-cdrom', self.iso_file])
            args.extend(['-boot', 'd'])  # Boot from CD first
        else:
            args.extend(['-boot', 'c'])  # Boot from hard disk
        
        # Network configuration
        if self.network_type == 'user':
            args.extend(['-netdev', 'user,id=net0'])
            args.extend(['-device', 'virtio-net-pci,netdev=net0'])
        elif self.network_type == 'bridge':
            args.extend(['-netdev', 'bridge,id=net0,br=virbr0'])
            args.extend(['-device', 'virtio-net-pci,netdev=net0'])
        # No network for 'none'
        
        # VNC display
        if self.vnc_port:
            display_num = self.vnc_port - 5900
            args.extend(['-vnc', f':{display_num}'])
        
        # Monitor socket
        if self.monitor_port:
            args.extend(['-monitor', f'tcp:localhost:{self.monitor_port},server,nowait'])
        
        # KVM acceleration
        if self.enable_kvm and os.path.exists('/dev/kvm'):
            args.extend(['-enable-kvm'])
        
        # Audio support
        if self.enable_audio:
            args.extend(['-audiodev', 'pulse,id=audio0'])
            args.extend(['-device', 'intel-hda'])
            args.extend(['-device', 'hda-duplex,audiodev=audio0'])
        
        # USB support
        if self.usb_support:
            args.extend(['-usb'])
            args.extend(['-device', 'usb-tablet'])
        
        # CPU limit
        if self.cpu_limit:
            # This would require additional process management
            pass
        
        # Machine type based on OS
        if self.os_type == 'windows':
            args.extend(['-machine', 'pc-i440fx-2.12'])
        else:
            args.extend(['-machine', 'pc'])
        
        return args
    
    def estimate_resource_usage(self) -> Dict[str, Any]:
        """Estimate resource usage for this VM."""
        # Basic estimates
        memory_overhead = max(64, self.memory_mb * 0.1)  # 10% overhead, min 64MB
        total_memory = self.memory_mb + memory_overhead
        
        # CPU usage estimate (rough)
        cpu_usage = min(100, self.cpu_cores * 25)  # Assume 25% per core max
        
        # Disk usage
        disk_usage = self.disk_size_gb * 1024  # MB
        
        return {
            'memory_mb': total_memory,
            'cpu_percent': cpu_usage,
            'disk_mb': disk_usage,
            'network_bandwidth_mbps': 100  # Estimated max
        }
    
    def get_display_info(self) -> Dict[str, str]:
        """Get display information for UI."""
        info = {
            'Name': self.name,
            'OS Type': self.os_type.title(),
            'CPU': f"{self.cpu_cores} cores",
            'Memory': f"{self.memory_mb} MB",
            'Disk': f"{self.disk_size_gb} GB",
            'Created': self.created_at
        }
        
        if self.description:
            info['Description'] = self.description
        
        if self.iso_file:
            info['ISO File'] = os.path.basename(self.iso_file)
        
        return info
    
    def clone(self, new_name: str, new_vm_id: str) -> 'VMConfig':
        """Create a clone of this VM configuration."""
        clone_config = VMConfig(
            vm_id=new_vm_id,
            name=new_name,
            cpu_cores=self.cpu_cores,
            memory_mb=self.memory_mb,
            disk_size_gb=self.disk_size_gb,
            os_type=self.os_type,
            disk_path=f"vms/{new_vm_id}.qcow2",
            created_at=datetime.now().isoformat(),
            description=f"Clone of {self.name}",
            boot_order=self.boot_order,
            iso_file=self.iso_file,
            network_type=self.network_type,
            enable_kvm=self.enable_kvm,
            enable_audio=self.enable_audio,
            usb_support=self.usb_support,
            memory_balloon=self.memory_balloon,
            snapshot_enabled=self.snapshot_enabled
        )
        
        return clone_config


class VMConfigManager:
    """Manager for VM configurations."""
    
    def __init__(self, config_dir: str = "data"):
        self.config_dir = config_dir
        os.makedirs(config_dir, exist_ok=True)
    
    def save_config(self, vm_config: VMConfig):
        """Save VM configuration to file."""
        config_file = os.path.join(self.config_dir, f"{vm_config.vm_id}.json")
        
        with open(config_file, 'w') as f:
            json.dump(vm_config.to_dict(), f, indent=2)
    
    def load_config(self, vm_id: str) -> Optional[VMConfig]:
        """Load VM configuration from file."""
        config_file = os.path.join(self.config_dir, f"{vm_id}.json")
        
        if not os.path.exists(config_file):
            return None
        
        with open(config_file, 'r') as f:
            data = json.load(f)
        
        return VMConfig.from_dict(data)
    
    def delete_config(self, vm_id: str):
        """Delete VM configuration file."""
        config_file = os.path.join(self.config_dir, f"{vm_id}.json")
        
        if os.path.exists(config_file):
            os.remove(config_file)
    
    def list_configs(self) -> list:
        """List all VM configuration files."""
        configs = []
        
        for filename in os.listdir(self.config_dir):
            if filename.endswith('.json') and filename != 'settings.json':
                vm_id = filename[:-5]  # Remove .json extension
                config = self.load_config(vm_id)
                if config:
                    configs.append(config)
        
        return configs
