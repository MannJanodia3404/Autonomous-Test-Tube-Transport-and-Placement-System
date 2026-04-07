from flask import Flask, request
from pyniryo import NiryoRobot, JointsPosition
import math
import time
import threading

app = Flask(__name__)

# ---------------- NIRYO SETUP ----------------
robot = NiryoRobot("192.168.8.150")

robot.calibrate_auto()
robot.set_learning_mode(False)

FAST_SPEED = 90
SLOW_SPEED = 30

# ---------------- HELPERS ----------------
def deg_to_rad(joints_deg):
    return [math.radians(j) for j in joints_deg]

def move_fast_and_precise(joints_deg):
    joints_rad = deg_to_rad(joints_deg)
    joint_obj = JointsPosition(*joints_rad)

    robot.set_arm_max_velocity(FAST_SPEED)
    robot.move(joint_obj)

    robot.set_arm_max_velocity(SLOW_SPEED)
    robot.move(joint_obj)

# ---------------- POSITIONS ----------------
home_joints = [1.79, 1.45, -5.25, 0.27, -84.12, -3.42]


pick_approach_joints = [-3.01, -30.32, 25.47, 3.7, -84.64, -3.77]

# Pick position (unchanged)
pick_joints = [-1.7, -37.7, 16.1, -2.1, -72.69, -0.26]

rfid_joints = [48.01, -9.06, 8.63, -2.46, -84.47, -3.16]

# Move to HOME on startup
print("Moving to HOME...")
move_fast_and_precise(home_joints)

# ---------------- RFID ----------------
last_uid = None
task_done = False

@app.route('/rfid', methods=['GET'])
def rfid():
    global last_uid
    uid = request.args.get('uid')
    if uid:
        last_uid = uid
        print(f"Card UID received: {uid}")
        return "OK", 200
    return "No UID", 400

def wait_for_rfid():
    global last_uid
    print("Waiting for RFID scan...")
    while True:
        if last_uid:
            print(f"RFID detected: {last_uid}")
            last_uid = None
            return
        time.sleep(0.5)

# ---------------- MAIN TASK ----------------
def niryo_task():
    global task_done
    task_done = False

    print("Niryo triggered")

    try:
        # 1. Go to NEW pick approach
        move_fast_and_precise(pick_approach_joints)

        # 2. Open gripper
        print("Opening gripper")
        robot.open_gripper()

        # 3. Go to pick
        move_fast_and_precise(pick_joints)

        # 4. Close gripper
        print("Closing gripper")
        robot.close_gripper()

        # 5. Safe lift (back to approach)
        move_fast_and_precise(pick_approach_joints)

        # 6. Home
        move_fast_and_precise(home_joints)

        # 7. RFID
        move_fast_and_precise(rfid_joints)

        # 8. Wait RFID
        wait_for_rfid()

        
        threading.Thread(
            target=move_fast_and_precise,
            args=(home_joints,)
        ).start()

        task_done = True

        print("Done → returning home")

    except Exception as e:
        print(" Error:", e)

# ---------------- TRIGGERS ----------------
@app.route('/start_niryo', methods=['GET'])
def start_niryo():
    threading.Thread(target=niryo_task).start()
    return "started", 200

@app.route('/niryo_done', methods=['GET'])
def niryo_done():
    global task_done
    if task_done:
        task_done = False
        return "done", 200
    return "", 200

# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
