import cv2
import pyrealsense2 as rs
import numpy as np
import os

# 1. Setup Folder
folder = "calibration_images"
if not os.path.exists(folder):
    os.makedirs(folder)
    print(f"Created folder: {folder}")

# 2. Configure RealSense Pipeline
pipeline = rs.pipeline()
config = rs.config()
# Standard resolution for calibration
config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)

try:
    pipeline.start(config)
except Exception as e:
    print(f"Error: Could not start RealSense camera. {e}")
    exit()

print("\n--- Calibration Capture Tool ---")
print("Position your checkerboard and use the following keys:")
print(" [S] - Save current frame")
print(" [Q] - Quit and close")

count = 0
try:
    while True:
        # Wait for frames
        frames = pipeline.wait_for_frames()
        color_frame = frames.get_color_frame()
        if not color_frame:
            continue

        # Convert to numpy array
        original_img = np.asanyarray(color_frame.get_data())
        
        # Create a copy to draw the UI elements on (so we save the 'clean' image)
        display_img = original_img.copy()

        # --- UI OVERLAY ---
        # Add instructions and counter to the display window
        cv2.putText(display_img, f"Images Saved: {count}", (20, 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(display_img, "Press 'S' to Save | 'Q' to Quit", (20, 460), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

        # Show the window
        cv2.imshow("RealSense Calibration UI", display_img)
        
        # Handle Keypresses
        key = cv2.waitKey(1) & 0xFF
        
        # SAVE logic
        if key == ord('s') or key == ord('S'):
            file_path = os.path.join(folder, f"calib_img_{count:02d}.jpg")
            # Save the ORIGINAL image (without the text overlay)
            cv2.imwrite(file_path, original_img)
            
            # Visual feedback: Flash the screen green briefly
            flash = np.zeros_like(display_img)
            flash[:] = (0, 255, 0)
            cv2.addWeighted(display_img, 0.7, flash, 0.3, 0, display_img)
            cv2.imshow("RealSense Calibration UI", display_img)
            cv2.waitKey(100) 
            
            count += 1
            print(f"Saved image {count}: {file_path}")
            
        # QUIT logic
        elif key == ord('q') or key == ord('Q'):
            break

finally:
    # Cleanup
    pipeline.stop()
    cv2.destroyAllWindows()
    print(f"\nCapture complete. {count} images are ready in '/{folder}'.")