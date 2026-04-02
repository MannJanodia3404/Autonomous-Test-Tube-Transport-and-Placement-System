import rclpy
from rclpy.node import Node
from turtlebot4_navigation.turtlebot4_navigator import (
    TurtleBot4Directions,
    TurtleBot4Navigator
)
import time
import math

# --- CONFIG ---
WAIT_TIME = 0        # no automatic waiting
LOOP_FOREVER = False  # stop after one cycle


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
    # IMPORTANT: These must be coordinates from RViz (/map frame)
    wp1 = navigator.getPoseStamped([5.5426, 0.6221], TurtleBot4Directions.NORTH)
    wp2 = navigator.getPoseStamped([0.9184, 2.3401], TurtleBot4Directions.NORTH)
    wp3 = navigator.getPoseStamped([0.0417, 0.2425], TurtleBot4Directions.NORTH)

    waypoints = [wp1, wp2, wp3]

    cycle = 1
    while rclpy.ok():
        navigator.info(f"=== Starting cycle {cycle} ===")

        for i, pose in enumerate(waypoints, start=1):
            navigator.info(f"Going to waypoint {i}...")
            navigator.goToPose(pose)

            # Wait for Nav2 to finish
            while not navigator.isTaskComplete():
                rclpy.spin_once(navigator, timeout_sec=0.1)

            # MANUAL CONFIRMATION
            input(f"Press Enter to confirm waypoint {i} reached and continue...")

        navigator.info(f"Cycle {cycle} complete.")

        if not LOOP_FOREVER:
            break

        cycle += 1

    navigator.info("Navigation finished.")
    rclpy.shutdown()


if __name__ == '__main__':
    main()

