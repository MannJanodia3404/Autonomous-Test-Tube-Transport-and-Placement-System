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
pick_joints = [-1.7, -37.7, 16.1, -2.1, -72.69, -0.26]
rfid_joints = [48.01, -9.06, 8.63, -2.46, -84.47, -3.16]

# ---------------- BIN MAPPING ----------------
bin_approach_map = {
    "44730a2412d80": [-85.41, 11.51, -8.12, 1.15, -96.95, 1.76],
    "4ab30a2412d80": [-85.41, 11.51, -8.12, 1.15, -96.95, 1.76],

    "4a730a2412d80": [-125.78, 1.36, -7.86, -0.61, -82.45, -1.31],
    "4b12fa2412d80": [-125.78, 1.36, -7.86, -0.61, -82.45, -1.31],
}

# ---------------- RFID SYNC (FIXED) ----------------
rfid_event = threading.Event()
scanned_uid = None
lock = threading.Lock()

# Move to HOME on startup
print("Moving to HOME...")
move_fast_and_precise(home_joints)

# ---------------- RFID API ----------------
@app.route('/rfid', methods=['GET'])
def rfid():
    global scanned_uid
    uid = request.args.get('uid')

    if uid:
        with lock:
            scanned_uid = uid.strip().lower()
        print(f" RFID received: {scanned_uid}")
        rfid_event.set()  # signal waiting thread
        return "OK", 200

    return "No UID", 400

def wait_for_rfid():
    print(" Waiting for RFID scan...")
    rfid_event.wait()  # BLOCK until scan happens

    with lock:
        uid = scanned_uid

    rfid_event.clear()
    print(f"RFID detected: {uid}")
    return uid

def go_to_bin(uid):
    if uid in bin_approach_map:
        print(f" Moving to bin for UID: {uid}")
        move_fast_and_precise(bin_approach_map[uid])
    else:
        print(f" Unknown UID: {uid}")

# ---------------- MAIN TASK ----------------
task_done = False

def niryo_task():
    global task_done
    task_done = False

    print(" Niryo triggered")

    try:
        # Pick sequence
        move_fast_and_precise(pick_approach_joints)

        print("Opening gripper")
        robot.open_gripper()

        move_fast_and_precise(pick_joints)

        print("Closing gripper")
        robot.close_gripper()

        move_fast_and_precise(pick_approach_joints)
        move_fast_and_precise(home_joints)

        # RFID position
        move_fast_and_precise(rfid_joints)

        # WAIT FOR RFID (FIXED)
        uid = wait_for_rfid()

        # MOVE TO BIN
        go_to_bin(uid)

        # Return home async
        threading.Thread(
            target=move_fast_and_precise,
            args=(home_joints,)
        ).start()

        task_done = True
        print(" Done → returning home")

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
    app.run(host='0.0.0.0', port=5002)
