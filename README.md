# Automated Test Tube Pick-Up & Sorting System

> **Integration of Niryo NED2, TurtleBot4 & RFID Technology**

A fully autonomous robotic system that combines mobile navigation, robotic manipulation, and RFID identification to streamline laboratory test tube management through intelligent sorting and organization.

---

## Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [Hardware Components](#hardware-components)
- [Software Stack](#software-stack)
- [Features](#features)
- [Installation](#installation)
- [Usage](#usage)
- [Workflow](#workflow)
- [API Endpoints](#api-endpoints)
- [Limitations](#limitations)
- [Future Enhancements](#future-enhancements)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

### Problem Statement
Manual test tube sorting in laboratories is time-consuming, error-prone, and requires significant human intervention, leading to inefficiencies in sample management and potential misidentification of specimens.

### Our Solution
An autonomous robotic system that combines mobile navigation, robotic manipulation, and RFID identification to create a fully automated test tube sorting workflow with **zero human intervention**.

### Project Objectives
- - Automate the complete test tube retrieval and sorting process
- - Achieve accurate identification using RFID technology
- - Implement intelligent bin assignment based on specimen type
- - Ensure safe and precise handling of fragile test tubes
- - Create a scalable system for laboratory applications

---

##  System Architecture

### Three-Layer Framework

```
┌─────────────────────────────────────────────────────────────┐
│                      INTEGRATION LAYER                       │
│  • Inter-system Communication (HTTP REST API)                │
│  • Event-driven Architecture (Threading Events)              │
│  • State Management (Thread-safe Variables)                  │
│  • Error Handling & Recovery (Auto-retry Logic)              │
└─────────────────────────────────────────────────────────────┘
                              ▲
                              │
┌─────────────────────────────────────────────────────────────┐
│                       SOFTWARE LAYER                         │
│  • ROS2 Jazzy Navigation Stack                              │
│  • PyNiryo Control Library                                   │
│  • Flask REST API                                            │
│  • RFID Mapping Database                                     │
└─────────────────────────────────────────────────────────────┘
                              ▲
                              │
┌─────────────────────────────────────────────────────────────┐
│                      HARDWARE LAYER                          │
│  • Niryo NED2 Robot Arm                                      │
│  • TurtleBot4 Mobile Platform                                │
│  • ESP32 + PN532 RFID Scanner                                │
│  • Test Tube Holders (2 bins, 4 slots)                       │
└─────────────────────────────────────────────────────────────┘
```

---

##  Hardware Components

### Niryo NED2
- **Type**: 6-axis collaborative robot arm
- **Purpose**: Precision pick-and-place operations
- **Control**: PyNiryo library via Ethernet
- **IP Address**: `192.168.8.xxx`
- **Features**: Collision detection, gripper control, Cartesian movements

### TurtleBot4
- **Type**: Mobile robot platform
- **Navigation**: ROS2 Nav2 stack with SLAM
- **Sensors**: LiDAR, IMU, wheel odometry
- **Purpose**: Autonomous transport between pickup and docking stations
- **Features**: AprilTag-based precision docking

### RFID Scanner System
- **Reader**: PN532 NFC/RFID Module (13.56 MHz)
- **Controller**: ESP32 microcontroller
- **Connection**: I2C (SDA: GPIO21, SCL: GPIO22)
- **Communication**: WiFi (HTTP GET requests)
- **Range**: < 5cm proximity
- **Supported Tags**: MIFARE ISO14443A

### Control System
- **Platform**: Ubuntu 24.04 PC
- **Role**: Central coordination and Flask API server
- **Network**: WiFi router connecting all components

### Storage
- **Configuration**: 2 bins (A & B) with 2 holes each
- **Total Capacity**: 4 test tubes per cycle
- **Design**: Custom holders with precise positioning

---

##  Software Stack

### Core Technologies
- **ROS2 Jazzy**: Robot Operating System for navigation
- **Python 3.10**: Primary programming language
- **Flask 2.3+**: REST API framework for inter-system communication
- **PyNiryo**: Official Niryo robot control library

### Key Libraries
```
pyniryo>=1.1.2
Flask>=2.3.0
requests>=2.31.0
threading (built-in)
```

### ESP32 Firmware
- **Platform**: Arduino IDE / PlatformIO
- **Libraries**:
  - `WiFi.h` - WiFi connectivity
  - `Wire.h` - I2C communication
  - `Adafruit_PN532.h` - RFID reader interface
  - `HTTPClient.h` - HTTP requests

---

##  Features

###  Full Automation
- End-to-end process with zero manual intervention required
- Event-driven workflow triggered by TurtleBot docking

###  Precision Handling
- Cartesian linear movements ensure safe test tube manipulation
- Slow-speed approach for delicate operations
- Collision detection with automatic retry

###  Intelligent Sorting
- RFID-based identification enables accurate categorization
- Database mapping: UID → Bin assignment
- Real-time tag scanning and processing

###  Scalable Design
- Easily expandable to more bins and test tube capacity
- Modular architecture for component upgrades
- RESTful API for system integration

###  Error Recovery
- Automatic collision clearing and movement retry
- Safe fallback to home position on critical errors
- Default bin assignment for unknown RFID tags

---

##  Installation

### Prerequisites

1. **Ubuntu 24.04 PC** with ROS2 Jazzy installed
2. **Niryo NED2** robot arm connected to network
3. **TurtleBot4** with Nav2 configured
4. **ESP32** with PN532 RFID module
5. **Python 3.10+** installed

### Step 1: Clone Repository

```bash
git clone https://github.com/[your-username]/automated-test-tube-sorting.git
cd automated-test-tube-sorting
```

### Step 2: Install Python Dependencies

```bash
pip install -r requirements.txt
```

**requirements.txt:**
```
pyniryo>=1.1.2
Flask>=2.3.0
requests>=2.31.0
```

### Step 3: Configure Network Settings

Update IP addresses in the following files:

**niryo_autonomous_system.py:**
```python
robot = NiryoRobot("192.168.8.150")  # Your Niryo IP
```

**ESP32 RFID Code:**
```cpp
const char* ssid = "turtlebots";
const char* password = "turtlebots";
const char* serverName = "http://192.168.8.188:5002/rfid";  // Your PC IP
```

**TurtleBot Coordinator (if using):**
```python
self.niryo_url = "http://192.168.8.188:5002"  # Your PC IP
```

### Step 4: Upload ESP32 Firmware

1. Open `esp32_rfid_scanner/rfid_scanner.ino` in Arduino IDE
2. Install required libraries:
   - Adafruit PN532
   - HTTPClient
3. Update WiFi credentials and server IP
4. Upload to ESP32

### Step 5: Configure RFID Mapping

Update the RFID UID mapping in `niryo_autonomous_system.py`:

```python
rfid_bin_map = {
    "45ab212":  go_to_bin_a_hole1,  # Replace with your actual UIDs
    "7cd3456":  go_to_bin_a_hole2,
    "8ef4789":  go_to_bin_b_hole1,
    "9fa5abc":  go_to_bin_b_hole2,
}
```

**To get your RFID UIDs:**
```bash
# Run ESP32 and check Serial Monitor
# Scan each test tube and note the UID
# Update the mapping accordingly
```

---

##  Usage

### Quick Start

#### 1. Start Niryo Control System

```bash
cd src
python3 niryo_autonomous_system.py
```

**Expected output:**
```
============================================================
AUTOMATED TEST TUBE SORTING SYSTEM
============================================================
Niryo Robot: READY
Flask Server: Starting on port 5002
Waiting for TurtleBot docking signal...
============================================================
```

#### 2. Launch TurtleBot Navigation (separate terminal)

```bash
# Launch Nav2 with your map
ros2 launch turtlebot4_navigation nav_bringup.launch.py map:=/path/to/your/map.yaml

# Run coordinator node (if using ROS2 integration)
ros2 run your_package turtlebot_coordinator
```

#### 3. Power On RFID Scanner

The ESP32 will automatically:
- Connect to WiFi network
- Initialize PN532 module
- Wait for tag detection

#### 4. System Runs Automatically!

The complete cycle executes without intervention:
1. TurtleBot navigates to pickup point
2. Loads test tubes (manual or automated)
3. Returns to docking station
4. Triggers Niryo via HTTP
5. Niryo picks, scans, and sorts each tube
6. Process repeats for all 4 tubes

---

##  Workflow

### Complete System Flowchart

```
START (TurtleBot Nav2 Launch)
         │
         ▼
[Navigate to Pickup Point]
         │
         ▼
[Load Test Tubes (4×)]
         │
         ▼
[Navigate to Docking Station]
         │
         ▼
[HTTP GET: /start_niryo] ──────► [Niryo Receives Trigger]
                                          │
                                          ▼
                                 [Pick Test Tube from TurtleBot]
                                          │
                                          ▼
                                 [Move to RFID Scanner Position]
                                          │
                                          ▼
                                 [WAIT for RFID Event] ◄──┐
                                          │               │
         ┌────────────────────────────────┘               │
         │                                                │
         ▼                                                │
[RFID Scanner Reads Tag]                                  │
         │                                                │
         ▼                                                │
[HTTP GET: /rfid?uid=XXX] ─────────────────────────────┘
         │
         ▼
[Map UID to Target Bin (A1/A2/B1/B2)]
         │
         ▼
[Place in Designated Bin]
         │
         ▼
[Set task_done = True]
         │
         ▼
[TurtleBot Polls /niryo_done]
         │
         ▼
    ┌─────────┐
    │ More    │
    │ Tubes?  │
    └────┬────┘
         │
    YES  │  NO
    ┌────┘  └────┐
    │            │
    │            ▼
    │       [COMPLETE]
    │
    └───► [Repeat Cycle]
```

### Detailed Step-by-Step

**Phase 1: TurtleBot Navigation**
1. Nav2 stack launches with pre-loaded map
2. TurtleBot autonomously navigates to pickup waypoint
3. System waits for test tube loading (3 seconds)
4. TurtleBot returns to docking station using precision docking

**Phase 2: Niryo Activation**
5. TurtleBot sends HTTP GET to `/start_niryo`
6. Flask server spawns async thread: `niryo_task()`
7. Niryo moves to pick approach position
8. Gripper opens, descends to pick position
9. Gripper closes, secures test tube
10. Returns to home position

**Phase 3: RFID Scanning**
11. Niryo moves test tube to RFID scanner position
12. Thread blocks on `rfid_event.wait()`
13. ESP32 detects RFID tag via PN532
14. ESP32 sends HTTP GET: `/rfid?uid=45ab212`
15. Flask receives UID, stores in `scanned_uid`
16. Event triggers: `rfid_event.set()`
17. Thread unblocks, Niryo retrieves UID

**Phase 4: Intelligent Sorting**
18. System looks up UID in `rfid_bin_map`
19. Determines target bin function (e.g., `go_to_bin_a_hole1`)
20. Niryo navigates: Home → Bin Approach → Place Approach
21. Descends to place position (slow speed)
22. Gripper opens, releases test tube
23. Returns to home position

**Phase 5: Cycle Management**
24. Sets `task_done = True`
25. TurtleBot polls `/niryo_done` every 2 seconds
26. Receives "done" response
27. Checks tube counter: if < 4, repeat from Phase 1
28. After 4 cycles: **System Complete**

---

##  API Endpoints

The Flask server exposes the following endpoints:

### `GET /start_niryo`
**Trigger Niryo sorting task**

- **Called by**: TurtleBot when docked
- **Response**: `200 OK` - Task started
- **Action**: Spawns async thread to execute pick-scan-sort sequence

**Example:**
```bash
curl http://192.168.8.188:5002/start_niryo
```

### `GET /rfid?uid=<uid>`
**Receive RFID tag data**

- **Called by**: ESP32 RFID scanner
- **Parameters**: 
  - `uid` (string): RFID tag unique identifier (hex format)
- **Response**: `200 OK` if UID received
- **Action**: Stores UID and triggers `rfid_event` to unblock waiting thread

**Example:**
```bash
curl "http://192.168.8.188:5002/rfid?uid=45ab212"
```

### `GET /niryo_done`
**Check task completion status**

- **Called by**: TurtleBot (polling)
- **Response**: 
  - `200 "done"` - Task complete
  - `202 "busy"` - Task in progress
- **Action**: Returns and resets `task_done` flag

**Example:**
```bash
curl http://192.168.8.188:5002/niryo_done
```

### `GET /status`
**System health check**

- **Response**: JSON with system status
- **Returns**:
  ```json
  {
    "status": "online",
    "task_done": false,
    "learning_mode": false
  }
  ```

**Example:**
```bash
curl http://192.168.8.188:5002/status
```

### `POST /emergency_stop`
**Emergency safety shutdown**

- **Action**: Enables learning mode (disables motors)
- **Response**: `200 OK`
- **Use**: Critical safety situations

**Example:**
```bash
curl -X POST http://192.168.8.188:5002/emergency_stop
```

### `POST /reset`
**Reset robot to home position**

- **Action**: Disables learning mode and returns to home
- **Response**: `200 OK` or `500 Error`
- **Use**: Recovery after manual intervention

**Example:**
```bash
curl -X POST http://192.168.8.188:5002/reset
```

---

##  Limitations

### Capacity Constraints
- **Test Tube Limit**: Current system supports only 4 test tubes per cycle
- **Bin Configuration**: Limited to 2 bins with 2 slots each
- **Throughput**: Single robot arm reduces overall capacity
- **Scaling**: Requires hardware additions to process more specimens

### Technical Limitations
- **RFID Precision**: Scanner requires close proximity (< 5cm) and may fail if tag is damaged or misaligned
- **Fixed Positions**: Bin locations are hard-coded; manual recalibration required if bins are moved
- **No Redundancy**: Single point of failure for each component (1 robot, 1 scanner, 1 mobile platform)
- **Error Recovery**: Collision detection clears and retries but doesn't adapt path planning
- **Calibration Drift**: Niryo auto-calibration introduces joint offset errors - robot doesn't return to exact zero position, affecting long-term placement accuracy

### Environmental Constraints
- **Static Environment**: TurtleBot navigation requires minimal obstacles and stable landmarks
- **RFID Range**: Reader limited to close proximity (< 5cm), requiring precise Niryo positioning
- **Controlled Setting**: System operates best in controlled laboratory environments
- **Network Dependency**: Requires stable WiFi connectivity for all HTTP communication
- **Lighting**: Visual markers (if used) require consistent lighting conditions

### Operational Limitations
- **No Monitoring Dashboard**: Real-time status visualization not implemented
- **Manual Initialization**: System startup requires manual launch of multiple components
- **Standardized Tubes**: Test tube dimensions and RFID tag placement must be uniform
- **No Analytics**: No integrated error logging, performance metrics, or data analytics system
- **Limited Feedback**: Minimal user interface for monitoring progress or diagnosing issues

---

##  Future Enhancements

### Scalability Improvements
- Expand to 8-12 bins for more granular specimen categorization
- Support 20+ test tubes per batch cycle
- Multi-robot arm coordination for parallel processing
- Automated test tube loading system (eliminate manual step)

### Intelligence & Automation
- Computer vision integration for visual tube inspection and quality control
- Machine learning for optimal path planning and collision avoidance
- Predictive maintenance alerts using sensor data analytics
- Adaptive calibration to compensate for drift automatically

### System Integration
- LIMS (Laboratory Information Management System) integration for workflow management
- Real-time monitoring dashboard with progress tracking and alerts
- Barcode scanning as secondary identification method
- Cloud-based data logging and reporting system
- Mobile app for remote monitoring and control

### Robustness & Safety
- Redundant RFID scanners for fail-safe identification
- Backup robot arm or hot-swappable components
- Advanced error recovery with path re-planning
- Emergency stop button integration with physical hardware
- Automated system health checks and diagnostics

---

##  Laboratory Applications

### Clinical Diagnostic Labs
- Automated blood sample sorting by test type
- Reduced contamination risk through minimal human contact
- Fast throughput for high-volume testing facilities
- Accurate tracking and chain of custody

### Research Laboratories
- Automated sample organization for experiments
- Precise tracking of specimens with RFID tagging
- Streamlined workflow for repetitive sorting tasks
- Integration with existing lab equipment

### Pharmaceutical Manufacturing
- Quality control sample management
- Batch sorting and inventory organization
- Compliance with automated tracking requirements
- Reduced manual handling errors

---


##  Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/YourFeature`)
3. Commit your changes (`git commit -m 'Add YourFeature'`)
4. Push to the branch (`git push origin feature/YourFeature`)
5. Open a Pull Request

### Development Guidelines
- Follow PEP 8 style guide for Python code
- Add docstrings to all functions and classes
- Test changes thoroughly before submitting
- Update documentation for any API changes

---


##  Contributors

- **[Mann Janodia]** - *Project Lead & Niryo Integration & TurtleBot Navigation*
- **[Amanulla Mathilakathu Shameer]** - * ROS2 & RFID System & ESP32 Development*

---



### Tested Configurations
- - Ubuntu 24.04 + ROS2 Jazzy
- - Niryo NED2 (firmware v4.1.0)
- - TurtleBot4 Standard
- - ESP32 DevKit V1 + PN532
- - Python 3.10.12

---

</div>