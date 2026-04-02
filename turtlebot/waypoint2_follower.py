import rclpy
from turtlebot4_navigation.turtlebot4_navigator import (
    TurtleBot4Directions,
    TurtleBot4Navigator
)
import time
import requests

# --- CONFIG ---
WAIT_TIME = 5
LOOP_FOREVER = True
RFID_SERVER = "http://192.168.8.186:8080/rfid_check"

# -------------------------------
# Wait for RFID Scan
# -------------------------------
def wait_for_rfid():
    print("Waiting for RFID scan...")
    while True:
        try:
            response = requests.get(RFID_SERVER, timeout=1)
            if response.status_code == 200 and response.text.strip() != "":
                print(f"RFID detected: {response.text}")
                return
        except requests.RequestException:
            pass
        time.sleep(0.5)

# -------------------------------
# Main Function
# -------------------------------
def main():
    rclpy.init()
    navigator = TurtleBot4Navigator()

    navigator.info("Waiting for Nav2...")
    navigator.waitUntilNav2Active()
    navigator.info("Nav2 Active")

    # Manual localization (only first time)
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

    cycle = 1

    while rclpy.ok():
        navigator.info(f"=== Cycle {cycle} ===")

        # -------------------------
        # 1. Go to Waypoint 2
        # -------------------------
        navigator.info("Going to Waypoint 2...")
        navigator.goToPose(wp2)

        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.1)

        navigator.info(f"Waiting {WAIT_TIME} seconds at Waypoint 2")
        time.sleep(WAIT_TIME)

        # -------------------------
        # 2. Go to Waypoint 1 (Dock)
        # -------------------------
        navigator.info("Going to Waypoint 1 (Dock)...")
        navigator.goToPose(wp1)

        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.1)

        # -------------------------
        # 3. Dock
        # -------------------------
        navigator.info("Docking...")
        navigator.dock()

        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.1)

        navigator.info("Docked successfully")

        # -------------------------
        # 4. Wait for RFID
        # -------------------------
        wait_for_rfid()

        # -------------------------
        # 5. Undock
        # -------------------------
        navigator.info("Undocking...")
        navigator.undock()

        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.1)

        navigator.info("Undocked successfully")

        # -------------------------
        # 6. Small delay for localization stability
        # -------------------------
        time.sleep(2)

        cycle += 1

        if not LOOP_FOREVER:
            break

    navigator.info("Navigation Finished")
    rclpy.shutdown()


if __name__ == '__main__':
    main()
