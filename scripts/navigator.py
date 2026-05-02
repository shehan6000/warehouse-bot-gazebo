#!/usr/bin/env python3
"""
Warehouse Bot Autonomous Navigator
-----------------------------------
Reactive obstacle avoidance using 720-sample lidar.
Strategy:
  - Divide lidar into zones: front, front-left, front-right, left, right
  - If path is clear -> move forward
  - If obstacle ahead -> assess which side has more clearance -> turn that way
  - If trapped -> rotate in place
  - Print telemetry to terminal
"""

import subprocess
import json
import time
import threading

# ─── CONFIG ───────────────────────────────────────────────────────────────────
LINEAR_SPEED   = 0.6    # m/s forward
TURN_SPEED     = 0.8    # rad/s rotation
FRONT_THRESH   = 1.2    # m — obstacle detection distance ahead
SIDE_THRESH    = 0.6    # m — side clearance warning
LOOP_HZ        = 10     # control loop frequency

# Lidar index ranges (720 samples = 0.5 deg/sample, 0=-180deg, 360=0deg, 720=+180deg)
FRONT_L  = 330; FRONT_R  = 390   # ±15 deg forward cone
FL_L     = 270; FL_R     = 330   # front-left
FR_L     = 390; FR_R     = 450   # front-right
LEFT_L   = 180; LEFT_R   = 270   # left side
RIGHT_L  = 450; RIGHT_R  = 540   # right side

latest_ranges = []
lock = threading.Lock()

# ─── HELPERS ──────────────────────────────────────────────────────────────────

def zone_min(ranges, lo, hi):
    """Minimum distance in a lidar index range, ignoring zeros."""
    segment = [float(r) for r in ranges[lo:hi] if float(r) > 0.01]
    return min(segment) if segment else 999.0

def zone_avg(ranges, lo, hi):
    """Average distance in a lidar index range, ignoring zeros."""
    segment = [float(r) for r in ranges[lo:hi] if float(r) > 0.01]
    return sum(segment) / len(segment) if segment else 999.0

def send_velocity(linear, angular):
    """Send Twist command via gz topic CLI."""
    cmd = (
        f'gz topic -t /cmd_vel -m gz.msgs.Twist '
        f'-p "linear: {{x: {linear:.3f}}}, angular: {{z: {angular:.3f}}}"'
    )
    subprocess.run(cmd, shell=True, capture_output=True)

def stop():
    send_velocity(0.0, 0.0)

# ─── LIDAR READER (background thread) ────────────────────────────────────────

def lidar_reader():
    """Continuously echo lidar topic and parse ranges."""
    global latest_ranges
    proc = subprocess.Popen(
        ['gz', 'topic', '-e', '-t', '/lidar', '--json-output'],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    buffer = ""
    for line in proc.stdout:
        buffer += line.strip()
        try:
            data = json.loads(buffer)
            ranges = data.get("ranges", [])
            if ranges:
                with lock:
                    latest_ranges = ranges
            buffer = ""
        except json.JSONDecodeError:
            pass  # keep accumulating until valid JSON

# ─── MAIN CONTROL LOOP ────────────────────────────────────────────────────────

def control_loop():
    print("\n╔══════════════════════════════════════╗")
    print("║   WAREHOUSE BOT NAVIGATOR  ACTIVE   ║")
    print("╚══════════════════════════════════════╝\n")
    print(f"{'STATE':<15} {'FRONT':>8} {'FRONT-L':>8} {'FRONT-R':>8} {'ACTION'}")
    print("─" * 65)

    state      = "IDLE"
    turn_dir   = 1      # +1 left, -1 right
    turn_ticks = 0

    time.sleep(2.0)     # wait for simulator to settle

    interval = 1.0 / LOOP_HZ

    while True:
        t_start = time.time()

        with lock:
            ranges = list(latest_ranges)

        if len(ranges) < 600:
            print("Waiting for lidar data...", end='\r')
            time.sleep(0.5)
            continue

        # ── Zone measurements ──
        front   = zone_min(ranges, FRONT_L, FRONT_R)
        front_l = zone_min(ranges, FL_L,    FL_R)
        front_r = zone_min(ranges, FR_L,    FR_R)
        left    = zone_avg(ranges, LEFT_L,  LEFT_R)
        right   = zone_avg(ranges, RIGHT_L, RIGHT_R)

        # ── Decision logic ──
        if turn_ticks > 0:
            action = "TURNING"
            send_velocity(0.0, turn_dir * TURN_SPEED)
            turn_ticks -= 1

        elif front > FRONT_THRESH and front_l > SIDE_THRESH and front_r > SIDE_THRESH:
            state  = "FORWARD"
            action = "Cruising"
            send_velocity(LINEAR_SPEED, 0.0)

        elif front < FRONT_THRESH:
            state = "OBSTACLE"

            if front < 0.4:
                # Very close — reverse slightly first
                send_velocity(-0.2, 0.0)
                time.sleep(0.3)

            if left > right:
                turn_dir   = 1              # turn left
                action     = "Turning LEFT"
            else:
                turn_dir   = -1             # turn right
                action     = "Turning RIGHT"

            turn_ticks = int(LOOP_HZ * 0.8)
            send_velocity(0.0, turn_dir * TURN_SPEED)

        elif front_l < SIDE_THRESH:
            state  = "ADJUST"
            action = "Nudge RIGHT"
            send_velocity(LINEAR_SPEED * 0.5, -TURN_SPEED * 0.4)

        elif front_r < SIDE_THRESH:
            state  = "ADJUST"
            action = "Nudge LEFT"
            send_velocity(LINEAR_SPEED * 0.5, TURN_SPEED * 0.4)

        else:
            state  = "FORWARD"
            action = "Cruising"
            send_velocity(LINEAR_SPEED, 0.0)

        # ── Telemetry ──
        print(
            f"{state:<15} {front:>7.2f}m {front_l:>7.2f}m {front_r:>7.2f}m   {action}",
            end='\r'
        )

        # ── Loop timing ──
        elapsed = time.time() - t_start
        time.sleep(max(0, interval - elapsed))

# ─── ENTRY POINT ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    reader_thread = threading.Thread(target=lidar_reader, daemon=True)
    reader_thread.start()

    try:
        control_loop()
    except KeyboardInterrupt:
        print("\n\nStopping robot...")
        stop()
        print("Navigator shut down cleanly.")
