import time
import random

try:
    import cv2
    import numpy as np
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False
    print("[VisionTracker] Warning: cv2/numpy not available. Running in SIMULATION mode.")

class VisionTracker:
    """
    Captures frames from the Raspberry Pi camera and tracks targets.
    Supports HSV color tracking (e.g. tracking a green ball).
    """
    def __init__(self, width=320, height=240, color_hsv_min=(35, 40, 40), color_hsv_max=(85, 255, 255)):
        self.width = width
        self.height = height
        
        # Default target color bounds: Green
        self.color_min = np.array(color_hsv_min) if OPENCV_AVAILABLE else None
        self.color_max = np.array(color_hsv_max) if OPENCV_AVAILABLE else None
        
        self.cap = None
        self.is_simulated = False
        
        if OPENCV_AVAILABLE:
            try:
                # Try opening camera index 0 (standard USB or V4L2 Pi Camera)
                self.cap = cv2.VideoCapture(0)
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                
                # Check if camera opened successfully
                success, frame = self.cap.read()
                if not success or frame is None:
                    print("[VisionTracker] Camera hardware not responding. Switching to simulation.")
                    self._init_simulation()
            except Exception as e:
                print(f"[VisionTracker] Camera initialization failed: {e}. Switching to simulation.")
                self._init_simulation()
        else:
            self._init_simulation()

    def _init_simulation(self):
        self.is_simulated = True
        self.sim_target_x = 0  # -1.0 to 1.0 (horizontal offset)
        self.sim_target_area = 0.0  # 0.0 to 1.0 (relative size)
        self.sim_target_found = False
        print("[VisionTracker] Simulation initialized.")

    def get_target_offset(self):
        """
        Processes a frame and looks for the target color.
        Returns:
            found (bool): True if target is detected
            offset_x (float): Horizontal offset from center (-1.0 to 1.0)
            area_ratio (float): Area of the target relative to the frame size (0.0 to 1.0)
        """
        if OPENCV_AVAILABLE and not self.is_simulated:
            try:
                success, frame = self.cap.read()
                if not success or frame is None:
                    return False, 0.0, 0.0
                
                # Flip frame horizontally for easier tracking directions
                frame = cv2.flip(frame, 1)
                
                # Convert BGR to HSV
                hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
                
                # Create mask
                mask = cv2.inRange(hsv, self.color_min, self.color_max)
                
                # Blur and clean up noise
                mask = cv2.GaussianBlur(mask, (5, 5), 0)
                mask = cv2.erode(mask, None, iterations=2)
                mask = cv2.dilate(mask, None, iterations=2)
                
                # Find contours
                contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                if contours:
                    # Pick largest contour
                    largest_contour = max(contours, key=cv2.contourArea)
                    area = cv2.contourArea(largest_contour)
                    
                    # Ignore tiny contours to avoid noise
                    if area > 150:
                        # Find centroid
                        M = cv2.moments(largest_contour)
                        if M["m00"] != 0:
                            cx = int(M["m10"] / M["m00"])
                            cy = int(M["m01"] / M["m00"])
                            
                            # Calculate normalized offset (-1.0 to 1.0)
                            center_x = self.width / 2
                            offset_x = (cx - center_x) / center_x
                            
                            # Calculate area ratio (0.0 to 1.0)
                            frame_area = self.width * self.height
                            area_ratio = area / frame_area
                            
                            return True, round(offset_x, 3), round(area_ratio, 4)
                            
                return False, 0.0, 0.0
            except Exception as e:
                print(f"[VisionTracker] Processing error: {e}")
                return False, 0.0, 0.0
        else:
            # Simulation Mode
            # Simulate a target appearing and drifting around randomly
            if random.random() < 0.05:  # 5% chance to toggle detection
                self.sim_target_found = not self.sim_target_found
                
            if self.sim_target_found:
                # Drift target offset
                self.sim_target_x = max(-1.0, min(1.0, self.sim_target_x + random.uniform(-0.15, 0.15)))
                # Drift target size/closeness
                self.sim_target_area = max(0.01, min(0.3, self.sim_target_area + random.uniform(-0.02, 0.02)))
            else:
                self.sim_target_x = 0.0
                self.sim_target_area = 0.0
                
            if self.sim_target_found:
                print(f"[VisionTracker SIM] Target: Found | Offset: {self.sim_target_x:.2f} | Size: {self.sim_target_area * 100:.1f}%")
            return self.sim_target_found, self.sim_target_x, self.sim_target_area

    def cleanup(self):
        """Release camera hardware."""
        if self.cap is not None:
            self.cap.release()
            print("[VisionTracker] Camera released.")

if __name__ == "__main__":
    print("Testing VisionTracker for 5 seconds...")
    tracker = VisionTracker()
    try:
        t_end = time.time() + 5
        while time.time() < t_end:
            found, offset, size = tracker.get_target_offset()
            if found:
                print(f"Target detected! Offset: {offset}, Size: {size}")
            else:
                print("No target detected.")
            time.sleep(0.5)
    finally:
        tracker.cleanup()
