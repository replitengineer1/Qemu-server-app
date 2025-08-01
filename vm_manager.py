"""
Virtual Machine Manager - Core VM Management

Handles VM lifecycle operations, configuration, and monitoring.
"""

import os
import json
import subprocess
import threading
import time
import logging
import uuid
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, asdict
from datetime import datetime

from config.vm_config import VMConfig
from utils.monitoring import VMMonitor
from utils.system_utils import SystemUtils

@dataclass
class VMStatus:
    """VM status information."""
    vm_id: str
    name: str
    state: str  # 'stopped', 'running', 'paused', 'error'
    pid: Optional[int] = None
    cpu_usage: float = 0.0
    memory_usage: int = 0  # MB
    uptime: int = 0  # seconds
    last_updated: str = ""

class VMManager:
    """Main VM management class."""
    
    def __init__(self, config_file: str = "data/vms.json"):
        self.config_file = config_file
        self.vms: Dict[str, VMConfig] = {}
        self.vm_processes: Dict[str, subprocess.Popen] = {}
        self.vm_status: Dict[str, VMStatus] = {}
        self.monitor = VMMonitor()
        self.logger = logging.getLogger(__name__)
        self.status_callbacks: List[Callable] = []
        
        # Load existing VMs
        self.load_vms()
        
        # Start monitoring thread
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
    
    def add_status_callback(self, callback: Callable):
        """Add callback for status updates."""
        self.status_callbacks.append(callback)
    
    def _notify_status_change(self):
        """Notify all callbacks of status changes."""
        for callback in self.status_callbacks:
            try:
                callback()
            except Exception as e:
                self.logger.error(f"Error in status callback: {e}")
    
    def load_vms(self):
        """Load VM configurations from file."""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                    for vm_id, vm_data in data.items():
                        self.vms[vm_id] = VMConfig.from_dict(vm_data)
                        # Initialize status
                        self.vm_status[vm_id] = VMStatus(
                            vm_id=vm_id,
                            name=vm_data['name'],
                            state='stopped',
                            last_updated=datetime.now().isoformat()
                        )
                self.logger.info(f"Loaded {len(self.vms)} VMs")
        except Exception as e:
            self.logger.error(f"Error loading VMs: {e}")
    
    def save_vms(self):
        """Save VM configurations to file."""
        try:
            data = {vm_id: asdict(vm_config) for vm_id, vm_config in self.vms.items()}
            with open(self.config_file, 'w') as f:
                json.dump(data, f, indent=2)
            self.logger.info("VM configurations saved")
        except Exception as e:
            self.logger.error(f"Error saving VMs: {e}")
    
    def create_vm(self, name: str, cpu_cores: int, memory_mb: int, 
                  disk_size_gb: int, os_type: str = "linux") -> str:
        """Create a new virtual machine."""
        try:
            vm_id = str(uuid.uuid4())
            
            # Create VM configuration
            vm_config = VMConfig(
                vm_id=vm_id,
                name=name,
                cpu_cores=cpu_cores,
                memory_mb=memory_mb,
                disk_size_gb=disk_size_gb,
                os_type=os_type,
                disk_path=f"vms/{vm_id}.qcow2",
                created_at=datetime.now().isoformat()
            )
            
            # Create disk image
            self._create_disk_image(vm_config.disk_path, disk_size_gb)
            
            # Store configuration
            self.vms[vm_id] = vm_config
            self.vm_status[vm_id] = VMStatus(
                vm_id=vm_id,
                name=name,
                state='stopped',
                last_updated=datetime.now().isoformat()
            )
            
            # Save to file
            self.save_vms()
            
            self.logger.info(f"Created VM: {name} ({vm_id})")
            self._notify_status_change()
            
            return vm_id
            
        except Exception as e:
            self.logger.error(f"Error creating VM {name}: {e}")
            raise
    
    def _create_disk_image(self, disk_path: str, size_gb: int):
        """Create a QCOW2 disk image."""
        try:
            cmd = [
                'qemu-img', 'create', '-f', 'qcow2',
                disk_path, f"{size_gb}G"
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.logger.info(f"Created disk image: {disk_path}")
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Error creating disk image: {e.stderr}")
            raise
    
    def start_vm(self, vm_id: str) -> bool:
        """Start a virtual machine."""
        if vm_id not in self.vms:
            raise ValueError(f"VM {vm_id} not found")
        
        if vm_id in self.vm_processes:
            self.logger.warning(f"VM {vm_id} is already running")
            return False
        
        try:
            vm_config = self.vms[vm_id]
            
            # Build QEMU command
            cmd = self._build_qemu_command(vm_config)
            
            # Start the process
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Store process reference
            self.vm_processes[vm_id] = process
            
            # Update status
            self.vm_status[vm_id].state = 'running'
            self.vm_status[vm_id].pid = process.pid
            self.vm_status[vm_id].last_updated = datetime.now().isoformat()
            
            self.logger.info(f"Started VM: {vm_config.name} (PID: {process.pid})")
            self._notify_status_change()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error starting VM {vm_id}: {e}")
            if vm_id in self.vm_processes:
                del self.vm_processes[vm_id]
            self.vm_status[vm_id].state = 'error'
            self._notify_status_change()
            raise
    
    def _build_qemu_command(self, vm_config: VMConfig) -> List[str]:
        """Build QEMU command line."""
        cmd = [
            'qemu-system-x86_64',
            '-m', str(vm_config.memory_mb),
            '-smp', str(vm_config.cpu_cores),
            '-drive', f'file={vm_config.disk_path},format=qcow2',
            '-netdev', 'user,id=net0',
            '-device', 'e1000,netdev=net0',
            '-monitor', f'unix:/tmp/qemu-monitor-{vm_config.vm_id}.sock,server,nowait',
            '-daemonize',
            '-pidfile', f'/tmp/qemu-{vm_config.vm_id}.pid'
        ]
        
        # Add KVM acceleration if available
        if os.path.exists('/dev/kvm'):
            cmd.extend(['-enable-kvm'])
        
        # Add VNC display
        cmd.extend(['-vnc', f':{self._get_vnc_display(vm_config.vm_id)}'])
        
        return cmd
    
    def _get_vnc_display(self, vm_id: str) -> int:
        """Get VNC display number for VM."""
        # Simple hash-based display number to avoid conflicts
        return hash(vm_id) % 100
    
    def stop_vm(self, vm_id: str) -> bool:
        """Stop a virtual machine."""
        if vm_id not in self.vm_processes:
            self.logger.warning(f"VM {vm_id} is not running")
            return False
        
        try:
            process = self.vm_processes[vm_id]
            
            # Try graceful shutdown first via monitor
            try:
                self._send_monitor_command(vm_id, 'system_powerdown')
                # Wait a bit for graceful shutdown
                time.sleep(3)
            except:
                pass
            
            # Force kill if still running
            if process.poll() is None:
                process.terminate()
                # Wait for termination
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            
            # Clean up
            if vm_id in self.vm_processes:
                del self.vm_processes[vm_id]
            
            # Update status
            self.vm_status[vm_id].state = 'stopped'
            self.vm_status[vm_id].pid = None
            self.vm_status[vm_id].cpu_usage = 0.0
            self.vm_status[vm_id].memory_usage = 0
            self.vm_status[vm_id].uptime = 0
            self.vm_status[vm_id].last_updated = datetime.now().isoformat()
            
            # Clean up temporary files
            self._cleanup_vm_files(vm_id)
            
            self.logger.info(f"Stopped VM: {self.vms[vm_id].name}")
            self._notify_status_change()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error stopping VM {vm_id}: {e}")
            raise
    
    def _send_monitor_command(self, vm_id: str, command: str):
        """Send command to QEMU monitor."""
        try:
            import socket
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            sock.connect(f'/tmp/qemu-monitor-{vm_id}.sock')
            sock.send(f'{command}\n'.encode())
            sock.close()
        except Exception as e:
            self.logger.warning(f"Monitor command failed: {e}")
    
    def _cleanup_vm_files(self, vm_id: str):
        """Clean up temporary VM files."""
        files_to_remove = [
            f'/tmp/qemu-{vm_id}.pid',
            f'/tmp/qemu-monitor-{vm_id}.sock'
        ]
        
        for file_path in files_to_remove:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as e:
                self.logger.warning(f"Could not remove {file_path}: {e}")
    
    def restart_vm(self, vm_id: str) -> bool:
        """Restart a virtual machine."""
        try:
            if vm_id in self.vm_processes:
                self.stop_vm(vm_id)
                time.sleep(2)  # Brief pause
            
            return self.start_vm(vm_id)
            
        except Exception as e:
            self.logger.error(f"Error restarting VM {vm_id}: {e}")
            raise
    
    def delete_vm(self, vm_id: str) -> bool:
        """Delete a virtual machine and its disk."""
        if vm_id not in self.vms:
            raise ValueError(f"VM {vm_id} not found")
        
        try:
            # Stop VM if running
            if vm_id in self.vm_processes:
                self.stop_vm(vm_id)
            
            # Remove disk image
            vm_config = self.vms[vm_id]
            if os.path.exists(vm_config.disk_path):
                os.remove(vm_config.disk_path)
            
            # Remove from configurations
            del self.vms[vm_id]
            del self.vm_status[vm_id]
            
            # Save configurations
            self.save_vms()
            
            self.logger.info(f"Deleted VM: {vm_config.name}")
            self._notify_status_change()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error deleting VM {vm_id}: {e}")
            raise
    
    def get_vm_list(self) -> List[VMStatus]:
        """Get list of all VMs with their status."""
        return list(self.vm_status.values())
    
    def get_vm_config(self, vm_id: str) -> Optional[VMConfig]:
        """Get VM configuration."""
        return self.vms.get(vm_id)
    
    def get_vm_status(self, vm_id: str) -> Optional[VMStatus]:
        """Get VM status."""
        return self.vm_status.get(vm_id)
    
    def _monitoring_loop(self):
        """Background monitoring loop."""
        while self.monitoring_active:
            try:
                self._update_vm_status()
                time.sleep(5)  # Update every 5 seconds
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                time.sleep(5)
    
    def _update_vm_status(self):
        """Update status for all running VMs."""
        for vm_id in list(self.vm_processes.keys()):
            try:
                process = self.vm_processes[vm_id]
                
                # Check if process is still running
                if process.poll() is not None:
                    # Process has terminated
                    self.logger.warning(f"VM {vm_id} process terminated unexpectedly")
                    del self.vm_processes[vm_id]
                    self.vm_status[vm_id].state = 'stopped'
                    self.vm_status[vm_id].pid = None
                    self.vm_status[vm_id].cpu_usage = 0.0
                    self.vm_status[vm_id].memory_usage = 0
                    self.vm_status[vm_id].uptime = 0
                    self._cleanup_vm_files(vm_id)
                    continue
                
                # Update resource usage
                pid = process.pid
                if pid:
                    cpu_usage, memory_usage = self.monitor.get_process_stats(pid)
                    
                    self.vm_status[vm_id].cpu_usage = cpu_usage
                    self.vm_status[vm_id].memory_usage = memory_usage
                    self.vm_status[vm_id].last_updated = datetime.now().isoformat()
                
            except Exception as e:
                self.logger.error(f"Error updating status for VM {vm_id}: {e}")
    
    def shutdown(self):
        """Shutdown the VM manager."""
        self.logger.info("Shutting down VM Manager")
        
        # Stop monitoring
        self.monitoring_active = False
        
        # Stop all running VMs
        for vm_id in list(self.vm_processes.keys()):
            try:
                self.stop_vm(vm_id)
            except Exception as e:
                self.logger.error(f"Error stopping VM {vm_id} during shutdown: {e}")
        
        # Wait for monitor thread to finish
        if self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
