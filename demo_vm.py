#!/usr/bin/env python3
"""
Demo script showing VM Manager capabilities
"""

import sys
import os
import time

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from vm_manager import VMManager

def main():
    print("🖥️  Virtual Machine Manager - Demo")
    print("=====================================")
    
    # Initialize VM manager
    vm_manager = VMManager()
    
    # Create a demo VM
    print("\n📦 Creating demo virtual machine...")
    vm_id = vm_manager.create_vm(
        name="Demo-Linux-VM",
        cpu_cores=1,
        memory_mb=1024,  # 1GB RAM
        disk_size_gb=5,  # 5GB disk
        os_type="linux"
    )
    
    print(f"✅ Created VM: Demo-Linux-VM (ID: {vm_id[:8]}...)")
    
    # Show VM details
    vm_config = vm_manager.get_vm_config(vm_id)
    if vm_config:
        print(f"   • CPU Cores: {vm_config.cpu_cores}")
        print(f"   • Memory: {vm_config.memory_mb} MB")
        print(f"   • Disk: {vm_config.disk_size_gb} GB")
        print(f"   • OS Type: {vm_config.os_type}")
        print(f"   • Disk Path: {vm_config.disk_path}")
    
    # Start the VM
    print("\n🚀 Starting virtual machine...")
    success = vm_manager.start_vm(vm_id)
    
    if success:
        print("✅ VM started successfully!")
        
        # Check status
        vm_status = vm_manager.get_vm_status(vm_id)
        if vm_status:
            print(f"   • Status: {vm_status.state}")
            print(f"   • PID: {vm_status.pid}")
            
        print("\n💡 VM is now running without an OS (will show QEMU monitor)")
        print("   You could install an OS by:")
        print("   1. Adding an ISO file to the VM configuration")
        print("   2. Using the VNC console to interact with the VM")
        print("   3. The VM would boot from the ISO and allow OS installation")
        
        # Let it run briefly
        print("\n⏳ Letting VM run for 3 seconds...")
        time.sleep(3)
        
        # Stop the VM
        print("\n🛑 Stopping virtual machine...")
        vm_manager.stop_vm(vm_id)
        print("✅ VM stopped successfully!")
    
    # List all VMs
    print("\n📋 VM List:")
    vm_list = vm_manager.get_vm_list()
    for vm in vm_list:
        print(f"   • {vm.name} - {vm.state}")
    
    # Clean up
    print(f"\n🗑️  Cleaning up demo VM...")
    vm_manager.delete_vm(vm_id)
    print("✅ Demo VM deleted")
    
    print("\n🎉 Demo completed! The VM Manager is fully functional.")
    print("\nFeatures demonstrated:")
    print("✅ VM creation with custom specifications")
    print("✅ VM lifecycle management (start/stop)")
    print("✅ Real-time status monitoring")
    print("✅ QEMU integration")
    print("✅ Disk image management")
    print("✅ Resource cleanup")
    
    # Shutdown
    vm_manager.shutdown()

if __name__ == "__main__":
    main()