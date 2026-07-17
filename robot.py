import time
import threading
import random
from motor import MotorController
from servo import ServoController
from sonar import SonarSensor
from oled import OledController
from camera import VisionTracker
from battery import BatteryMonitor

class WallERobot:
    """
    Main controller class for the Wall-E like robot.
    Implements the state machine for exploring, target following, and battery management.
    """
    def __init__(self):
        # Initialize hardware controllers
        print("[Wall-E] Initializing hardware components...")
        self.motors = MotorController()
        self.servo = ServoController()
        self.sonar = SonarSensor()
        self.oled = OledController()
        self.vision = VisionTracker()
        self.battery = BatteryMonitor()
        
        # State settings
        self.running = False
        self.state = "EXPLORE"  # EXPLORE, FOLLOW, LOW_BATTERY
        
        # Settings thresholds
        self.obstacle_threshold = 30.0  # cm
        self.follow_target_min_area = 0.04  # target too far
        self.follow_target_max_area = 0.18  # target too close
        
        # Battery state (simulated drain / charging)
        self.battery_percent = 100.0
        self.is_charging = False
        self._last_battery_update = time.time()
        
        # Follow state timer
        self.target_last_seen = 0.0
        self.target_lost_timeout = 3.0  # seconds to wait before exploring again

    def start(self):
        """Starts the robot main run loop."""
        self.running = True
        self.oled.start()
        
        # Set initial expressions
        self.oled.set_eye_state("neutral")
        self.oled.set_battery(self.battery_percent, self.is_charging)
        
        print("[Wall-E] Robot is starting up! Wall-E is ready.")
        try:
            self._main_loop()
        except KeyboardInterrupt:
            print("[Wall-E] Interrupted by user.")
        finally:
            self.stop()

    def stop(self):
        """Stop all actions and cleanup."""
        print("[Wall-E] Shutting down robot...")
        self.running = False
        self.motors.stop()
        self.servo.center()
        self.oled.stop()
        
        # Call hardware cleanup routines
        self.motors.cleanup()
        self.servo.cleanup()
        self.sonar.cleanup()
        self.vision.cleanup()
        print("[Wall-E] Shutdown complete.")

    def _update_battery(self):
        """Reads real battery voltage and estimates capacity from INA219 sensor."""
        now = time.time()
        dt = now - self._last_battery_update
        if dt >= 2.0:  # Update battery telemetry every 2 seconds
            self._last_battery_update = now
            
            # Read real value from INA219
            self.battery_percent = self.battery.get_percentage()
            
            # Check for low battery threshold
            if self.battery_percent < 15.0 and self.state != "LOW_BATTERY":
                print(f"[Wall-E] Warning: Battery Low ({self.battery_percent}%)! Switching to safe mode.")
                self.state = "LOW_BATTERY"
            
            # Send updated status to the OLED screen
            self.oled.set_battery(self.battery_percent, self.is_charging)

    def _main_loop(self):
        while self.running:
            # 1. Update battery status
            self._update_battery()
            
            # 2. Check current state and perform state action
            if self.state == "LOW_BATTERY":
                self._handle_low_battery()
            elif self.state == "FOLLOW":
                self._handle_follow_state()
            else:  # EXPLORE
                self._handle_explore_state()
                
            time.sleep(0.05)  # Quick loop tick (20Hz)

    def _handle_low_battery(self):
        """Handles low battery state. Stop moving, display sad face."""
        self.motors.stop()
        self.servo.center()
        self.oled.set_eye_state("sad")
        
        print("[Wall-E STATE] LOW BATTERY! Please recharge.")
        # Check if charging was plugged in (e.g. simulation charging helper)
        if self.is_charging:
            self.battery_percent = min(100.0, self.battery_percent + 2.0)
            if self.battery_percent > 30.0:
                print("[Wall-E] Battery recovered. Resuming exploration.")
                self.state = "EXPLORE"
                self.oled.set_eye_state("neutral")
        time.sleep(1.0)

    def _handle_explore_state(self):
        """Controls autonomous exploration and obstacle avoidance."""
        self.oled.set_eye_state("scanning")
        
        # 1. Look for camera tracking targets first.
        # If camera detects target, switch to follow state
        target_found, offset_x, area = self.vision.get_target_offset()
        if target_found:
            print("[Wall-E] Target detected during exploration! Switching to FOLLOW mode.")
            self.state = "FOLLOW"
            self.target_last_seen = time.time()
            self.motors.stop()
            self.oled.set_eye_state("happy")
            return
            
        # 2. Obstacle detection
        distance = self.sonar.get_distance()
        
        if 0.0 < distance < self.obstacle_threshold:
            # Obstacle detected! Perform avoidance routine.
            print(f"[Wall-E Explore] Obstacle detected at {distance:.1f} cm! Avoiding...")
            self.motors.stop()
            self.oled.set_eye_state("sad")
            
            # Look left
            print("[Wall-E Explore] Scanning Left...")
            self.servo.look_left()
            time.sleep(0.4)
            left_dist = self.sonar.get_distance()
            
            # Look right
            print("[Wall-E Explore] Scanning Right...")
            self.servo.look_right()
            time.sleep(0.4)
            right_dist = self.sonar.get_distance()
            
            # Center back
            self.servo.center()
            self.oled.set_eye_state("neutral")
            
            # Decision making
            print(f"[Wall-E Scan Results] Left: {left_dist:.1f}cm | Right: {right_dist:.1f}cm")
            
            if left_dist < self.obstacle_threshold and right_dist < self.obstacle_threshold:
                # Both sides blocked: Spin around
                print("[Wall-E Explore] Both sides blocked. Backing up and spinning.")
                self.motors.backward(0.5)
                time.sleep(0.8)
                self.motors.left(0.6)
                time.sleep(0.8)
            elif left_dist >= right_dist:
                # Left is clearer
                print("[Wall-E Explore] Turning Left towards clear path.")
                self.motors.left(0.6)
                time.sleep(0.5)
            else:
                # Right is clearer
                print("[Wall-E Explore] Turning Right towards clear path.")
                self.motors.right(0.6)
                time.sleep(0.5)
                
            self.motors.stop()
        else:
            # Path is clear: Move forward slowly
            self.motors.forward(0.4)

    def _handle_follow_state(self):
        """Controls tracking and following a visual target."""
        # Query camera
        target_found, offset_x, area = self.vision.get_target_offset()
        
        if target_found:
            self.target_last_seen = time.time()
            self.oled.set_eye_state("happy")
            
            # Align eye pupils with tracking offset to look at target!
            if offset_x < -0.3:
                self.oled.set_eye_state("look_left")
            elif offset_x > 0.3:
                self.oled.set_eye_state("look_right")
            
            # Move control logic:
            # 1. Heading adjustment (turning to keep target centered)
            # If offset_x is positive (target is on right), turn right.
            # If negative (target is on left), turn left.
            turn_speed = min(0.6, max(0.2, abs(offset_x) * 0.5))
            
            # 2. Distance adjustment (moving forward/backward)
            if area < self.follow_target_min_area:
                # Target is too far: Move forward and turn
                if offset_x < -0.15:
                    self.motors.left(turn_speed)  # Pivot left
                elif offset_x > 0.15:
                    self.motors.right(turn_speed)  # Pivot right
                else:
                    self.motors.forward(0.45)
            elif area > self.follow_target_max_area:
                # Target is too close: Back up
                if offset_x < -0.15:
                    self.motors.right(turn_speed)  # Reverse turn left
                elif offset_x > 0.15:
                    self.motors.left(turn_speed)  # Reverse turn right
                else:
                    self.motors.backward(0.4)
            else:
                # At correct distance: Turn in place to center target, otherwise stand still
                if offset_x < -0.15:
                    self.motors.left(turn_speed)
                elif offset_x > 0.15:
                    self.motors.right(turn_speed)
                else:
                    self.motors.stop()
                    # Perform a cute wiggle interaction occasionally
                    if random.random() < 0.05:
                        print("[Wall-E Follow] Wiggling head happily!")
                        self.servo.set_angle(15)
                        time.sleep(0.15)
                        self.servo.set_angle(-15)
                        time.sleep(0.15)
                        self.servo.center()
        else:
            # Target not seen in this frame. Check if timed out.
            elapsed = time.time() - self.target_last_seen
            if elapsed > self.target_lost_timeout:
                print("[Wall-E Follow] Target lost. Returning to EXPLORE state.")
                self.state = "EXPLORE"
                self.motors.stop()
                self.oled.set_eye_state("neutral")
            else:
                # Target temporarily lost: Stop and scan in place
                self.motors.stop()
                self.oled.set_eye_state("scanning")

if __name__ == "__main__":
    robot = WallERobot()
    robot.start()
