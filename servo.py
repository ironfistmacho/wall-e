import time

try:
    from gpiozero import AngularServo
    GPIO_AVAILABLE = True
except (ImportError, OSError):
    GPIO_AVAILABLE = False
    print("[ServoController] Warning: gpiozero not available. Running in SIMULATION mode.")

class ServoController:
    """
    Controls an SG90 Servo motor mounted with the HC-SR04 ultrasonic sensor.
    Allows sweeping from -90 degrees (look left) to 90 degrees (look right).
    """
    def __init__(self, pin=18):
        self.pin = pin
        self.current_angle = 0
        
        if GPIO_AVAILABLE:
            try:
                # SG90 usually works well with a pulse width range of 0.5ms to 2.5ms
                self.servo = AngularServo(
                    pin, 
                    min_angle=-90, 
                    max_angle=90, 
                    min_pulse_width=0.5/1000, 
                    max_pulse_width=2.5/1000
                )
                self.center()
            except Exception as e:
                print(f"[ServoController] GPIO initialization failed: {e}. Switching to simulation.")
                self._init_simulation()
        else:
            self._init_simulation()

    def _init_simulation(self):
        self.is_simulated = True
        print("[ServoController] Simulation initialized.")

    def set_angle(self, angle):
        """Set the servo angle in degrees (-90 to +90). 0 is center."""
        # Bound the angle between -90 and +90
        angle = max(-90, min(90, angle))
        self.current_angle = angle
        
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            self.servo.angle = angle
        else:
            print(f"[ServoController SIM] Rotating to angle {angle}°")
        time.sleep(0.3)  # Give the servo motor time to reach the target angle

    def center(self):
        """Center the servo."""
        self.set_angle(0)

    def look_left(self):
        """Turn the servo to look left (approx. -75 degrees)."""
        self.set_angle(-75)

    def look_right(self):
        """Turn the servo to look right (approx. 75 degrees)."""
        self.set_angle(75)

    def cleanup(self):
        """Clean up GPIO resources."""
        self.center()
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            self.servo.close()
            print("[ServoController] Cleaned up GPIOs.")

if __name__ == "__main__":
    print("Testing ServoController...")
    servo = ServoController()
    try:
        print("Centering...")
        servo.center()
        time.sleep(1)
        
        print("Looking left...")
        servo.look_left()
        time.sleep(1)
        
        print("Looking right...")
        servo.look_right()
        time.sleep(1)
        
        print("Centering...")
        servo.center()
        time.sleep(1)
    finally:
        servo.cleanup()
