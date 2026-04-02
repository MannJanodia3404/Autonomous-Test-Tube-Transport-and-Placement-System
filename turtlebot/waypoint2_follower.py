import rclpy
from rclpy.node import Node
from turtlebot4_navigation.turtlebot4_navigator import (
    TurtleBot4Directions,
    TurtleBot4Navigator
)
from geometry_msgs.msg import Twist
import time
import requests

# --- CONFIG ---
WAIT_TIME = 5
RFID_SERVER = "http://192.168.8.186:8080/rfid_check"

# 🔥 ADD THIS (PC running Niryo server)
NIRYO_TRIGGER = "http://192.168.8.186:8080/start_niryo"

# -------------------------------
# Helper Node for cmd_vel
# -------------------------------
class VelocityPublisher(Node):
    def __init__(self):
        super().__init__('velocity_publisher')
        self.publisher = self.create_publisher(Twist, '/cmd_vel', 10)

    def publish(self, twist):
        self.publisher.publish(twist)

# -------------------------------
# Wait for RFID
# -------------------------------
def wait_for_rfid():
    print("Waiting for RFID scan...")
    while rclpy.ok():
        try:
            response = requests.get(RFID_SERVER, timeout=1)
            if response.status_code == 200 and response.text.strip() != "":
                print(f"RFID detected: {response.text}")
                return
        except:
            pass
        time.sleep(0.5)

# -------------------------------
# Move robot backward
# -------------------------------
def move_back(vel_pub, duration=2.5):
    print("Moving back to avoid re-docking...")

    twist = Twist()
    twist.linear.x = -0.1
    twist.angular.z = 0.3

    start_time = time.time()
    while time.time() - start_time < duration and rclpy.ok():
        vel_pub.publish(twist)
        time.sleep(0.1)

    twist.linear.x = 0.0
    twist.angular.z = 0.0
    vel_pub.publish(twist)

# -------------------------------
# Navigation helper
# -------------------------------
def go_to(navigator, pose, name=""):
    navigator.info(f"Going to {name}...")
    navigator.goToPose(pose)

    while not navigator.isTaskComplete():
        rclpy.spin_once(navigator, timeout_sec=0.1)

    result = navigator.getResult()

    if result:
        navigator.info(f"Reached {name}")
    else:
        navigator.warn(f"Failed to reach {name}")

# -------------------------------
# Main
# -------------------------------
def main():
    rclpy.init()

    navigator = TurtleBot4Navigator()
    vel_node = VelocityPublisher()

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

    # Start → WP2
    go_to(navigator, wp2, "Waypoint 2 (Start)")
    time.sleep(WAIT_TIME)

    while rclpy.ok():

        # -------------------------
        # Go to Dock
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

        # 🔥 TRIGGER NIRYO (ONLY ADDITION)
        try:
            requests.get(NIRYO_TRIGGER, timeout=2)
            print("✅ Triggered Niryo task")
        except:
            print("❌ Failed to trigger Niryo")

        # -------------------------
        # Wait RFID (your original logic stays)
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

        # -------------------------
        # Move away
        # -------------------------
        move_back(vel_node)

        # -------------------------
        # Reset Nav2
        # -------------------------
        navigator.cancelTask()
        navigator.clearAllCostmaps()
        time.sleep(1)

        # -------------------------
        # Go to WP2
        # -------------------------
        go_to(navigator, wp2, "Waypoint 2")

        time.sleep(WAIT_TIME)

# -------------------------------
if __name__ == '__main__':
    main()
