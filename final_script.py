import os
import time
import cv2
import numpy as np
import pyrealsense2 as rs
from pyniryo import *

# ==============================================================================
# 1. SETTINGS & CALIBRATION
# ==============================================================================
ROBOT_IP = "192.168.8.144"
CALIB_FILE = "camera_calibration_5x5.npz"
MARKER_SIZE = 0.05          
SAFE_Z = 0.15               
CAMERA_SCALE = 0.182     
ROBOT_OFFSET_X = 0.1799  
ROBOT_OFFSET_Y = -0.0001 

with np.load(CALIB_FILE) as data:
    mtx, dist = data['camera_matrix'], data['dist_coeffs']

# ==============================================================================
# 2. COORDINATE MAPPING (X-Inversion Fixed)
# ==============================================================================

def get_robot_coords(target_id, poses, corns):
    if target_id == 0: return ROBOT_OFFSET_X, ROBOT_OFFSET_Y
    
    dx = (poses[target_id][0] - poses[0][0]) * CAMERA_SCALE
    dy = (poses[target_id][1] - poses[0][1]) * CAMERA_SCALE
    
    c = corns[0].reshape(4, 2)
    rot_angle = np.arctan2(c[1][1] - c[0][1], c[1][0] - c[0][0])
    
    id0_x = dx * np.cos(rot_angle) - dy * np.sin(rot_angle)
    id0_y = dx * np.sin(rot_angle) + dy * np.cos(rot_angle)
    
    # FLIPPED: -id0_y ensures that 'down' the screen = 'further' from robot
    final_x = (-id0_y) + ROBOT_OFFSET_X
    final_y = (-id0_x) + ROBOT_OFFSET_Y
    
    return final_x, final_y

# ==============================================================================
# 3. MISSION TOOLS
# ==============================================================================

def get_clean_frame(pipeline):
    # DRAIN THE BUFFER: Grab 15 frames as fast as possible and discard them.
    # This forces the camera to show us the 'Now'.
    for _ in range(15):
        pipeline.wait_for_frames()
    
    frames = pipeline.wait_for_frames()
    color_frame = frames.get_color_frame()
    if not color_frame: return None, None, None
    
    img = np.asanyarray(color_frame.get_data())
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    corners, ids, _ = cv2.aruco.detectMarkers(gray, cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
    
    if ids is not None:
        r, t, _ = cv2.aruco.estimatePoseSingleMarkers(corners, MARKER_SIZE, mtx, dist)
        ids_f = ids.flatten()
        poses = {int(ids_f[i]): t[i][0] for i in range(len(ids_f))}
        corns = {int(ids_f[i]): corners[i] for i in range(len(ids_f))}
        return poses, corns, img
    return None, None, img

# ==============================================================================
# 4. EXECUTION
# ==============================================================================

print("Connecting...")
robot = NiryoRobot(ROBOT_IP)
robot.move_to_home_pose()

pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
pipeline.start(config)

try:
    for target_id in [0, 1, 2, 3, 4]:
        # Lift arm high to avoid blocking the camera
        robot.move(PoseObject(ROBOT_OFFSET_X, ROBOT_OFFSET_Y, SAFE_Z + 0.1, 0, 1.57, 0))
        
        print(f"\n--- TARGET ID{target_id} ---")
        
        # 1. Initial Detection
        poses, corns, _ = get_clean_frame(pipeline)
        if poses and 0 in poses and (target_id in poses or target_id == 0):
            x, y = get_robot_coords(target_id, poses, corns)
            print(f"🚀 Found. Moving to X:{x:+.3f} Y:{y:+.3f}")
            robot.move(PoseObject(x, y, SAFE_Z, 0, 1.57, 0))
            
            # 2. Live Inspection Loop
            print(f"   ⏱️  Inspecting for 5s. Move it now!")
            end_time = time.time() + 5
            while time.time() < end_time:
                # We don't use the clean_frame here to keep the FPS high
                f = pipeline.wait_for_frames()
                img_l = np.asanyarray(f.get_color_frame().get_data())
                g_l = cv2.cvtColor(img_l, cv2.COLOR_BGR2GRAY)
                c_l, i_l, _ = cv2.aruco.detectMarkers(g_l, cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
                
                if i_l is not None and target_id in i_l.flatten():
                    r_l, t_l, _ = cv2.aruco.estimatePoseSingleMarkers(c_l, MARKER_SIZE, mtx, dist)
                    p_l = {int(i_l.flatten()[j]): t_l[j][0] for j in range(len(i_l.flatten()))}
                    co_l = {int(i_l.flatten()[j]): c_l[j] for j in range(len(i_l.flatten()))}
                    
                    if 0 in p_l:
                        cx, cy = get_robot_coords(target_id, p_l, co_l)
                        print(f"      [LIVE] X:{cx:+.3f} Y:{cy:+.3f}", end='\r')
                        cv2.putText(img_l, f"LIVE: X{cx:.3f} Y{cy:.3f}", (20, 50), 2, 0.8, (0,255,0), 2)

                cv2.imshow("Real-Time View", img_l)
                cv2.waitKey(1)
            print("\n   Wait finished.")
        else:
            print(f"   ❌ ID{target_id} not seen.")

    robot.move_to_home_pose()

finally:
    pipeline.stop()
    cv2.destroyAllWindows()
    robot.close_connection()