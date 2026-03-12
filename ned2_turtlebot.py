import sys
import math
import threading
import time
import serial
from flask import Flask, jsonify
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QSlider, QPushButton, QTextEdit
)
from PyQt5.QtCore import Qt, pyqtSignal
from pyniryo import NiryoRobot

# --- CONFIGURATION ---
ROBOT_IP = "192.168.8.149"
SERIAL_PORT = "/dev/cu.usbserial-0001"
BAUD_RATE = 115200
FLASK_PORT = 5001

# --- POSITIONS ---
HOME_POS = [-0.0113, 0.61, -0.534, 0.067, -0.159, -0.007]
START_POS = [1.531, -0.580, -0.750, 0.118, 1.161, -0.032]
APPROACH_POS = [1.493, -0.839, -0.273, -0.006, 0.947, -0.065]
PLACE_APPROACH_POS = [-1.588, -0.295, 0.140, 0.0, 0.078, 0.0]
PLACE_DOWN_POS = [-1.607, -0.744, -0.255, -0.105, 0.854, 0.047]
PLACE_APPROACH_POS_2 = [-2.394, 0.328, -0.684, -0.036, 0.249, 0.064]
PLACE_DOWN_POS_2 = [-2.365, -0.554, -0.827, -0.156, 1.165, 0.046]

# --- FLASK SERVER SETUP ---
server = Flask(__name__)
niryo_app_reference = None  # Will hold the reference to our UI class

@server.route('/trigger_pick', methods=['POST', 'GET'])
def trigger_pick():
    if niryo_app_reference:
        # Trigger the pick sequence in a new thread so Flask isn't blocked
        niryo_app_reference.run_pos1()
        return jsonify({"status": "success", "message": "Niryo sequence started"}), 200
    return jsonify({"status": "error", "message": "App not initialized"}), 500

class NiryoController(QWidget):
    update_state_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        global niryo_app_reference
        niryo_app_reference = self 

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

    def init_ui(self):
        layout = QVBoxLayout()
        for i in range(6):
            row = QHBoxLayout()
            label = QLabel(f"Joint {i+1}")
            slider = QSlider(Qt.Horizontal)
            slider.setMinimum(-180); slider.setMaximum(180)
            slider.valueChanged.connect(self.slider_changed)
            row.addWidget(label); row.addWidget(slider)
            layout.addLayout(row); self.sliders.append(slider)

        button_row = QHBoxLayout()
        home_btn = QPushButton("HOME")
        pos1_btn = QPushButton("RUN SEQUENCE")
        home_btn.clicked.connect(self.go_home)
        pos1_btn.clicked.connect(self.run_pos1)
        button_row.addWidget(home_btn); button_row.addWidget(pos1_btn)
        layout.addLayout(button_row)

        self.text_box = QTextEdit(); self.text_box.setReadOnly(True)
        layout.addWidget(self.text_box)
        self.setLayout(layout)
        self.setWindowTitle("Niryo Ned2 Controller + API")
        self.resize(600,500)

    def slider_changed(self):
        for i in range(6):
            self.joints[i] = math.radians(self.sliders[i].value())
        try: self.robot.move_joints(self.joints)
        except: pass

    def open_gripper(self):
        self.robot.open_gripper(speed=500); self.gripper_state = "Open"

    def close_gripper(self):
        self.robot.close_gripper(speed=500); self.gripper_state = "Closed"

    def go_home(self): self.robot.move_joints(HOME_POS)

    def speak(self, text):
        try: self.robot.say(text, 0)
        except: pass

    def wait_for_rfid(self):
        while True:
            if self.ser.in_waiting:
                tag = self.ser.readline().decode("utf-8", errors="ignore").strip()
                if tag: return tag
            time.sleep(0.1)

    def linear_lift(self):
        p = self.robot.get_pose()
        self.robot.move_pose(p[0], p[1], p[2] + 0.20, p[3], p[4], p[5])

    def linear_place_1(self):
        self.robot.move_joints(PLACE_APPROACH_POS)
        ap = self.robot.get_pose()
        self.robot.move_joints(PLACE_DOWN_POS)
        dp = self.robot.get_pose()
        self.robot.move_pose(ap[0], ap[1], dp[2], ap[3], ap[4], ap[5])
        self.open_gripper()
        self.robot.move_pose(ap[0], ap[1], ap[2], ap[3], ap[4], ap[5])

    def linear_place_2(self):
        self.robot.move_joints(PLACE_APPROACH_POS_2)
        ap = self.robot.get_pose()
        self.robot.move_joints(PLACE_DOWN_POS_2)
        dp = self.robot.get_pose()
        self.robot.move_pose(ap[0], ap[1], dp[2], ap[3], ap[4], ap[5])
        self.open_gripper()
        self.robot.move_pose(ap[0], ap[1], ap[2], ap[3], ap[4], ap[5])

    def run_pos1(self):
        threading.Thread(target=self.pos1_sequence).start()

    def pos1_sequence(self):
        try:
            self.robot.move_joints(START_POS)
            self.robot.move_joints(APPROACH_POS)
            self.close_gripper()
            self.linear_lift()
            self.robot.move_joints(HOME_POS)

            tag = self.wait_for_rfid()
            if "81A03868" in tag:
                self.speak("going to bin 1"); self.linear_place_1()
            elif "44730A2412D80" in tag:
                self.speak("going to bin 2"); self.linear_place_2()
            else:
                self.speak("the tag number is invalid")

            self.robot.move_joints(HOME_POS)
        except Exception as e: print("Sequence error:", e)

    def load_current_pose(self):
        joints = self.robot.get_joints()
        for i in range(6): self.sliders[i].setValue(int(math.degrees(joints[i])))

    def update_state_display(self, text): self.text_box.setText(text)

def run_flask():
    # Run server on 0.0.0.0 so other devices on the network can see it
    server.run(host='0.0.0.0', port=FLASK_PORT, debug=False, use_reloader=False)

if __name__ == "__main__":
    # Start Flask in a background thread
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()

    app = QApplication(sys.argv)
    window = NiryoController()
    window.show()
    sys.exit(app.exec_())