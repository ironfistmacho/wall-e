import time

try:
    import smbus2 as smbus
    I2C_AVAILABLE = True
except ImportError:
    try:
        import smbus
        I2C_AVAILABLE = True
    except ImportError:
        I2C_AVAILABLE = False
        print("[BatteryMonitor] Warning: smbus2/smbus not available. Running in SIMULATION mode.")

class BatteryMonitor:
    """
    Interfaces with the INA219 voltage/current sensor at I2C address 0x40.
    Reads battery voltage and estimates capacity percentage for 2S or 3S LiPo configurations.
    """
    def __init__(self, address=0x40, bus_num=1):
        self.address = address
        self.bus_num = bus_num
        self.bus = None
        self.is_simulated = False
        self.simulated_voltage = 8.2  # Start at a fully charged 2S LiPo voltage
        self.simulated_drain_rate = 0.005  # Volts drained per reading cycle
        
        if I2C_AVAILABLE:
            try:
                self.bus = smbus.SMBus(self.bus_num)
                # Test read from the INA219 Bus Voltage Register (0x02)
                self.read_voltage()
            except Exception as e:
                print(f"[BatteryMonitor] INA219 initialization failed: {e}. Switching to simulation.")
                self.is_simulated = True
        else:
            self.is_simulated = True

    def read_voltage(self):
        """
        Reads the Bus Voltage from INA219.
        Returns:
            voltage (float): Measured voltage in Volts.
        """
        if I2C_AVAILABLE and not self.is_simulated:
            try:
                # Bus Voltage Register is 0x02. Read 2 bytes (big endian)
                data = self.bus.read_i2c_block_data(self.address, 0x02, 2)
                val = (data[0] << 8) | data[1]
                
                # In INA219, the bus voltage value is shifted right by 3 bits.
                # The LSB represents 4mV.
                val_shifted = val >> 3
                voltage = val_shifted * 0.004
                return round(voltage, 2)
            except Exception as e:
                print(f"[BatteryMonitor] Error reading INA219: {e}. Falling back to simulation.")
                self.is_simulated = True
                return self.read_voltage()
        else:
            # Simulate battery discharge
            self.simulated_voltage = max(6.0, self.simulated_voltage - self.simulated_drain_rate)
            return round(self.simulated_voltage, 2)

    def get_percentage(self):
        """
        Calculates battery capacity percentage (0-100%) based on voltage.
        Auto-detects between 2S (7.4V nominal) and 3S (11.1V nominal) batteries.
        """
        voltage = self.read_voltage()
        
        # Decide if it's 2S or 3S battery based on voltage
        if voltage > 9.0:
            # 3S LiPo: Full = 12.6V, Depleted = 10.2V
            min_v = 10.2
            max_v = 12.6
        else:
            # 2S LiPo: Full = 8.4V, Depleted = 6.8V
            min_v = 6.8
            max_v = 8.4
            
        percentage = ((voltage - min_v) / (max_v - min_v)) * 100
        return max(0.0, min(100.0, round(percentage, 1)))

if __name__ == "__main__":
    print("Testing BatteryMonitor...")
    monitor = BatteryMonitor()
    for _ in range(5):
        v = monitor.read_voltage()
        pct = monitor.get_percentage()
        print(f"Battery Voltage: {v}V | Estimated Capacity: {pct}%")
        time.sleep(1.0)
