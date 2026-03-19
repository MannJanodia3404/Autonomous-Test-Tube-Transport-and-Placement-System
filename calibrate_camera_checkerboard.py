import cv2
import numpy as np

CHECKERBOARD = (7, 7)
SQUARE_SIZE = 1.0

objp = np.zeros((CHECKERBOARD[0] * CHECKERBOARD[1], 3), np.float32)
objp[:, :2] = np.mgrid[0:CHECKERBOARD[0], 0:CHECKERBOARD[1]].T.reshape(-1, 2)
objp *= SQUARE_SIZE

objpoints = []
imgpoints = []

cap = cv2.VideoCapture(0, cv2.CAP_V4L2)

if not cap.isOpened():
    print("ERROR: Could not open camera")
    exit(1)

print("Press c to capture, q to calibrate.")
print("Debug: key codes will be printed below.")

while True:
    ret, frame = cap.read()
    if not ret:
        print("ERROR: Failed to read frame")
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    found, corners = cv2.findChessboardCorners(gray, CHECKERBOARD, None)

    if found:
        cv2.drawChessboardCorners(frame, CHECKERBOARD, corners, found)
        cv2.putText(frame, "DETECTED", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
    else:
        cv2.putText(frame, "NOT DETECTED", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

    cv2.putText(frame, f"Captures: {len(objpoints)}", (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)

    cv2.imshow("Calibration", frame)

   
    cv2.setWindowProperty("Calibration", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)

    key = cv2.waitKeyEx(1)
    if key != -1:
        print("Key pressed:", key)

    
    if key in [ord('c'), ord('C')]:
        if found:
            print(f"Captured frame #{len(objpoints)+1}")
            objpoints.append(objp)
            imgpoints.append(corners)
        else:
            print("Ignored: checkerboard not detected")

    elif key in [ord('q'), ord('Q')]:
        if len(objpoints) < 5:
            print(f"Need at least 5 captures. You have {len(objpoints)}.")
            continue
        print("Starting calibration...")
        break

cap.release()
cv2.destroyAllWindows()


ret, cameraMatrix, distCoeffs, rvecs, tvecs = cv2.calibrateCamera(
    objpoints, imgpoints, gray.shape[::-1], None, None
)

np.savez("elp_calibration.npz",
         cameraMatrix=cameraMatrix,
         distCoeffs=distCoeffs)

print("\nCalibration complete!")
print("Saved as elp_calibration.npz")
