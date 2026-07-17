import time
import threading
import math
import random

try:
    from luma.core.interface.serial import i2c
    from luma.core.render import canvas
    from luma.oled.device import ssd1306
    from PIL import ImageDraw, ImageFont, Image
    OLED_AVAILABLE = True
except (ImportError, OSError):
    OLED_AVAILABLE = False
    print("[OledController] Warning: luma.oled/PIL not available. Running in SIMULATION mode.")

class OledController:
    """
    Manages the SSD1306 128x64 OLED display.
    Runs a background thread to animate Wall-E eyes and show battery status.
    """
    def __init__(self, port=1, address=0x3C):
        self.port = port
        self.address = address
        
        self.battery_level = 100.0  # Percentage 0-100
        self.is_charging = False
        self.eye_state = "neutral"  # neutral, happy, sad, look_left, look_right, scanning
        self.running = False
        self.thread = None
        self.lock = threading.Lock()
        
        # Internal animation variables
        self._charge_anim_frame = 0
        self._blink_timer = time.time()
        self._is_blinking = False
        self._blink_duration = 0.15
        
        if OLED_AVAILABLE:
            try:
                serial = i2c(port=self.port, address=self.address)
                self.device = ssd1306(serial)
                self.device.clear()
            except Exception as e:
                print(f"[OledController] Hardware I2C OLED connection failed: {e}. Switching to simulation.")
                self._init_simulation()
        else:
            self._init_simulation()

    def _init_simulation(self):
        self.is_simulated = True
        print("[OledController] Simulation initialized.")

    def set_battery(self, level, is_charging=False):
        """Set current battery level (0-100) and charging status."""
        with self.lock:
            self.battery_level = max(0.0, min(100.0, level))
            self.is_charging = is_charging

    def set_eye_state(self, state):
        """Set look/expression: neutral, happy, sad, look_left, look_right, scanning."""
        with self.lock:
            if state in ["neutral", "happy", "sad", "look_left", "look_right", "scanning"]:
                self.eye_state = state

    def start(self):
        """Start the background animation thread."""
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        print("[OledController] Background thread started.")

    def stop(self):
        """Stop the background thread."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
            print("[OledController] Background thread stopped.")

    def _run_loop(self):
        fps = 10
        frame_time = 1.0 / fps
        
        while self.running:
            start_time = time.time()
            
            # Update animation counters
            with self.lock:
                if self.is_charging:
                    # Animate battery level cycling up
                    self._charge_anim_frame = (self._charge_anim_frame + 5) % 100
                else:
                    self._charge_anim_frame = self.battery_level
                
                # Check for random blink
                now = time.time()
                if not self._is_blinking and (now - self._blink_timer > random.uniform(3.0, 7.0)):
                    self._is_blinking = True
                    self._blink_timer = now
                elif self._is_blinking and (now - self._blink_timer > self._blink_duration):
                    self._is_blinking = False
                    self._blink_timer = now

            if OLED_AVAILABLE and not getattr(self, 'is_simulated', False):
                try:
                    with canvas(self.device) as draw:
                        self._draw_screen(draw)
                except Exception as e:
                    print(f"[OledController] Draw error: {e}")
            else:
                # Text simulation output
                if random.random() < 0.1:  # Limit console spam
                    print(f"[OledController SIM] Eye: {self.eye_state} | Battery: {self.battery_level:.1f}% (Charging: {self.is_charging})")
            
            # Control frame rate
            sleep_time = frame_time - (time.time() - start_time)
            if sleep_time > 0:
                time.sleep(sleep_time)

    def _draw_screen(self, draw):
        """Perform Pillow drawing operations on OLED canvas."""
        # 1. Draw Expressive Wall-E Eyes
        if self._is_blinking:
            # Draw blinking (flat lines)
            draw.line((25, 30, 55, 30), fill=255, width=4)
            draw.line((73, 30, 103, 30), fill=255, width=4)
        else:
            # Eye positions: left eye centered at (40, 28), right eye centered at (88, 28)
            # Wall-E has slightly binocular, trapezoid-like round eyes
            # We can represent them using overlapping shapes or thick polygons
            
            r = 16  # radius of outer lens
            pupil_offset_x = 0
            pupil_offset_y = 0
            
            if self.eye_state == "look_left":
                pupil_offset_x = -4
            elif self.eye_state == "look_right":
                pupil_offset_x = 4
            elif self.eye_state == "scanning":
                # Sine-wave look sweep
                pupil_offset_x = int(5 * math.sin(time.time() * 5))
            
            # Left Eye Lens
            draw.ellipse((40 - r, 28 - r, 40 + r, 28 + r), outline=255, fill=0)
            # Right Eye Lens
            draw.ellipse((88 - r, 28 - r, 88 + r, 28 + r), outline=255, fill=0)
            
            # Pupil drawing based on expressions
            if self.eye_state == "happy":
                # Happy arcs (half ellipses)
                draw.chord((40 - r + 3, 28 - r + 3, 40 + r - 3, 28 + r - 3), 180, 360, fill=255)
                draw.chord((88 - r + 3, 28 - r + 3, 88 + r - 3, 28 + r - 3), 180, 360, fill=255)
            elif self.eye_state == "sad":
                # Tilted down (sad/sympathetic) - we draw slanted polygon eyelids
                # Left eye lid slanting down to center
                draw.ellipse((40 - r + 3, 28 - r + 3, 40 + r - 3, 28 + r - 3), fill=255)
                draw.polygon([(24, 12), (56, 26), (56, 12)], fill=0) # cut top-right corner
                
                # Right eye lid slanting down to center
                draw.ellipse((88 - r + 3, 28 - r + 3, 88 + r - 3, 28 + r - 3), fill=255)
                draw.polygon([(104, 12), (72, 26), (72, 12)], fill=0) # cut top-left corner
            else:
                # Neutral / Scanning / Looking left-right: draw solid circle pupils
                draw.ellipse((40 - 5 + pupil_offset_x, 28 - 5 + pupil_offset_y, 40 + 5 + pupil_offset_x, 28 + 5 + pupil_offset_y), fill=255)
                draw.ellipse((88 - 5 + pupil_offset_x, 28 - 5 + pupil_offset_y, 88 + 5 + pupil_offset_x, 28 + 5 + pupil_offset_y), fill=255)

        # 2. Draw Battery Status bar at the bottom
        # Let's draw it in the range: X: 44 to 84 (width 40), Y: 52 to 62 (height 10)
        bx = 44
        by = 52
        bw = 36
        bh = 10
        
        # Battery Outline
        draw.rectangle((bx, by, bx + bw, by + bh), outline=255, fill=0)
        # Battery Positive Terminal Tip (knob)
        draw.rectangle((bx + bw, by + 3, bx + bw + 2, by + bh - 3), outline=255, fill=255)
        
        # Draw Fill Level inside
        fill_pct = self._charge_anim_frame
        fill_width = int((bw - 4) * (fill_pct / 100.0))
        if fill_width > 0:
            draw.rectangle((bx + 2, by + 2, bx + 2 + fill_width, by + bh - 2), fill=255)
            
        # Draw battery percentage label
        # Left of battery: show value
        draw.text((8, 51), f"{int(self.battery_level)}%", fill=255)
        
        # Right of battery: show charge mode indicator
        if self.is_charging:
            draw.text((90, 51), "CHG", fill=255)
        elif self.battery_level < 20:
            draw.text((90, 51), "LOW", fill=255)
        else:
            draw.text((90, 51), "OK", fill=255)

    def cleanup(self):
        """Clean up display."""
        self.stop()
        if OLED_AVAILABLE and not getattr(self, 'is_simulated', False):
            self.device.clear()
            print("[OledController] Cleaned up OLED screen.")

if __name__ == "__main__":
    print("Testing OledController...")
    oled = OledController()
    try:
        oled.start()
        
        print("Changing eye states...")
        for state in ["neutral", "happy", "sad", "look_left", "look_right", "scanning"]:
            print(f"Setting eye to: {state}")
            oled.set_eye_state(state)
            time.sleep(2)
            
        print("Simulating charging...")
        oled.set_battery(45, is_charging=True)
        time.sleep(4)
        
        print("Simulating battery discharging...")
        oled.set_battery(15, is_charging=False)
        time.sleep(4)
        
    finally:
        oled.cleanup()
