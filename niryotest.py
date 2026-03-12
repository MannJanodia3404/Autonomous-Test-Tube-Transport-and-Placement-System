import rclpy
from turtlebot4_navigation.turtlebot4_navigator import TurtleBot4Directions, TurtleBot4Navigator
from pyniryo import NiryoRobot


def main():
    rclpy.init()

    navigator = TurtleBot4Navigator()

    # Set initial pose
    initial_pose = navigator.getPoseStamped([0.0, 0.0], TurtleBot4Directions.NORTH)
    navigator.setInitialPose(initial_pose)

    navigator.waitUntilNav2Active()

    # Target pose
    x = -1.9272972345352173
    y = -1.3991024494171143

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

    # Connect to Niryo Ned 2
    robot = NiryoRobot("192.168.8.149")

    # Make Niryo speak
    robot.say("Reached destination")

    robot.close_connection()

    rclpy.shutdown()


if __name__ == '__main__':
    main()
