import os
import time

try:
    from gpiozero import PWMOutputDevice, OutputDevice
    GPIO_AVAILABLE = True
except (ImportError, OSError):
    GPIO_AVAILABLE = False
    print("[MotorController] Warning: gpiozero not available. Running in SIMULATION mode.")

class MotorController:
    """
    Controls 4 BO Motors using L298N Motor Driver.
    Left side motors: wired in parallel to Out 1 / Out 2.
    Right side motors: wired in parallel to Out 3 / Out 4.
    """
    def __init__(self, in1=5, in2=6, ena=12, in3=23, in4=24, enb=13):
        self.in1_pin = in1
        self.in2_pin = in2
        self.ena_pin = ena
        self.in3_pin = in3
        self.in4_pin = in4
        self.enb_pin = enb
        
        self.current_speed = 0.5  # Speed from 0.0 to 1.0
        
        if GPIO_AVAILABLE:
            try:
                # Left motor pins
                self.left_in1 = OutputDevice(in1)
                self.left_in2 = OutputDevice(in2)
                self.left_ena = PWMOutputDevice(ena)
                
                # Right motor pins
                self.right_in3 = OutputDevice(in3)
                self.right_in4 = OutputDevice(in4)
                self.right_enb = PWMOutputDevice(enb)
                
                self.stop()
            except Exception as e:
                print(f"[MotorController] GPIO initialization failed: {e}. Switching to simulation.")
                self._init_simulation()
        else:
            self._init_simulation()

    def _init_simulation(self):
        self.is_simulated = True
        print("[MotorController] Simulation initialized.")

    def set_speed(self, speed):
        """Set speed of motors (value between 0.0 and 1.0)."""
        self.current_speed = max(0.0, min(1.0, speed))
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            self.left_ena.value = self.current_speed
            self.right_enb.value = self.current_speed
        else:
            print(f"[MotorController SIM] Speed set to {self.current_speed * 100:.1f}%")

    def forward(self, speed=None):
        """Move both motors forward."""
        if speed is not None:
            self.set_speed(speed)
        
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            # Left motor forward
            self.left_in1.on()
            self.left_in2.off()
            self.left_ena.value = self.current_speed
            
            # Right motor forward
            self.right_in3.on()
            self.right_in4.off()
            self.right_enb.value = self.current_speed
        else:
            print(f"[MotorController SIM] Moving FORWARD at speed {self.current_speed}")

    def backward(self, speed=None):
        """Move both motors backward."""
        if speed is not None:
            self.set_speed(speed)
            
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            # Left motor backward
            self.left_in1.off()
            self.left_in2.on()
            self.left_ena.value = self.current_speed
            
            # Right motor backward
            self.right_in3.off()
            self.right_in4.on()
            self.right_enb.value = self.current_speed
        else:
            print(f"[MotorController SIM] Moving BACKWARD at speed {self.current_speed}")

    def left(self, speed=None):
        """Turn left in place (left motor backward, right motor forward)."""
        if speed is not None:
            self.set_speed(speed)
            
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            self.left_in1.off()
            self.left_in2.on()
            self.left_ena.value = self.current_speed
            
            self.right_in3.on()
            self.right_in4.off()
            self.right_enb.value = self.current_speed
        else:
            print(f"[MotorController SIM] Turning LEFT at speed {self.current_speed}")

    def right(self, speed=None):
        """Turn right in place (left motor forward, right motor backward)."""
        if speed is not None:
            self.set_speed(speed)
            
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            self.left_in1.on()
            self.left_in2.off()
            self.left_ena.value = self.current_speed
            
            self.right_in3.off()
            self.right_in4.on()
            self.right_enb.value = self.current_speed
        else:
            print(f"[MotorController SIM] Turning RIGHT at speed {self.current_speed}")

    def stop(self):
        """Stop both motors."""
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            self.left_in1.off()
            self.left_in2.off()
            self.left_ena.value = 0
            
            self.right_in3.off()
            self.right_in4.off()
            self.right_enb.value = 0
        else:
            print("[MotorController SIM] STOPPED")

    def cleanup(self):
        """Clean up GPIO resources."""
        self.stop()
        if GPIO_AVAILABLE and not getattr(self, 'is_simulated', False):
            self.left_in1.close()
            self.left_in2.close()
            self.left_ena.close()
            self.right_in3.close()
            self.right_in4.close()
            self.right_enb.close()
            print("[MotorController] Cleaned up GPIOs.")

if __name__ == "__main__":
    print("Testing MotorController...")
    controller = MotorController()
    try:
        controller.forward(0.6)
        time.sleep(2)
        controller.backward(0.5)
        time.sleep(2)
        controller.left(0.7)
        time.sleep(2)
        controller.right(0.7)
        time.sleep(2)
        controller.stop()
    finally:
        controller.cleanup()
