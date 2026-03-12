import rclpy
import requests # New library for HTTP requests
from turtlebot4_navigation.turtlebot4_navigator import TurtleBot4Directions, TurtleBot4Navigator

# The IP of the computer running the Niryo Flask server
NIRYO_SERVER_URL = "http://192.168.8.149:5000/trigger_pick" 

def main():
    rclpy.init()
    navigator = TurtleBot4Navigator()

    # Set initial pose
    initial_pose = navigator.getPoseStamped([0.0, 0.0], TurtleBot4Directions.NORTH)
    navigator.setInitialPose(initial_pose)
    navigator.waitUntilNav2Active()

    # Target pose
    x, y = -1.9272972345352173, -1.3991024494171143
    goal_pose = navigator.getPoseStamped([x, y], TurtleBot4Directions.NORTH)

    user_input = input(f"Go to pose ({x}, {y})? Press 'y' to continue: ")
    if user_input.lower() != "y":
        print("Navigation cancelled")
        rclpy.shutdown()
        return

    print("Navigation started")
    navigator.startToPose(goal_pose)

    # Wait until navigation finishes
    while not navigator.isTaskComplete():
        pass

    print("TurtleBot reached destination")

    # --- NEW TRIGGER LOGIC ---
    try:
        print("Sending trigger to Niryo...")
        response = requests.post(NIRYO_SERVER_URL, timeout=5)
        if response.status_code == 200:
            print("Niryo successfully triggered!")
        else:
            print(f"Failed to trigger Niryo. Status: {response.status_code}")
    except Exception as e:
        print(f"Could not connect to Niryo server: {e}")

    rclpy.shutdown()

if __name__ == '__main__':
    main()