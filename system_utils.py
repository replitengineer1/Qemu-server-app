"""
Virtual Machine Manager - System Utilities

System-level utilities for VM management and resource monitoring.
"""

import os
import subprocess
import shutil
import psutil
import logging
from typing import Dict, List, Optional, Tuple
import platform

class SystemUtils:
    """System utilities for VM management."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def check_virtualization_support(self) -> Dict[str, bool]:
        """Check system virtualization support."""
        support = {
            'kvm': False,
            'vt_x': False,
            'amd_v': False,
            'nested_virtualization': False
        }
        
        try:
            # Check for KVM device
            support['kvm'] = os.path.exists('/dev/kvm')
            
            # Check CPU flags
            if os.path.exists('/proc/cpuinfo'):
                with open('/proc/cpuinfo', 'r') as f:
                    cpuinfo = f.read()
                    support['vt_x'] = 'vmx' in cpuinfo
                    support['amd_v'] = 'svm' in cpuinfo
            
            # Check for nested virtualization
            nested_files = [
                '/sys/module/kvm_intel/parameters/nested',
                '/sys/module/kvm_amd/parameters/nested'
            ]
            
            for nested_file in nested_files:
                if os.path.exists(nested_file):
                    try:
                        with open(nested_file, 'r') as f:
                            content = f.read().strip()
                            if content in ['1', 'Y', 'y']:
                                support['nested_virtualization'] = True
                                break
                    except:
                        pass
                        
        except Exception as e:
            self.logger.error(f"Error checking virtualization support: {e}")
        
        return support
    
    def get_system_resources(self) -> Dict[str, any]:
        """Get current system resource usage."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            
            # Memory usage
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Disk usage
            disk_usage = psutil.disk_usage('/')
            
            # Network stats
            network = psutil.net_io_counters()
            
            return {
                'cpu': {
                    'percent': cpu_percent,
                    'count': cpu_count,
                    'frequency': cpu_freq.current if cpu_freq else None
                },
                'memory': {
                    'total': memory.total,
                    'available': memory.available,
                    'percent': memory.percent,
                    'used': memory.used
                },
                'swap': {
                    'total': swap.total,
                    'used': swap.used,
                    'percent': swap.percent
                },
                'disk': {
                    'total': disk_usage.total,
                    'used': disk_usage.used,
                    'free': disk_usage.free,
                    'percent': (disk_usage.used / disk_usage.total) * 100
                },
                'network': {
                    'bytes_sent': network.bytes_sent,
                    'bytes_recv': network.bytes_recv,
                    'packets_sent': network.packets_sent,
                    'packets_recv': network.packets_recv
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error getting system resources: {e}")
            return {}
    
    def check_qemu_installation(self) -> Dict[str, any]:
        """Check QEMU installation and capabilities."""
        qemu_info = {
            'installed': False,
            'version': None,
            'architectures': [],
            'accelerators': [],
            'path': None
        }
        
        try:
            # Check if qemu-system-x86_64 is available
            result = subprocess.run(
                ['qemu-system-x86_64', '--version'],
                capture_output=True,
                text=True,
                check=True
            )
            
            qemu_info['installed'] = True
            qemu_info['version'] = result.stdout.strip().split('\n')[0]
            qemu_info['path'] = shutil.which('qemu-system-x86_64')
            
            # Check available architectures
            qemu_binaries = [
                'qemu-system-x86_64',
                'qemu-system-i386',
                'qemu-system-arm',
                'qemu-system-aarch64'
            ]
            
            for binary in qemu_binaries:
                if shutil.which(binary):
                    arch = binary.replace('qemu-system-', '')
                    qemu_info['architectures'].append(arch)
            
            # Check available accelerators
            result = subprocess.run(
                ['qemu-system-x86_64', '-accel', 'help'],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'kvm' in line.lower():
                        qemu_info['accelerators'].append('kvm')
                    elif 'tcg' in line.lower():
                        qemu_info['accelerators'].append('tcg')
                    elif 'hvf' in line.lower():  # macOS Hypervisor.framework
                        qemu_info['accelerators'].append('hvf')
            
        except subprocess.CalledProcessError:
            pass
        except Exception as e:
            self.logger.error(f"Error checking QEMU installation: {e}")
        
        return qemu_info
    
    def get_available_disk_space(self, path: str = ".") -> int:
        """Get available disk space in bytes."""
        try:
            disk_usage = psutil.disk_usage(path)
            return disk_usage.free
        except Exception as e:
            self.logger.error(f"Error getting disk space: {e}")
            return 0
    
    def create_directory(self, path: str, mode: int = 0o755) -> bool:
        """Create directory with specified permissions."""
        try:
            os.makedirs(path, mode=mode, exist_ok=True)
            return True
        except Exception as e:
            self.logger.error(f"Error creating directory {path}: {e}")
            return False
    
    def remove_directory(self, path: str) -> bool:
        """Remove directory and all contents."""
        try:
            shutil.rmtree(path)
            return True
        except Exception as e:
            self.logger.error(f"Error removing directory {path}: {e}")
            return False
    
    def copy_file(self, src: str, dst: str) -> bool:
        """Copy file from source to destination."""
        try:
            shutil.copy2(src, dst)
            return True
        except Exception as e:
            self.logger.error(f"Error copying file {src} to {dst}: {e}")
            return False
    
    def get_file_size(self, path: str) -> int:
        """Get file size in bytes."""
        try:
            return os.path.getsize(path)
        except Exception as e:
            self.logger.error(f"Error getting file size {path}: {e}")
            return 0
    
    def is_port_available(self, port: int, host: str = 'localhost') -> bool:
        """Check if port is available."""
        import socket
        
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind((host, port))
                return True
        except OSError:
            return False
    
    def find_available_port(self, start_port: int, end_port: int, host: str = 'localhost') -> Optional[int]:
        """Find an available port in the specified range."""
        for port in range(start_port, end_port + 1):
            if self.is_port_available(port, host):
                return port
        return None
    
    def get_process_info(self, pid: int) -> Optional[Dict[str, any]]:
        """Get process information."""
        try:
            process = psutil.Process(pid)
            return {
                'pid': process.pid,
                'name': process.name(),
                'status': process.status(),
                'cpu_percent': process.cpu_percent(),
                'memory_info': process.memory_info(),
                'create_time': process.create_time(),
                'cmdline': process.cmdline()
            }
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self.logger.warning(f"Cannot get process info for PID {pid}: {e}")
            return None
    
    def kill_process(self, pid: int, force: bool = False) -> bool:
        """Kill process by PID."""
        try:
            process = psutil.Process(pid)
            
            if force:
                process.kill()
            else:
                process.terminate()
            
            # Wait for process to terminate
            process.wait(timeout=10)
            return True
            
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired) as e:
            self.logger.error(f"Error killing process {pid}: {e}")
            return False
    
    def get_system_info(self) -> Dict[str, str]:
        """Get system information."""
        try:
            return {
                'platform': platform.platform(),
                'system': platform.system(),
                'release': platform.release(),
                'version': platform.version(),
                'machine': platform.machine(),
                'processor': platform.processor(),
                'architecture': platform.architecture()[0],
                'hostname': platform.node(),
                'python_version': platform.python_version()
            }
        except Exception as e:
            self.logger.error(f"Error getting system info: {e}")
            return {}
    
    def check_dependencies(self) -> Dict[str, bool]:
        """Check for required system dependencies."""
        dependencies = {
            'qemu-system-x86_64': False,
            'qemu-img': False,
            'python3': False,
            'tkinter': False
        }
        
        # Check QEMU binaries
        for binary in ['qemu-system-x86_64', 'qemu-img']:
            dependencies[binary] = shutil.which(binary) is not None
        
        # Check Python
        dependencies['python3'] = True  # We're running Python
        
        # Check tkinter
        try:
            import tkinter
            dependencies['tkinter'] = True
        except ImportError:
            dependencies['tkinter'] = False
        
        return dependencies
    
    def format_bytes(self, bytes_value: int) -> str:
        """Format bytes in human readable format."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.1f} PB"
    
    def format_frequency(self, freq_mhz: float) -> str:
        """Format CPU frequency in human readable format."""
        if freq_mhz >= 1000:
            return f"{freq_mhz / 1000:.2f} GHz"
        else:
            return f"{freq_mhz:.0f} MHz"
