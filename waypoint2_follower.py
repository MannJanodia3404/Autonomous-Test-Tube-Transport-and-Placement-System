import rclpy
from rclpy.node import Node
from turtlebot4_navigation.turtlebot4_navigator import (
    TurtleBot4Directions,
    TurtleBot4Navigator
)
import time
import math
import requests  # to poll the RFID server

# --- CONFIG ---
WAIT_TIME = 10        # wait 10 sec at waypoint 2
LOOP_FOREVER = True   # repeat task forever
RFID_SERVER = "http://192.168.8.186:8080/rfid_check"  # endpoint to check last UID


# -------------------------------
#  Pure Python Quaternion
# -------------------------------
def euler_to_quaternion(roll, pitch, yaw):
    qx = math.sin(roll/2) * math.cos(pitch/2) * math.cos(yaw/2) - \
         math.cos(roll/2) * math.sin(pitch/2) * math.sin(yaw/2)
    qy = math.cos(roll/2) * math.sin(pitch/2) * math.cos(yaw/2) + \
         math.sin(roll/2) * math.cos(pitch/2) * math.sin(yaw/2)
    qz = math.cos(roll/2) * math.cos(pitch/2) * math.sin(yaw/2) - \
         math.sin(roll/2) * math.sin(pitch/2) * math.cos(yaw/2)
    qw = math.cos(roll/2) * math.cos(pitch/2) * math.cos(yaw/2) + \
         math.sin(roll/2) * math.sin(pitch/2) * math.sin(yaw/2)
    return qx, qy, qz, qw


def wait_for_rfid():
    print("Waiting for RFID scan...")
    while True:
        try:
            response = requests.get(RFID_SERVER, timeout=1)
            if response.status_code == 200 and response.text != "":  # UID received
                print(f"RFID detected: {response.text}")
                break
        except requests.RequestException:
            pass
        time.sleep(0.5)  # poll every 0.5 sec


def main():
    rclpy.init()
    navigator = TurtleBot4Navigator()

    navigator.info("Waiting for Nav2 to become active...")
    navigator.waitUntilNav2Active()
    navigator.info("Nav2 is active.")

    # --- MANUAL LOCALIZATION ---
    navigator.info("Localize the robot in RViz, then press Enter.")
    input("Press Enter when localization is complete...")

    # --- DEFINE WAYPOINTS ---
    wp1 = navigator.getPoseStamped([5.6320366859436035,  0.4895556569099426], TurtleBot4Directions.NORTH)
    wp2 = navigator.getPoseStamped([0.9184, 2.3401], TurtleBot4Directions.NORTH)

    cycle = 1
    while rclpy.ok():
        navigator.info(f"=== Starting cycle {cycle} ===")

        # 1️⃣ Go to WP2, wait 10s
        navigator.info("Going to waypoint 2...")
        navigator.goToPose(wp2)
        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.1)
        navigator.info(f"Waiting {WAIT_TIME}s at waypoint 2")
        time.sleep(WAIT_TIME)

        # 2️⃣ Go to WP1, wait for RFID
        navigator.info("Going to waypoint 1...")
        navigator.goToPose(wp1)
        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.1)
        wait_for_rfid()

        # 3️⃣ Back to WP2, wait 10s
        navigator.info("Returning to waypoint 2...")
        navigator.goToPose(wp2)
        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.1)
        navigator.info(f"Waiting {WAIT_TIME}s at waypoint 2")
        time.sleep(WAIT_TIME)

        cycle += 1
        if not LOOP_FOREVER:
            break

    navigator.info("Navigation finished.")
    rclpy.shutdown()


if __name__ == '__main__':
    main()

# -------------------------------
def wait_for_rfid():
    print("Waiting for RFID scan...")
    while True:
        try:
            response = requests.get(RFID_SERVER, timeout=1)
            if response.status_code == 200 and response.text != "":
                print(f"RFID detected: {response.text}")
                break
        except requests.RequestException:
            pass
        time.sleep(0.5)

# -------------------------------
#  Main Navigation Loop


        cycle += 1
        if not LOOP_FOREVER:
            break

    navigator.info("Navigation finished.")
    rclpy.shutdown()

if __name__ == '__main__':
    main()

