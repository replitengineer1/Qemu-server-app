#!/usr/bin/env python3
"""
Web-based Virtual Machine Manager
Optimized for Replit preview environment
"""

import os
import json
import subprocess
import threading
import time
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for
import psutil

app = Flask(__name__)

class WebVMManager:
    def __init__(self):
        self.vms = {}
        self.data_dir = "data"
        self.vms_dir = "vms"
        self.ensure_directories()
        self.load_vms()
    
    def ensure_directories(self):
        """Create necessary directories."""
        for directory in [self.data_dir, self.vms_dir]:
            os.makedirs(directory, exist_ok=True)
    
    def load_vms(self):
        """Load VM configurations from file."""
        vms_file = os.path.join(self.data_dir, "vms.json")
        if os.path.exists(vms_file):
            try:
                with open(vms_file, 'r') as f:
                    data = json.load(f)
                    self.vms = data.get('vms', {})
            except:
                self.vms = {}
    
    def save_vms(self):
        """Save VM configurations to file."""
        vms_file = os.path.join(self.data_dir, "vms.json")
        with open(vms_file, 'w') as f:
            json.dump({'vms': self.vms}, f, indent=2)
    
    def create_vm(self, name, os_type, cpu_cores, memory_mb, disk_gb):
        """Create a new virtual machine."""
        vm_id = f"vm_{int(time.time())}"
        disk_path = os.path.join(self.vms_dir, f"{vm_id}.qcow2")
        
        # Create disk image
        try:
            subprocess.run([
                'qemu-img', 'create', '-f', 'qcow2', disk_path, f"{disk_gb}G"
            ], check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            return False, f"Failed to create disk: {e}"
        
        # Store VM configuration
        self.vms[vm_id] = {
            'name': name,
            'os_type': os_type,
            'cpu_cores': cpu_cores,
            'memory_mb': memory_mb,
            'disk_gb': disk_gb,
            'disk_path': disk_path,
            'status': 'stopped',
            'pid': None,
            'created': datetime.now().isoformat()
        }
        
        self.save_vms()
        return True, "VM created successfully"
    
    def start_vm(self, vm_id):
        """Start a virtual machine."""
        if vm_id not in self.vms:
            return False, "VM not found"
        
        vm = self.vms[vm_id]
        if vm['status'] == 'running':
            return False, "VM is already running"
        
        # QEMU command for minimal resource usage
        cmd = [
            'qemu-system-x86_64',
            '-drive', f"file={vm['disk_path']},format=qcow2",
            '-m', str(vm['memory_mb']),
            '-smp', str(vm['cpu_cores']),
            '-accel', 'tcg',  # Use TCG acceleration for compatibility
            '-display', 'none',  # No display to reduce resource usage
            '-daemonize',  # Run in background
            '-pidfile', f"/tmp/{vm_id}.pid"
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            
            # Get PID from pidfile
            pid_file = f"/tmp/{vm_id}.pid"
            if os.path.exists(pid_file):
                with open(pid_file, 'r') as f:
                    pid = int(f.read().strip())
                vm['pid'] = pid
                vm['status'] = 'running'
                vm['started'] = datetime.now().isoformat()
                self.save_vms()
                return True, "VM started successfully"
            else:
                return False, "VM started but PID not found"
                
        except subprocess.CalledProcessError as e:
            return False, f"Failed to start VM: {e}"
    
    def stop_vm(self, vm_id):
        """Stop a virtual machine."""
        if vm_id not in self.vms:
            return False, "VM not found"
        
        vm = self.vms[vm_id]
        if vm['status'] != 'running' or not vm['pid']:
            return False, "VM is not running"
        
        try:
            # Kill the process
            os.kill(vm['pid'], 15)  # SIGTERM
            time.sleep(2)
            
            # Check if still running and force kill if needed
            try:
                os.kill(vm['pid'], 0)
                os.kill(vm['pid'], 9)  # SIGKILL
            except ProcessLookupError:
                pass
            
            vm['status'] = 'stopped'
            vm['pid'] = None
            self.save_vms()
            return True, "VM stopped successfully"
            
        except ProcessLookupError:
            vm['status'] = 'stopped'
            vm['pid'] = None
            self.save_vms()
            return True, "VM was already stopped"
        except Exception as e:
            return False, f"Failed to stop VM: {e}"
    
    def delete_vm(self, vm_id):
        """Delete a virtual machine."""
        if vm_id not in self.vms:
            return False, "VM not found"
        
        vm = self.vms[vm_id]
        
        # Stop VM if running
        if vm['status'] == 'running':
            self.stop_vm(vm_id)
        
        # Delete disk file
        try:
            if os.path.exists(vm['disk_path']):
                os.remove(vm['disk_path'])
        except:
            pass
        
        # Remove from configuration
        del self.vms[vm_id]
        self.save_vms()
        return True, "VM deleted successfully"
    
    def get_vm_status(self, vm_id):
        """Get current status of a VM with detailed information."""
        if vm_id not in self.vms:
            return None
        
        vm = self.vms[vm_id]
        
        # Check if process is still running
        if vm['pid']:
            try:
                os.kill(vm['pid'], 0)
                vm['status'] = 'running'
                
                # Get additional process information
                try:
                    import psutil
                    process = psutil.Process(vm['pid'])
                    vm['cpu_percent'] = round(process.cpu_percent(), 1)
                    vm['memory_percent'] = round(process.memory_percent(), 1)
                    vm['uptime'] = time.time() - process.create_time()
                except:
                    vm['cpu_percent'] = 0
                    vm['memory_percent'] = 0
                    vm['uptime'] = 0
                    
            except ProcessLookupError:
                vm['status'] = 'stopped'
                vm['pid'] = None
                vm['cpu_percent'] = 0
                vm['memory_percent'] = 0
                vm['uptime'] = 0
                self.save_vms()
        else:
            vm['cpu_percent'] = 0
            vm['memory_percent'] = 0  
            vm['uptime'] = 0
        
        return vm

# Initialize VM manager
vm_manager = WebVMManager()

@app.route('/')
def index():
    """Main page showing VM list."""
    return render_template('index.html', vms=vm_manager.vms)

@app.route('/create', methods=['GET', 'POST'])
def create_vm():
    """Create new VM page."""
    if request.method == 'POST':
        name = request.form['name']
        os_type = request.form['os_type']
        cpu_cores = int(request.form['cpu_cores'])
        memory_mb = int(request.form['memory_mb'])
        disk_gb = int(request.form['disk_gb'])
        
        success, message = vm_manager.create_vm(name, os_type, cpu_cores, memory_mb, disk_gb)
        
        if success:
            return redirect(url_for('index'))
        else:
            return render_template('create.html', error=message)
    
    return render_template('create.html')

@app.route('/api/vm/<vm_id>/<action>', methods=['POST'])
def vm_action(vm_id, action):
    """Handle VM actions via API."""
    if action == 'start':
        success, message = vm_manager.start_vm(vm_id)
    elif action == 'stop':
        success, message = vm_manager.stop_vm(vm_id)
    elif action == 'restart':
        success, message = vm_manager.stop_vm(vm_id)
        if success:
            time.sleep(2)
            success, message = vm_manager.start_vm(vm_id)
    elif action == 'delete':
        success, message = vm_manager.delete_vm(vm_id)
    else:
        return jsonify({'success': False, 'message': 'Invalid action'})
    
    return jsonify({'success': success, 'message': message})

@app.route('/console/<vm_id>')
def vm_console(vm_id):
    """VM console access page."""
    vm = vm_manager.get_vm_status(vm_id)
    if not vm:
        return "VM not found", 404
    return render_template('console.html', vm_id=vm_id, vm=vm)

@app.route('/api/vm/<vm_id>/info')
def vm_info(vm_id):
    """Get detailed VM information."""
    vm = vm_manager.get_vm_status(vm_id)
    if not vm:
        return jsonify({'error': 'VM not found'}), 404
    
    # Get disk usage
    disk_info = {}
    if os.path.exists(vm['disk_path']):
        disk_info['disk_size'] = os.path.getsize(vm['disk_path'])
        disk_info['disk_size_mb'] = round(disk_info['disk_size'] / (1024*1024), 1)
    
    vm.update(disk_info)
    return jsonify(vm)

@app.route('/api/status')
def api_status():
    """Get status of all VMs."""
    status = {}
    for vm_id in vm_manager.vms:
        vm = vm_manager.get_vm_status(vm_id)
        if vm:
            status[vm_id] = {
                'name': vm['name'],
                'status': vm['status'],
                'pid': vm['pid'],
                'cpu_cores': vm['cpu_cores'],
                'memory_mb': vm['memory_mb']
            }
    return jsonify(status)

if __name__ == '__main__':
    print("Starting Web VM Manager...")
    print("Access at: http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False)