import asyncio
import math
from bleak import BleakScanner
import threading
import time
import matplotlib.pyplot as plt
import matplotlib.animation as animation

# --- CONFIGURATION ---
TARGET_NAME = "SEATS_BEACON_01"
MEASURED_POWER = -60  # RSSI at 1 meter (tune)
N_FACTOR = 2.5        # 2.0 = Open field, 3.0 = Complex office (tune)
rssi_history = []
rssi_filter_size = 10    #tune this value for smoothing (tune)

#config for plotting
MAX_POINTS = 50
x_data = []
y_data = []
start_time = time.time()

def rssi_filter(rssi):
    rssi_history.append(rssi)
    if len(rssi_history) > rssi_filter_size:
        rssi_history.pop(0)
    return sum(rssi_history) / len(rssi_history)

def calculate_distance(rssi):
    """
    Formula: Distance = 10 ^ ((Measured_Power - RSSI) / (10 * N))
    """
    if rssi == 0:
        return -1.0 # Error
    
    ratio = (MEASURED_POWER - rssi) / (10 * N_FACTOR)
    return math.pow(10, ratio)


def detection_callback(device, advertisement_data):
    # Note: device.name might be None sometimes, so we check local_name too
    dev_name = device.name or advertisement_data.local_name
    
    if dev_name == TARGET_NAME:
        rssi = advertisement_data.rssi  # GET RSSI FROM ADVERTISEMENT DATA 
        rssi = rssi_filter(rssi)    # Apply filtering
        dist = calculate_distance(rssi)

        # Update data for plotting
        current_time = time.time() - start_time
        x_data.append(current_time)
        y_data.append(dist)
        if len(x_data) > MAX_POINTS:
            x_data.pop(0)
            y_data.pop(0)
        
        print(f"FOUND: {dev_name} | RSSI: {rssi:.1f} | Dist: {dist:.2f}m")


async def run_scan():
    print("Starting Live Scan... (Press Ctrl+C to stop)")
    scanner = BleakScanner(detection_callback=detection_callback)
    await scanner.start()
    
    try:
        while True:
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        print("Stopping scan...")
        await scanner.stop()

def start_ble_thread():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(run_scan())

# PLOTTING
def animate(i):
    ax.clear()
    ax.plot(x_data, y_data, color='red', linewidth=2, marker='x', markersize=5)
    
    # Styling
    ax.set_title(f"Real-Time Tracking: {TARGET_NAME}")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Distance (m)")
    ax.grid(True, linestyle='--', alpha=0.7)
    
    # Dynamic Y-Axis Limits (Optional: locks min to 0)
    ax.set_ylim(bottom=0, top=max(y_data, default=10) + 2)    

#test for BLE scanning and plotting
if __name__ == "__main__":
    try:
        ble_thread = threading.Thread(target=start_ble_thread, daemon=True)
        ble_thread.start()

        fig = plt.figure(figsize=(10, 6))
        ax = fig.add_subplot(1, 1, 1)

        ani = animation.FuncAnimation(fig, animate, interval=1000)
        plt.show()
    except KeyboardInterrupt:
        print("Stopped.")