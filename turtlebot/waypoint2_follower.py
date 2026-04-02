import rclpy
from turtlebot4_navigation.turtlebot4_navigator import (
    TurtleBot4Directions,
    TurtleBot4Navigator
)
import time
import requests

# --- CONFIG ---
WAIT_TIME = 5
RFID_SERVER = "http://192.168.8.186:8080/rfid_check"

# -------------------------------
# Wait for RFID
# -------------------------------
def wait_for_rfid():
    print("Waiting for RFID scan...")
    while True:
        try:
            response = requests.get(RFID_SERVER, timeout=1)
            if response.status_code == 200 and response.text.strip() != "":
                print(f"RFID detected: {response.text}")
                return
        except:
            pass
        time.sleep(0.5)

# -------------------------------
# Move robot backward (CRITICAL FIX)
# -------------------------------
def move_back(navigator, duration=2.5):
    navigator.info("Moving back to avoid re-docking...")

    twist = navigator.createTwist()
    twist.linear.x = -0.1   # move backward slowly

    start_time = time.time()
    while time.time() - start_time < duration:
        navigator.publishVelocity(twist)
        time.sleep(0.1)

    # Stop robot
    twist.linear.x = 0.0
    navigator.publishVelocity(twist)

# -------------------------------
# Navigation helper
# -------------------------------
def go_to(navigator, pose, name=""):
    navigator.info(f"Going to {name}...")
    navigator.goToPose(pose)

    while not navigator.isTaskComplete():
        rclpy.spin_once(navigator, timeout_sec=0.1)

    navigator.info(f"Reached {name}")

# -------------------------------
# Main
# -------------------------------
def main():
    rclpy.init()
    navigator = TurtleBot4Navigator()

    navigator.waitUntilNav2Active()
    input("Localize robot in RViz, then press Enter...")

    # Waypoints
    wp1 = navigator.getPoseStamped(
        [0.17023678123950958, 5.099601745605469],
        TurtleBot4Directions.NORTH
    )

    wp2 = navigator.getPoseStamped(
        [-1.7286961078643799, 1.1475142240524292],
        TurtleBot4Directions.NORTH
    )

    # Start → go to WP2
    go_to(navigator, wp2, "Waypoint 2 (Start)")
    time.sleep(WAIT_TIME)

    while rclpy.ok():

        # -------------------------
        # Go to WP1
        # -------------------------
        go_to(navigator, wp1, "Waypoint 1 (Dock)")

        # -------------------------
        # Dock
        # -------------------------
        navigator.info("Docking...")
        navigator.dock()

        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.05)

        navigator.info("Docked")

        # -------------------------
        # Wait RFID
        # -------------------------
        wait_for_rfid()

        # -------------------------
        # Undock
        # -------------------------
        navigator.info("Undocking...")
        navigator.undock()

        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.05)

        navigator.info("Undocked")

        # 🔥 CRITICAL STEP (THIS FIXES YOUR ISSUE)
        move_back(navigator)

        # Reset navigation
        navigator.cancelTask()
        navigator.clearAllCostmaps()
        time.sleep(1)

        # -------------------------
        # NOW go to WP2 (will work correctly)
        # -------------------------
        go_to(navigator, wp2, "Waypoint 2")

        time.sleep(WAIT_TIME)

# -------------------------------
if __name__ == '__main__':
    main()
