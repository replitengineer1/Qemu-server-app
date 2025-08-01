# Virtual Machine Manager

## Overview

A desktop application for creating and managing virtual machines with basic lifecycle operations using QEMU/KVM backend. The application provides a graphical interface built with Tkinter for VM creation, configuration, monitoring, and console access through VNC. It manages VM configurations, resource monitoring, and system integration for virtualization support.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### GUI Architecture
- **Main Window (Tkinter)**: Primary interface with VM list, controls, and status display
- **Dialog-based Configuration**: Modal dialogs for VM creation and configuration
- **Console Window**: VNC/console access window for VM interaction
- **Component Structure**: Separated GUI components in dedicated modules for maintainability

### VM Management Layer
- **VMManager Core**: Central class handling VM lifecycle operations (create, start, stop, pause)
- **Configuration Management**: VMConfig dataclass with comprehensive VM settings and JSON persistence
- **Process Management**: Subprocess handling for QEMU/KVM VM instances
- **Status Tracking**: Real-time VM state monitoring with callback-based updates

### Resource Monitoring
- **VMMonitor**: Resource usage tracking with historical data storage
- **System Utilities**: Hardware virtualization support detection and system-level operations
- **Performance Metrics**: CPU, memory, disk, and network usage monitoring with configurable intervals

### Configuration System
- **Settings Management**: Application preferences with JSON persistence
- **VM Configuration**: Detailed VM specifications including hardware, networking, and advanced features
- **Path Management**: Organized storage for VMs, ISOs, and screenshots

### Data Storage
- **JSON-based Persistence**: VM configurations and application settings stored in JSON format
- **File Organization**: Structured directory layout for VM data, ISOs, and logs
- **Configuration Validation**: Data integrity checks and default value handling

## External Dependencies

### Core System Requirements
- **QEMU/KVM**: Virtualization backend for VM execution
- **VNC Viewer**: Console access for VM interaction
- **Python Standard Library**: Tkinter for GUI, subprocess for process management, threading for concurrent operations

### Python Libraries
- **psutil**: System and process monitoring for resource usage tracking
- **logging**: Application logging and debugging support
- **json**: Configuration data serialization and persistence
- **dataclasses**: Type-safe configuration structures

### System Integration
- **Linux Virtualization**: KVM device access and virtualization extension detection
- **File System**: VM disk image storage and management
- **Network Stack**: VM networking configuration and port management