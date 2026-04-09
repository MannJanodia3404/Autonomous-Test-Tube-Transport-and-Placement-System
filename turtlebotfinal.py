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
WAIT_TIME = 2
PC_SERVER = "http://192.168.8.190:5002"

# -------------------------------
class VelocityPublisher(Node):
    def __init__(self):
        super().__init__('velocity_publisher')
        self.publisher = self.create_publisher(Twist, '/cmd_vel', 10)

    def publish(self, twist):
        self.publisher.publish(twist)

# -------------------------------
def move_back(vel_pub, duration=2.5):
    twist = Twist()
    twist.linear.x = -0.15
    twist.angular.z = 0.2

    start_time = time.time()
    while time.time() - start_time < duration and rclpy.ok():
        vel_pub.publish(twist)
        time.sleep(0.1)

    twist.linear.x = 0.0
    twist.angular.z = 0.0
    vel_pub.publish(twist)

# -------------------------------
def go_to(navigator, pose, name=""):
    navigator.info(f"Going to {name}...")
    navigator.goToPose(pose)

    while not navigator.isTaskComplete():
        rclpy.spin_once(navigator, timeout_sec=0.1)

    if navigator.getResult():
        navigator.info(f"Reached {name}")
    else:
        navigator.warn(f"Failed to reach {name}")

# -------------------------------
def wait_for_localization(navigator, seconds=2.0):
    """Let AMCL settle after undocking"""
    start = time.time()
    while time.time() - start < seconds:
        rclpy.spin_once(navigator, timeout_sec=0.1)

# -------------------------------
def main():
    rclpy.init()

    navigator = TurtleBot4Navigator()
    vel_node = VelocityPublisher()

    navigator.waitUntilNav2Active()
    input("Localize robot in RViz, then press Enter...")

    # Waypoints
    wp1 = navigator.getPoseStamped(
        [0.4753264784812927, 4.959275245666504],
        TurtleBot4Directions.NORTH
    )

    wp2 = navigator.getPoseStamped(
        [-1.7286961078643799, 1.1475142240524292],
        TurtleBot4Directions.NORTH
    )

    # Go to start
    go_to(navigator, wp2, "Waypoint 2 (Start)")
    time.sleep(WAIT_TIME)

    while rclpy.ok():

        # ---------------- GO TO DOCK ----------------
        go_to(navigator, wp1, "Dock")

        # ---------------- DOCK ----------------
        navigator.info("Docking...")
        navigator.dock()

        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.05)

        navigator.info("Docked")

        # ---------------- TRIGGER NIRYO ----------------
        try:
            requests.get(f"{PC_SERVER}/start_niryo", timeout=2)
            print("Triggered Niryo")
        except:
            print("Failed to trigger Niryo")

        # ---------------- WAIT NIRYO ----------------
        print("Waiting for Niryo...")
        while rclpy.ok():
            try:
                res = requests.get(f"{PC_SERVER}/niryo_done", timeout=1)
                if res.text.strip() == "done":
                    print("Niryo done → undocking")
                    break
            except:
                pass
            time.sleep(0.3)

        # ---------------- UNDOCK ----------------
        navigator.info("Undocking...")
        navigator.undock()

        while not navigator.isTaskComplete():
            rclpy.spin_once(navigator, timeout_sec=0.05)

        navigator.info("Undocked")

        #  CRITICAL FIX BLOCK ----------------

        # Stop any leftover tasks
        navigator.cancelTask()

        # Move slightly away from dock
        move_back(vel_node)

        # Clear costmaps (VERY IMPORTANT)
        navigator.clearAllCostmaps()

        # Let localization settle
        wait_for_localization(navigator, 2.0)

        time.sleep(1)

        # ---------------- GO BACK TO WP2 ----------------
        go_to(navigator, wp2, "Waypoint 2")

        time.sleep(WAIT_TIME)

# -------------------------------
if __name__ == '__main__':
    main()
