import sys
import math
import threading
import time
import serial
import os

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QSlider, QPushButton, QTextEdit
)

from PyQt5.QtCore import Qt, pyqtSignal
from pyniryo import NiryoRobot

ROBOT_IP = "192.168.8.149"
SERIAL_PORT = "/dev/cu.usbserial-0001"
BAUD_RATE = 115200

# HOME POSITION
HOME_POS = [
    -0.011382349511273038,
    0.61,
    -0.5340488393310666,
    0.06758780825676114,
    -0.15962665552989952,
    -0.0075772503496351895
]

# START POSITION
START_POS = [
    1.5318517377361291,
    -0.5807473915146274,
    -0.7506860874056107,
    0.11820917425698729,
    1.1611308028396374,
    -0.03212094295580581
]

# APPROACH POSITION
APPROACH_POS = [
    1.4938035600426525,
    -0.8398031217296417,
    -0.27347816332532116,
    -0.006043269561749831,
    0.9479074733235335,
    -0.06586852028928991
]

# PLACE 1 POSITIONS (Existing)
PLACE_APPROACH_POS = [
    -1.5880988331289343,
    -0.29593758285718463,
    0.1401020375442632,
    9.265358979293481e-05,
    0.078140366592375,
    9.265358979293481e-05
]

PLACE_DOWN_POS = [
    -1.6078838855295419,
    -0.7443615369135838,
    -0.2552988138365482,
    -0.10575202077431634,
    0.8543346452625094,
    0.04764605801424793
]

# PLACE 2 POSITIONS (New)
PLACE_APPROACH_POS_2 = [
    -2.3947202002306334, 
    0.3282200829240195, 
    -0.6840284726134434, 
    -0.03672288531946233, 
    0.24994621483556667, 
    0.06451984668098998
]

PLACE_DOWN_POS_2 = [
    -2.3658035851835915, 
    -0.554993313072199, 
    -0.8279483227328958, 
    -0.1563733867745425, 
    1.1657327452032944, 
    0.046112077226362125
]

