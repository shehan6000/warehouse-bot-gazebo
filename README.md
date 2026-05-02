# Warehouse Bot — Gazebo Autonomous Navigation Simulation

A fully autonomous warehouse robot simulation built in **Gazebo Harmonic**,
demonstrating real-time reactive obstacle avoidance in a realistic warehouse
environment.

## Features

- Custom differential drive robot with 720-sample 2D lidar and RGB camera
- Realistic warehouse world: shelving racks, outer walls, scattered crates
- Reactive navigation controller using zone-based lidar processing
- Live telemetry output (zone distances, state, action) in terminal
- Zero external dependencies beyond Gazebo Harmonic

## Project Motivation

Built to demonstrate robotics simulation skills aligned with my professional
background in warehouse management systems (WMS). The simulation environment
mirrors real AMR (Autonomous Mobile Robot) deployment scenarios.

## Tech Stack

| Component      | Technology              |
|----------------|-------------------------|
| Simulator      | Gazebo Harmonic (gz-sim8)|
| Robot model    | SDF 1.9                 |
| Drive system   | DiffDrive plugin        |
| Sensors        | GPU Lidar, RGB Camera   |
| Controller     | Python 3 (reactive)     |
| Platform       | Ubuntu 24.04 / WSL2     |

## How to Run

**Terminal 1 — Launch simulation:**
```bash
./launch.sh
# Press ▶ Play in Gazebo GUI
```

**Terminal 2 — Start autonomous navigator:**
```bash
python3 scripts/navigator.py
```

**Terminal 3 — Optional: manual override**
```bash
gz topic -t /cmd_vel -m gz.msgs.Twist -p "linear: {x: 0.5}, angular: {z: 0.0}"
```
