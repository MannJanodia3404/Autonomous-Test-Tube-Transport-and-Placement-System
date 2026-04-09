from flask import Flask, request
from pyniryo import NiryoRobot, JointsPosition
import math
import time
import threading

app = Flask(__name__)

# ---------------- NIRYO SETUP ----------------
# Connection to Niryo Ned2
robot = NiryoRobot("192.168.8.144")

# robot.calibrate_auto()  # Omitted per instruction
robot.set_learning_mode(False)
robot.clear_collision_detected()

FAST_SPEED = 60
SLOW_SPEED = 20

# ---------------- SHARED STATE & SYNC ----------------
rfid_event = threading.Event()
scanned_uid = None
lock = threading.Lock()
task_done = False 

# ---------------- HELPERS ----------------
def deg_to_rad(joints_deg):
    return [math.radians(j) for j in joints_deg]

def move_joints(joints_deg, speed=FAST_SPEED):
    joints_rad = deg_to_rad(joints_deg)
    robot.set_arm_max_velocity(speed)
    robot.move(JointsPosition(*joints_rad))

def safe_move_joints(joints, speed=FAST_SPEED):
    try:
        move_joints(joints, speed)
    except Exception:
        print("⚠️ Collision detected → clearing and retrying...")
        try:
            robot.clear_collision_detected()
            time.sleep(0.5)
            move_joints(joints, speed)
        except Exception as e:
            print("❌ Move failed again:", e)

# ---------------- POSITIONS ----------------
home_joints = [-4.31, 22.97, -22.61, 1.32, -7.04, 0.88]
pick_approach_joints = [-1.52, -28.07, -20.88, -7.03, 38.05, 4.84]
pick_joints = [-1.52, -46.29, -20.18, -5.09, 61.34, -0.52]
rfid_joints = [44.87, 19.41, -40.93, -13.53, 11.07, 6.6]

# BIN A
binA_approach_joints = [-83.58, 27.92, -48.83, -6.5, 18.19, 1.5]
binA_place_approach_joints = [-82.88, 25.49, -66.71, 0.97, 41.48, -0.08]
binA_place_joints = [-82.88, 20.89, -67.75, -1.49, 43.24, 0.97]

# BIN A HOLE 2 (OFFSETS)
binA_place_approach_offset_joints = [-71.11, 21.32, -60.28, -1.66, 34.45, 4.75]
binA_place_offset_joints = [-71.11, 14.99, -64.02, -1.84, 41.22, 4.49]
offset_diff_A = [binA_place_approach_offset_joints[i] - binA_place_approach_joints[i] for i in range(6)]
binA_approach_offset_joints = [binA_approach_joints[i] + offset_diff_A[i] for i in range(6)]

# BIN B
binB_approach_joints = [-132.15, 5.09, -35.46, -2.9, 26.54, -2.19]
binB_place_approach_joints = [-131.89, -0.9, -41.45, -5.09, 33.13, 3.26]
binB_place_joints = [-131.8, -5.32, -43.45, -6.15, 37.61, 3.7]

# BIN B HOLE 2 (OFFSETS)
binB_place_approach_offset_joints = [-123.52, 8.91, -52.21, -2.37, 34.89, 3.17]
binB_place_offset_joints = [-123.52, 4.22, -53.43, -1.49, 36.12, 3.26]
binB_offset_diff = [binB_place_approach_offset_joints[i] - binB_place_approach_joints[i] for i in range(6)]
binB_approach_offset_joints = [binB_approach_joints[i] + binB_offset_diff[i] for i in range(6)]

# ---------------- BIN DROP-OFF LOGIC ----------------
def execute_place_sequence(approach, place_approach, place_pos):
    safe_move_joints(approach)
    safe_move_joints(place_approach)
    safe_move_joints(place_pos, speed=SLOW_SPEED)
    robot.open_gripper()
    time.sleep(0.5)
    safe_move_joints(place_approach)
    safe_move_joints(approach)

def go_to_bin_a_hole1():
    print("➡️ Bin A → Hole 1")
    execute_place_sequence(binA_approach_joints, binA_place_approach_joints, binA_place_joints)

def go_to_bin_a_hole2():
    print("➡️ Bin A → Hole 2")
    execute_place_sequence(binA_approach_offset_joints, binA_place_approach_offset_joints, binA_place_offset_joints)

def go_to_bin_b_hole1():
    print("➡️ Bin B → Hole 1")
    execute_place_sequence(binB_approach_joints, binB_place_approach_joints, binB_place_joints)

def go_to_bin_b_hole2():
    print("➡️ Bin B → Hole 2")
    execute_place_sequence(binB_approach_offset_joints, binB_place_approach_offset_joints, binB_place_offset_joints)

def go_to_bin(uid):
    uid = uid.lower()
    if uid == "49b30a2412d80":
        go_to_bin_a_hole1()
    elif uid == "47d2fa2412d80":
        go_to_bin_a_hole2()
    elif uid == "4a330a2412d80":
        go_to_bin_b_hole1()
    elif uid == "4a730a2412d80":
        go_to_bin_b_hole2()
    else:
        print(f"❌ Unknown tag: {uid}. Moving to Home.")
        safe_move_joints(home_joints)

# ---------------- MAIN SEQUENCES ----------------
def pick_sequence():
    safe_move_joints(pick_approach_joints)
    robot.open_gripper()
    safe_move_joints(pick_joints, speed=SLOW_SPEED)
    robot.close_gripper()
    time.sleep(0.5)
    safe_move_joints(pick_approach_joints)

def wait_for_rfid():
    print("🕐 Waiting for RFID scan via /rfid...")
    rfid_event.wait()
    with lock:
        uid = scanned_uid
    rfid_event.clear()
    return uid

def niryo_task():
    global task_done
    task_done = False
    try:
        print("🚀 Starting Sequence")
        safe_move_joints(home_joints)
        
        pick_sequence()
        safe_move_joints(home_joints)
        
        safe_move_joints(rfid_joints)
        uid = wait_for_rfid()
        
        # RFID scan is finished: Set flag for niryo_done endpoint
        task_done = True
        print(f"✅ RFID Scan Finished: {uid}")
        
        safe_move_joints(home_joints)
        go_to_bin(uid)
        
        safe_move_joints(home_joints)
        print("🏁 Sequence completed.")
    except Exception as e:
        print(f"❌ Error during task: {e}")

# ---------------- FLASK API ----------------
@app.route('/rfid', methods=['GET'])
def rfid():
    global scanned_uid
    uid = request.args.get('uid')
    if uid:
        with lock:
            scanned_uid = uid.strip().lower()
        rfid_event.set()
        return "OK", 200
    return "No UID provided", 400

@app.route('/start_niryo', methods=['GET'])
def start_niryo():
    threading.Thread(target=niryo_task).start()
    return "started", 200

@app.route('/niryo_done', methods=['GET'])
def niryo_done():
    global task_done
    if task_done:
        task_done = False # Reset for next run
        return "done", 200
    return "running", 200

# ---------------- RUN ----------------
if __name__ == '__main__':
    # Initial positioning
    safe_move_joints(home_joints)
    # Start server
    app.run(host='0.0.0.0', port=5002)