class NiryoController(QWidget):
    update_state_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()

        print("Connecting to robot...")
        self.robot = NiryoRobot(ROBOT_IP)
        self.robot.update_tool()
        self.robot.set_volume(150)

        print("Connecting to RFID...")
        self.ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)

        self.joints = [0]*6
        self.sliders = []
        self.gripper_state = "Open"

        self.init_ui()
        self.load_current_pose()
        self.update_state_signal.connect(self.update_state_display)

    # ---------------- UI ----------------
    def init_ui(self):
        layout = QVBoxLayout()
        for i in range(6):
            row = QHBoxLayout()
            label = QLabel(f"Joint {i+1}")
            slider = QSlider(Qt.Horizontal)
            slider.setMinimum(-180)
            slider.setMaximum(180)
            slider.valueChanged.connect(self.slider_changed)
            row.addWidget(label)
            row.addWidget(slider)
            layout.addLayout(row)
            self.sliders.append(slider)

        speed_row = QHBoxLayout()
        speed_label = QLabel("Speed")
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setMinimum(1)
        self.speed_slider.setMaximum(100)
        self.speed_slider.setValue(50)
        self.speed_slider.valueChanged.connect(self.update_speed)
        speed_row.addWidget(speed_label)
        speed_row.addWidget(self.speed_slider)
        layout.addLayout(speed_row)

        button_row = QHBoxLayout()
        open_btn = QPushButton("Open Gripper")
        close_btn = QPushButton("Close Gripper")
        home_btn = QPushButton("HOME")
        state_btn = QPushButton("STATE")
        pos1_btn = QPushButton("RUN SEQUENCE") # Renamed for clarity

        open_btn.clicked.connect(self.open_gripper)
        close_btn.clicked.connect(self.close_gripper)
        home_btn.clicked.connect(self.go_home)
        state_btn.clicked.connect(self.get_state)
        pos1_btn.clicked.connect(self.run_pos1)

        button_row.addWidget(open_btn)
        button_row.addWidget(close_btn)
        button_row.addWidget(home_btn)
        button_row.addWidget(state_btn)
        button_row.addWidget(pos1_btn)

        layout.addLayout(button_row)
        self.text_box = QTextEdit()
        self.text_box.setReadOnly(True)
        layout.addWidget(self.text_box)

        self.setLayout(layout)
        self.setWindowTitle("Niryo Ned2 Controller")
        self.resize(600,500)

    # ---------------- LOAD CURRENT POSE ----------------
    def load_current_pose(self):
        joints = self.robot.get_joints()
        deg = [math.degrees(j) for j in joints]
        for i in range(6):
            self.sliders[i].setValue(int(deg[i]))
            self.joints[i] = joints[i]

    # ---------------- SLIDER CONTROL ----------------
    def slider_changed(self):
        for i in range(6):
            deg = self.sliders[i].value()
            self.joints[i] = math.radians(deg)
        try:
            self.robot.move_joints(self.joints)
        except:
            pass

    # ---------------- SPEED ----------------
    def update_speed(self):
        try:
            self.robot.set_arm_max_velocity(self.speed_slider.value())
        except:
            pass

    # ---------------- GRIPPER ----------------
    def open_gripper(self):
        self.robot.open_gripper(speed=500)
        self.gripper_state = "Open"

    def close_gripper(self):
        self.robot.close_gripper(speed=500)
        self.gripper_state = "Closed"

    # ---------------- HOME ----------------
    def go_home(self):
        self.robot.move_joints(HOME_POS)

    # ---------------- STATE ----------------
    def get_state(self):
        thread = threading.Thread(target=self.read_robot_state)
        thread.start()

    def read_robot_state(self):
        joints = self.robot.get_joints()
        joints_deg = [math.degrees(j) for j in joints]
        pose = self.robot.get_pose()
        text = f"""
Joint Positions (rad):
{joints}

Joint Positions (deg):
{joints_deg}

TCP Pose
X: {pose[0]:.3f}
Y: {pose[1]:.3f}
Z: {pose[2]:.3f}
Roll: {pose[3]:.3f}
Pitch: {pose[4]:.3f}
Yaw: {pose[5]:.3f}

Gripper: {self.gripper_state}
"""
        self.update_state_signal.emit(text)

    def update_state_display(self, text):
        self.text_box.setText(text)

    # ---------------- SPEECH ----------------
    def speak(self, text):
        try:
            self.robot.say(text, 0)
        except Exception as e:
            print(f"Speech error: {e}")

    # ---------------- RFID ----------------
    def wait_for_rfid(self):
        print("Waiting for RFID scan...")
        while True:
            if self.ser.in_waiting:
                raw = self.ser.readline()
                tag = raw.decode("utf-8", errors="ignore").strip()
                if tag:
                    print("RFID:", tag)
                    return tag
            time.sleep(0.1)

    # ---------------- LINEAR LIFT ----------------
    def linear_lift(self):
        pose = self.robot.get_pose()
        lift_height = 0.20
        target_z = pose[2] + lift_height
        self.robot.move_pose(pose[0], pose[1], target_z, pose[3], pose[4], pose[5])

    # ---------------- LINEAR PLACE (BIN 1) ----------------
    def linear_place(self):
        print("Move to place approach 1")
        self.robot.move_joints(PLACE_APPROACH_POS)
        time.sleep(1)
        
        approach_pose = self.robot.get_pose()
        self.robot.move_joints(PLACE_DOWN_POS)
        place_pose = self.robot.get_pose()

        print("Linear move down (Bin 1)")
        self.robot.move_pose(approach_pose[0], approach_pose[1], place_pose[2], 
                             approach_pose[3], approach_pose[4], approach_pose[5])
        time.sleep(1)
        self.open_gripper()
        time.sleep(1)
        print("Linear move up")
        self.robot.move_pose(approach_pose[0], approach_pose[1], approach_pose[2], 
                             approach_pose[3], approach_pose[4], approach_pose[5])

    # ---------------- LINEAR PLACE 2 (BIN 2) ----------------
    def linear_place_2(self):
        print("Move to place approach 2")
        self.robot.move_joints(PLACE_APPROACH_POS_2)
        time.sleep(1)
        
        approach_pose = self.robot.get_pose()
        self.robot.move_joints(PLACE_DOWN_POS_2)
        place_pose = self.robot.get_pose()

        print("Linear move down (Bin 2)")
        self.robot.move_pose(approach_pose[0], approach_pose[1], place_pose[2], 
                             approach_pose[3], approach_pose[4], approach_pose[5])
        time.sleep(1)
        self.open_gripper()
        time.sleep(1)
        print("Linear move up")
        self.robot.move_pose(approach_pose[0], approach_pose[1], approach_pose[2], 
                             approach_pose[3], approach_pose[4], approach_pose[5])

    # ---------------- MAIN SEQUENCE ----------------
    def run_pos1(self):
        thread = threading.Thread(target=self.pos1_sequence)
        thread.start()

    def pos1_sequence(self):
        try:
            print("Move to start")
            self.robot.move_joints(START_POS)

            print("Approach")
            self.robot.set_arm_max_velocity(50)
            self.robot.move_joints(APPROACH_POS)
            time.sleep(1)

            print("Close gripper")
            self.close_gripper()
            time.sleep(1)

            print("Linear lift")
            self.linear_lift()

            print("Move home for scanning")
            self.robot.move_joints(HOME_POS)

            # --- RFID Logic Start ---
            tag = self.wait_for_rfid()
            
            if "81A03868" in tag:
                self.speak("going to bin 1")
                print("Target: Bin 1")
                self.linear_place()
            elif "44730A2412D80" in tag:
                self.speak("going to bin 2")
                print("Target: Bin 2")
                self.linear_place_2()
            else:
                self.speak("the tag number is invalid")
                print(f"Invalid tag: {tag}")
            # --- RFID Logic End ---

            time.sleep(1)
            print("Return home")
            self.robot.move_joints(HOME_POS)

        except Exception as e:
            print("Sequence error:", e)

# ---------------- MAIN ----------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = NiryoController()
    window.show()
    sys.exit(app.exec_())