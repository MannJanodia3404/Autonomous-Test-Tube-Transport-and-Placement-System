import cv2
import cv2.aruco as aruco
import numpy as np
import time
from pyniryo import NiryoRobot

# =========================
# CONFIG (Units: CM)
# =========================
ROBOT_IP = "192.168.8.150"
MARKER_SIZE_CM = 4.0        
INITIAL_JOINTS = [0.0, 0.4, -0.7, 0.0, -1.3, 0.0]

# --- Load Calibration ---
mtx = np.load("camera_matrix.npy")
dist = np.load("dist_coeffs.npy")

def get_marker_poses_cm(frame, mtx, dist):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    aruco_dict = aruco.getPredefinedDictionary(aruco.DICT_4X4_100)
    parameters = aruco.DetectorParameters()
    detector = aruco.ArucoDetector(aruco_dict, parameters)
    
    corners, ids, _ = detector.detectMarkers(gray)
    poses = {}
    
    if ids is not None:
        half = MARKER_SIZE_CM / 2
        obj_points = np.array([
            [-half,  half, 0], [ half,  half, 0],
            [ half, -half, 0], [-half, -half, 0]
        ], dtype=np.float32)
        
        for i in range(len(ids)):
            _, rvec, tvec = cv2.solvePnP(obj_points, corners[i], mtx, dist)
            poses[ids[i][0]] = tvec.flatten()
            aruco.drawDetectedMarkers(frame, corners, ids)
            cv2.drawFrameAxes(frame, mtx, dist, rvec, tvec, 2.0)
            
    return poses, frame

def main():
    try:
        # 1. Connect
        client = NiryoRobot(ROBOT_IP)
        print("✅ Connected to Ned2")
        
        # 2. Initial Position (Use move_joints for raw lists)
        client.move_joints(*INITIAL_JOINTS) 
        
        cap = cv2.VideoCapture(0)
        
        print("Press 'q' when ID 0 is visible to start.")
        ref_xyz = None
        while True:
            ret, frame = cap.read()
            if not ret: break
            poses, debug_frame = get_marker_poses_cm(frame, mtx, dist)
            
            if 0 in poses:
                cv2.putText(debug_frame, "ID 0 READY", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                ref_xyz = poses[0]
            
            cv2.imshow('Robot Vision', debug_frame)
            if cv2.waitKey(1) & 0xFF == ord('q') and ref_xyz is not None:
                break

        # 3. Execution Loop
        for target_id in [1, 2, 3, 4]:
            if target_id in poses:
                target_xyz = poses[target_id]
                
                # CM Offsets
                dx_cm = target_xyz[0] - ref_xyz[0]
                dy_cm = target_xyz[1] - ref_xyz[1]
                
                # Convert to Meters for move_pose
                dx_m, dy_m = dx_cm/100.0, dy_cm/100.0
                
                print(f"Moving to ID {target_id}: {dx_cm:.1f}cm, {dy_cm:.1f}cm")
                
                # USE move_pose directly with raw numbers
                # client.move_pose(x, y, z, roll, pitch, yaw)
                client.move_pose(dx_m, dy_m, 0.1, 0, 1.57, 0)
                time.sleep(1)
                
                # Return to start
                client.move_joints(*INITIAL_JOINTS)
            else:
                print(f"ID {target_id} not seen.")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        client.close_connection()

if __name__ == "__main__":
    main()