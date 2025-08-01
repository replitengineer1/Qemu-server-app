"""
Virtual Machine Manager - Resource Monitoring

Utilities for monitoring VM and system resource usage.
"""

import psutil
import time
import threading
import logging
from typing import Dict, List, Optional, Tuple, Callable
from dataclasses import dataclass
from collections import defaultdict, deque
import json

@dataclass
class ResourceSnapshot:
    """Resource usage snapshot."""
    timestamp: float
    cpu_percent: float
    memory_mb: int
    disk_read_mb: float
    disk_write_mb: float
    network_rx_mb: float
    network_tx_mb: float

class VMMonitor:
    """VM resource monitoring class."""
    
    def __init__(self, history_size: int = 300):  # 5 minutes at 1-second intervals
        self.logger = logging.getLogger(__name__)
        self.history_size = history_size
        self.process_history: Dict[int, deque] = defaultdict(lambda: deque(maxlen=history_size))
        self.callbacks: List[Callable] = []
        self.monitoring_active = False
        self.monitor_thread: Optional[threading.Thread] = None
        
    def start_monitoring(self):
        """Start resource monitoring."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
        self.logger.info("Resource monitoring started")
    
    def stop_monitoring(self):
        """Stop resource monitoring."""
        self.monitoring_active = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        self.logger.info("Resource monitoring stopped")
    
    def add_callback(self, callback: Callable):
        """Add callback for monitoring updates."""
        self.callbacks.append(callback)
    
    def remove_callback(self, callback: Callable):
        """Remove callback."""
        if callback in self.callbacks:
            self.callbacks.remove(callback)
    
    def _monitoring_loop(self):
        """Main monitoring loop."""
        while self.monitoring_active:
            try:
                self._update_all_processes()
                time.sleep(1)
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                time.sleep(5)
    
    def _update_all_processes(self):
        """Update monitoring data for all tracked processes."""
        current_pids = list(self.process_history.keys())
        
        for pid in current_pids:
            try:
                snapshot = self._get_process_snapshot(pid)
                if snapshot:
                    self.process_history[pid].append(snapshot)
                else:
                    # Process no longer exists, remove from tracking
                    del self.process_history[pid]
            except Exception as e:
                self.logger.warning(f"Error monitoring PID {pid}: {e}")
                # Remove problematic process
                if pid in self.process_history:
                    del self.process_history[pid]
        
        # Notify callbacks
        for callback in self.callbacks:
            try:
                callback()
            except Exception as e:
                self.logger.error(f"Error in monitoring callback: {e}")
    
    def _get_process_snapshot(self, pid: int) -> Optional[ResourceSnapshot]:
        """Get resource snapshot for a process."""
        try:
            process = psutil.Process(pid)
            
            # CPU usage
            cpu_percent = process.cpu_percent()
            
            # Memory usage
            memory_info = process.memory_info()
            memory_mb = memory_info.rss / (1024 * 1024)
            
            # Disk I/O
            io_counters = process.io_counters()
            disk_read_mb = io_counters.read_bytes / (1024 * 1024)
            disk_write_mb = io_counters.write_bytes / (1024 * 1024)
            
            # Network I/O (approximation - QEMU processes)
            network_rx_mb = 0.0
            network_tx_mb = 0.0
            
            return ResourceSnapshot(
                timestamp=time.time(),
                cpu_percent=cpu_percent,
                memory_mb=memory_mb,
                disk_read_mb=disk_read_mb,
                disk_write_mb=disk_write_mb,
                network_rx_mb=network_rx_mb,
                network_tx_mb=network_tx_mb
            )
            
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None
        except Exception as e:
            self.logger.error(f"Error getting process snapshot for PID {pid}: {e}")
            return None
    
    def track_process(self, pid: int):
        """Start tracking a process."""
        if pid not in self.process_history:
            self.process_history[pid] = deque(maxlen=self.history_size)
            self.logger.info(f"Started tracking process PID {pid}")
    
    def untrack_process(self, pid: int):
        """Stop tracking a process."""
        if pid in self.process_history:
            del self.process_history[pid]
            self.logger.info(f"Stopped tracking process PID {pid}")
    
    def get_process_stats(self, pid: int) -> Tuple[float, int]:
        """Get current CPU and memory stats for a process."""
        try:
            process = psutil.Process(pid)
            cpu_percent = process.cpu_percent()
            memory_mb = process.memory_info().rss / (1024 * 1024)
            return cpu_percent, int(memory_mb)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return 0.0, 0
    
    def get_process_history(self, pid: int, duration_minutes: int = 5) -> List[ResourceSnapshot]:
        """Get process history for specified duration."""
        if pid not in self.process_history:
            return []
        
        history = list(self.process_history[pid])
        if not history:
            return []
        
        # Filter by time
        cutoff_time = time.time() - (duration_minutes * 60)
        filtered_history = [
            snapshot for snapshot in history
            if snapshot.timestamp >= cutoff_time
        ]
        
        return filtered_history
    
    def get_average_stats(self, pid: int, duration_minutes: int = 5) -> Dict[str, float]:
        """Get average statistics for a process."""
        history = self.get_process_history(pid, duration_minutes)
        
        if not history:
            return {
                'cpu_percent': 0.0,
                'memory_mb': 0.0,
                'disk_read_mb_per_sec': 0.0,
                'disk_write_mb_per_sec': 0.0
            }
        
        # Calculate averages
        total_cpu = sum(snapshot.cpu_percent for snapshot in history)
        total_memory = sum(snapshot.memory_mb for snapshot in history)
        
        # Disk I/O rates (per second)
        if len(history) > 1:
            time_span = history[-1].timestamp - history[0].timestamp
            disk_read_rate = (history[-1].disk_read_mb - history[0].disk_read_mb) / time_span
            disk_write_rate = (history[-1].disk_write_mb - history[0].disk_write_mb) / time_span
        else:
            disk_read_rate = 0.0
            disk_write_rate = 0.0
        
        return {
            'cpu_percent': total_cpu / len(history),
            'memory_mb': total_memory / len(history),
            'disk_read_mb_per_sec': max(0, disk_read_rate),
            'disk_write_mb_per_sec': max(0, disk_write_rate)
        }
    
    def get_peak_stats(self, pid: int, duration_minutes: int = 5) -> Dict[str, float]:
        """Get peak statistics for a process."""
        history = self.get_process_history(pid, duration_minutes)
        
        if not history:
            return {
                'peak_cpu_percent': 0.0,
                'peak_memory_mb': 0.0
            }
        
        return {
            'peak_cpu_percent': max(snapshot.cpu_percent for snapshot in history),
            'peak_memory_mb': max(snapshot.memory_mb for snapshot in history)
        }
    
    def export_stats(self, pid: int, file_path: str, duration_minutes: int = 60):
        """Export process statistics to file."""
        try:
            history = self.get_process_history(pid, duration_minutes)
            
            if not history:
                self.logger.warning(f"No history data for PID {pid}")
                return
            
            # Convert to serializable format
            data = {
                'pid': pid,
                'duration_minutes': duration_minutes,
                'data_points': len(history),
                'history': [
                    {
                        'timestamp': snapshot.timestamp,
                        'cpu_percent': snapshot.cpu_percent,
                        'memory_mb': snapshot.memory_mb,
                        'disk_read_mb': snapshot.disk_read_mb,
                        'disk_write_mb': snapshot.disk_write_mb,
                        'network_rx_mb': snapshot.network_rx_mb,
                        'network_tx_mb': snapshot.network_tx_mb
                    }
                    for snapshot in history
                ]
            }
            
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            self.logger.info(f"Exported stats for PID {pid} to {file_path}")
            
        except Exception as e:
            self.logger.error(f"Error exporting stats: {e}")
            raise

class SystemMonitor:
    """System-wide resource monitoring."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def get_system_load(self) -> Dict[str, float]:
        """Get current system load."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            
            # Memory usage
            memory = psutil.virtual_memory()
            
            # Disk usage
            disk = psutil.disk_usage('/')
            
            # Load average (Unix systems)
            load_avg = None
            try:
                load_avg = psutil.getloadavg()
            except AttributeError:
                # Windows doesn't have load average
                pass
            
            return {
                'cpu_percent': cpu_percent,
                'cpu_count': cpu_count,
                'memory_percent': memory.percent,
                'memory_available_gb': memory.available / (1024**3),
                'disk_percent': (disk.used / disk.total) * 100,
                'disk_free_gb': disk.free / (1024**3),
                'load_1min': load_avg[0] if load_avg else None,
                'load_5min': load_avg[1] if load_avg else None,
                'load_15min': load_avg[2] if load_avg else None
            }
            
        except Exception as e:
            self.logger.error(f"Error getting system load: {e}")
            return {}
    
    def check_resource_availability(self, required_memory_mb: int, required_disk_gb: int) -> Dict[str, bool]:
        """Check if system has required resources available."""
        try:
            # Memory check
            memory = psutil.virtual_memory()
            memory_available = memory.available / (1024**2)  # MB
            memory_ok = memory_available >= required_memory_mb
            
            # Disk check
            disk = psutil.disk_usage('/')
            disk_available = disk.free / (1024**3)  # GB
            disk_ok = disk_available >= required_disk_gb
            
            # CPU check (basic)
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_ok = cpu_percent < 80  # Less than 80% usage
            
            return {
                'memory_ok': memory_ok,
                'disk_ok': disk_ok,
                'cpu_ok': cpu_ok,
                'overall_ok': memory_ok and disk_ok and cpu_ok,
                'memory_available_mb': memory_available,
                'disk_available_gb': disk_available,
                'cpu_usage_percent': cpu_percent
            }
            
        except Exception as e:
            self.logger.error(f"Error checking resource availability: {e}")
            return {'overall_ok': False}
    
    def get_running_vms(self) -> List[Dict[str, any]]:
        """Get list of running QEMU processes."""
        vms = []
        
        try:
            for process in psutil.process_iter(['pid', 'name', 'cmdline', 'memory_info', 'cpu_percent']):
                try:
                    if 'qemu' in process.info['name'].lower():
                        cmdline = ' '.join(process.info['cmdline'])
                        
                        vm_info = {
                            'pid': process.info['pid'],
                            'name': self._extract_vm_name_from_cmdline(cmdline),
                            'memory_mb': process.info['memory_info'].rss / (1024**2),
                            'cpu_percent': process.info['cpu_percent'],
                            'cmdline': cmdline
                        }
                        
                        vms.append(vm_info)
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error getting running VMs: {e}")
        
        return vms
    
    def _extract_vm_name_from_cmdline(self, cmdline: str) -> str:
        """Extract VM name from QEMU command line."""
        # Try to find -name parameter
        parts = cmdline.split()
        for i, part in enumerate(parts):
            if part == '-name' and i + 1 < len(parts):
                return parts[i + 1]
        
        # Fallback to disk image name
        for part in parts:
            if '.qcow2' in part:
                return part.split('/')[-1].replace('.qcow2', '')
        
        return "Unknown VM"
    
    def get_network_stats(self) -> Dict[str, int]:
        """Get network statistics."""
        try:
            net_io = psutil.net_io_counters()
            
            return {
                'bytes_sent': net_io.bytes_sent,
                'bytes_recv': net_io.bytes_recv,
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv,
                'errors_in': net_io.errin,
                'errors_out': net_io.errout,
                'drops_in': net_io.dropin,
                'drops_out': net_io.dropout
            }
            
        except Exception as e:
            self.logger.error(f"Error getting network stats: {e}")
            return {}
