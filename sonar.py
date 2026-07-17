import time
import random

try:
    from gpiozero import OutputDevice, InputDevice
    GPIO_AVAILABLE = True
except (ImportError, OSError):
    GPIO_AVAILABLE = False
    print("[SonarSensor] Warning: gpiozero not available. Running in SIMULATION mode.")

class SonarSensor:
    """
    Reads distances using the HC-SR04 Ultrasonic sensor.
    Uses Trigger and Echo pins.
    IMPORTANT: Make sure to use a voltage divider (e.g. 1k and 2k resistors) on the ECHO pin 
    to reduce its 5V output down to a safe 3.3V for the Raspberry Pi.
    """
    def __init__(self, trigger=20, echo=21):
        self.trigger_pin = trigger
        self.echo_pin = echo
        
        if GPIO_AVAILABLE:
            try:
                self.trigger = OutputDevice(trigger)
                self.echo = InputDevice(echo)
                self.trigger.off()
                time.sleep(0.1)  # Allow sensor to settle
            except Exception as e:
                print(f"[SonarSensor] GPIO initialization failed: {e}. Switching to simulation.")
                self._init_simulation()
        else:
            self._init_simulation()

    def _init_simulation(self):
        self.is_simulated = True
        self.simulated_distance = 100.0  # start with 100 cm
        print("[SonarSensor] Simulation initialized.")

    def get_distance(self):
        """
        Measure and return distance in centimeters.
        Returns -1.0 if measurement fails or times out.
        """
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            try:
                # Trigger a pulse
                self.trigger.on()
                time.sleep(0.00001)  # 10 microseconds
                self.trigger.off()

                # Wait for Echo to go High
                start_time = time.time()
                timeout = start_time + 0.05  # 50ms timeout (~8.5 meters max range)
                
                while self.echo.value == 0:
                    pulse_start = time.time()
                    if pulse_start > timeout:
                        return -1.0
                
                # Wait for Echo to go Low
                timeout = time.time() + 0.05
                while self.echo.value == 1:
                    pulse_end = time.time()
                    if pulse_end > timeout:
                        return -1.0

                # Calculate duration
                pulse_duration = pulse_end - pulse_start
                # Speed of sound is ~34300 cm/s
                # Distance = (time * speed) / 2
                distance = (pulse_duration * 34300) / 2
                return round(distance, 2)
            except Exception as e:
                print(f"[SonarSensor] Error reading sensor: {e}")
                return -1.0
        else:
            # Simulation mode: drift around some obstacles
            change = random.uniform(-15.0, 15.0)
            self.simulated_distance = max(5.0, min(300.0, self.simulated_distance + change))
            print(f"[SonarSensor SIM] Measured distance: {self.simulated_distance:.2f} cm")
            return round(self.simulated_distance, 2)

    def cleanup(self):
        """Clean up GPIO resources."""
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            self.trigger.close()
            self.echo.close()
            print("[SonarSensor] Cleaned up GPIOs.")

if __name__ == "__main__":
    print("Testing SonarSensor...")
    sonar = SonarSensor()
    try:
        for _ in range(10):
            dist = sonar.get_distance()
            print(f"Distance: {dist} cm")
            time.sleep(0.5)
    finally:
        sonar.cleanup()
