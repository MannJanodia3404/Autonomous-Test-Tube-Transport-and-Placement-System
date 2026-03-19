import cv2
import numpy as np


CAMERA_ID = 0
ARUCO_DICT = cv2.aruco.DICT_4X4_50
MARKER_LENGTH = 1.0   


calib = np.load("elp_calibration.npz")
cameraMatrix = calib["cameraMatrix"]
distCoeffs = calib["distCoeffs"]


cap = cv2.VideoCapture(CAMERA_ID, cv2.CAP_V4L2)
if not cap.isOpened():
    print("ERROR: Could not open camera")
    exit(1)


aruco_dict = cv2.aruco.getPredefinedDictionary(ARUCO_DICT)
parameters = cv2.aruco.DetectorParameters_create()

print("Running... Press q to quit.")

while True:
    ret, frame = cap.read()
    if not ret:
        print("Camera error")
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    
    corners, ids, rejected = cv2.aruco.detectMarkers(
        gray, aruco_dict, parameters=parameters
    )

    if ids is not None:
        ids = ids.flatten()

       
        cv2.aruco.drawDetectedMarkers(frame, corners, ids)

        
        rvecs, tvecs, _ = cv2.aruco.estimatePoseSingleMarkers(
            corners, MARKER_LENGTH, cameraMatrix, distCoeffs
        )

        
        for rvec, tvec in zip(rvecs, tvecs):
            cv2.drawFrameAxes(frame, cameraMatrix, distCoeffs, rvec, tvec, 0.5)


        if 2 in ids:
            idx_ref = np.where(ids == 2)[0][0]
            t_ref = tvecs[idx_ref][0]
            r_ref = rvecs[idx_ref][0]

            
            R_ref, _ = cv2.Rodrigues(r_ref)
            R_ref_inv = R_ref.T

            print("\n==============================")
            print("REFERENCE MARKER = ID 2")
            print("==============================")

            for i, marker_id in enumerate(ids):
                t = tvecs[i][0]
                r = rvecs[i][0]

          
                t_rel = R_ref_inv @ (t - t_ref)

                print(f"Marker {marker_id}:")
                print(f"   Relative Position (to ID 2): "
                      f"X={t_rel[0]:.3f}, Y={t_rel[1]:.3f}, Z={t_rel[2]:.3f}")

        else:
            print("Marker ID 2 not visible")

    cv2.imshow("ArUco Multi Pose", frame)
    key = cv2.waitKey(1) & 0xFF

    if key == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
