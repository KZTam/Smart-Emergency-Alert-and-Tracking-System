import asyncio
import math
from bleak import BleakScanner

# --- CONFIGURATION ---
TARGET_NAME = "SEATS_BEACON_01"
MEASURED_POWER = -60  # RSSI at 1 meter (Calibrate this!)
N_FACTOR = 2.5        # 2.0 = Open field, 3.0 = Complex office

def calculate_distance(rssi):
    """
    Formula: Distance = 10 ^ ((Measured_Power - RSSI) / (10 * N))
    """
    if rssi == 0:
        return -1.0 # Error
    
    ratio = (MEASURED_POWER - rssi) / (10 * N_FACTOR)
    distance = math.pow(10, ratio)
    return distance

async def run_scan():
    print(f"Scanning for {TARGET_NAME}...")
    
    # Continuous scanning loop
    while True:
        try:
            devices = await BleakScanner.discover(timeout=2.0)
        except Exception as e:
            print(f"Error during scanning: {e}")
            return
        
        found = False
        for d in devices:
            if d.name == TARGET_NAME:
                found = True
                rssi = d.rssi   # error here
                dist = calculate_distance(rssi)
                
                print(f"FOUND SEATS! | RSSI: {rssi}dBm | Approx Distance: {dist:.2f} meters")
        
        if not found:
            print("Scanning...")

# Run the async loop (test for BLE scanning)
if __name__ == "__main__":
    try:
        asyncio.run(run_scan())
    except KeyboardInterrupt:
        print("Stopped.")