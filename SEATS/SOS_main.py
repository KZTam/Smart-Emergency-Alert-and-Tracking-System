import paho.mqtt.client as mqtt
import json
import tkinter as tk
from tkinter import font
from datetime import datetime
import time
import threading
from playsound import playsound
import webbrowser
# import pywhatkit
import pandas as pd
from sklearn.neighbors import KNeighborsClassifier
import matplotlib.pyplot as plt
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import LabelEncoder

# --- TODO LIST ---
# 1. mqtt client sometimes no receive message without any info. (seems fixed)
# 2. show the wifi location on the google map.

# --- Configuration ---
BROKER = "broker.hivemq.com"    # Public MQTT broker for testing. (No one hack de trust me bro)
PORT = 1883                     # Default MQTT port
TOPIC = "seats/emergency/alert" # Topic to subscribe. Should be same as ESP32 there
SOUND_FILE = "Danger Alarm Sound Effect Edited.mp3"  

#knn_dataset = 'Dataset/wifi_dataset_.csv'  # Dataset for KNN
knn_dataset = 'wifi_dataset_pulai_1.csv'

# Global variables to handle window state
alert_window = None
start_time = 0
plot_knn = 0
stop_sound = False

# --- Sound Handler (Runs in background) ---
def play_alarm_loop():
    global stop_sound
    stop_sound = False
    while not stop_sound:
        try:
            # block=True ensures it finishes before looping, 
            playsound(SOUND_FILE) 
        except:
            print("Error playing sound.")
            break


# --- UI Functions ---
def update_timer(label_timer):
    if alert_window is not None and alert_window.winfo_exists():
        elapsed = int(time.time() - start_time)
        # Format as MM:SS
        mins, secs = divmod(elapsed, 60)
        # if secs == 10:
        #     ws = threading.Thread(target=send_whatsapp_alert, daemon=True)
        #     ws.start()
        time_str = f"{mins:02d}:{secs:02d}"
        label_timer.config(text=f"Time Elapsed: {time_str}")
        # Schedule next update in 1000ms (1 second)
        alert_window.after(1000, lambda: update_timer(label_timer))

# def send_whatsapp_alert():  #not the thing i want, try use sms, or pushbullet notification library
#     try:
#         pywhatkit.sendwhatmsg_instantly("+0000000000", "Emergency Alert Active for more than 10 seconds!", wait_time=30)
#         close_alert()
#         print("WhatsApp alert sent.")
#     except Exception as e:
#         print(f"Error sending WhatsApp message: {e}")

def close_alert():
    global stop_sound
    stop_sound = True  # Stop the sound loop
    #sound.terminate()  # Terminate the sound process
    if alert_window:
        alert_window.destroy()  # Close the UI
        # alert_window = None
        print("Alert window closed.")

def open_map(lat, lon):
    url = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
    webbrowser.open(url)


def change_plot_knn():
    global plot_knn
    plot_knn = 1

def show_knn_map(sampled_input_pca=None, room_pred=None, probability=None):
    plt.figure(figsize=(12, 8))
    plt.contourf(xx, yy, Z, alpha=0.2, cmap='Set1')

    for i, room_name in enumerate(le.classes_):
        indices = np.where(y == i)
        plt.scatter(X_pca[indices, 0], X_pca[indices, 1], label=f'Recorded {room_name}', alpha=0.6)

    plt.scatter(sampled_input_pca[0, 0], sampled_input_pca[0, 1], 
                c='red', marker='*', s=400, edgecolors='black', 
                label=f'USER: {room_pred} (Prob: {probability:.2f})')

    plt.title("WPS: KNN Location Map")
    plt.xlabel("PCA Component 1 (Signal Variance)")
    plt.ylabel("PCA Component 2 (Signal Variance)")
    plt.legend()
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.show()



def show_alert_ui(data):
    global alert_window, start_time, sound
    
    # Prevent opening multiple windows at once
    # if alert_window and alert_window.winfo_exists():
    #     return

    sound_thread = threading.Thread(target=play_alarm_loop, daemon=True)
    sound_thread.start()

    # sound = multiprocessing.Process(target=warning_sound)   #seems not running
    # sound.start()

    print("creating UI...")
    name = data.get("name", "Unknown User")
    lat = data.get("lat", "0.0")
    lon = data.get("lon", "0.0")
    wifi_rssi = data.get("wifi rssi", [])
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")     
    start_time = time.time()
    

    if wifi_rssi:
        current_scan = {mac: -100 for mac in X.columns}
        for mac, rssi in wifi_rssi.items():
            if mac in current_scan:
                current_scan[mac] = rssi
        
        input_df = pd.DataFrame([current_scan])
        global sampled_input_pca, room_pred, probability
        sampled_input_pca = pca.transform(input_df)
        room_pred = le.inverse_transform(knn.predict(sampled_input_pca))[0]
        probability = knn.predict_proba(sampled_input_pca).max()

        #from room_pred to lat and lon
        if room_pred == "Room_S45_502":
            lat, lon = 1.5543, 103.6481
        elif room_pred == "Room_S45_401":
            lat, lon = 1.5542, 103.6482
        elif room_pred == "bio_electronic_lab":
            lat, lon = 1.5593, 103.6430
        elif room_pred == "P16":
            lat, lon = 1.5591, 103.6438
        elif room_pred == "P03_ground_floor":
            lat, lon = 1.5589, 103.6423
        elif room_pred == "P05_study_corner":
            lat, lon = 1.5597, 103.6427
        elif room_pred == "E2G05 booth":
            lat, lon = 1.5524, 103.6132
        elif room_pred == "E1G02 booth":
            lat, lon = 1.5525, 103.6129
        else:
            lat, lon = 0.0, 0.0

    # --- Create Alert Window ---
    alert_window = tk.Tk()
    alert_window.iconphoto(True, tk.PhotoImage(file="Warning_icon.png"))
    alert_window.title("SEATS - EMERGENCY ALERT")
    alert_window.configure(bg="#ff3333") # Red Background
    alert_window.geometry("800x600")
    alert_window.attributes("-topmost", True) # Force window to front

    # set exit handler
    alert_window.protocol("WM_DELETE_WINDOW", close_alert)

    # Fonts
    font_sos = font.Font(family="Helvetica", size=60, weight="bold")
    font_header = font.Font(family="Helvetica", size=14, weight="bold")
    font_info = font.Font(family="Helvetica", size=18)

    # --- Widgets ---
    
    # SOS Label
    lbl_sos = tk.Label(alert_window, text="SOS RECEIVED", font=font_sos, bg="#ff3333", fg="white")
    lbl_sos.pack(pady=(20,20), expand=True)

    # Info Frame (White box in middle)
    frame_info = tk.Frame(alert_window, bg="white", padx=20, pady=20)
    frame_info.pack(fill="both", expand=True, padx=30, pady=10)

    # User Name
    tk.Label(frame_info, text="USER IDENTITY:", font=font_header, bg="white", fg="#555").pack()
    tk.Label(frame_info, text=name, font=font_info, bg="white", fg="black").pack(pady=(0, 10))

    # Location
    tk.Label(frame_info, text="ESTIMATE LOCATION:", font=font_header, bg="white", fg="#555").pack()
    # loc_text = f"Latitude: {lat}\nLongitude: {lon}"
    # loc_text += f"\n{room_pred} (Prob: {probability:.2f})" if wifi_rssi else ""
    loc_text = ""
    loc_text = "No location data." #if lat == 0.0 and lon == 0.0 and not wifi_rssi else ""
    loc_text = f"Latitude: {lat}     Longitude: {lon}" if lat != 0.0 or lon != 0.0 else ""
    loc_text = f"{room_pred} (Prob: {probability:.2f})" if wifi_rssi else "No location data."
    tk.Label(frame_info, text=loc_text, font=font_info, bg="white", fg="black").pack()
    
    # Map Button
    btn_map = tk.Button(frame_info, text="View on Google Maps", bg="#ddd", command=lambda: open_map(lat, lon))
    btn_map.pack(pady=5)

    #knn map button
    if wifi_rssi:
        btn_knn_map = tk.Button(frame_info, text="View WPS KNN Map (Backend)", bg="#ddd",command=change_plot_knn)
        btn_knn_map.pack(pady=5)

    # Time Detected
    tk.Label(frame_info, text="TIME DETECTED:", font=font_header, bg="white", fg="#555").pack(pady=(10,0))
    tk.Label(frame_info, text=timestamp, font=font_info, bg="white", fg="black").pack()

    # Timer Label (Red section bottom)
    lbl_timer = tk.Label(alert_window, text="Time Elapsed: 00:00", font=("Courier", 20, "bold"), bg="#ff3333", fg="yellow")
    lbl_timer.pack(pady=10)

    # Acknowledge Button
    btn_close = tk.Button(alert_window, text="STOP ALARM", font=("Arial", 12, "bold"), 
                          bg="white", fg="red", height=2, width=30, command=close_alert)
    btn_close.pack(pady=(0, 20))

    # Start the timer update loop
    update_timer(lbl_timer)
    
    # Run UI Loop
    alert_window.mainloop()

# --- MQTT Handlers (using callback method)---
def on_message(client, userdata, msg):
    try:
        #payload = []
        payload = msg.payload.decode('utf-8')
        print(f"Received: {payload}")
        data = json.loads(payload)
            
        # We must run the UI in the main thread.  
        # because we are not using client.loop_forever().
        show_alert_ui(data)
    except Exception as e:
        print(f"Error processing message: {e}")

def on_connect(client, userdata, flags, rc, properties=None):
    print(f"Connected to MQTT Broker with result code {rc}, listening...")
    client.subscribe(TOPIC)


# --- Main Execution ---
df = pd.read_csv(knn_dataset)
X = df.drop(columns=['room'])
y = df['room']

le = LabelEncoder()
y = le.fit_transform(y)
pca = PCA(n_components=2)
X_pca = pca.fit_transform(X)
# print(X_pca)
knn = KNeighborsClassifier(n_neighbors=5
                           ,weights="distance")
knn.fit(X_pca, y)

x_min, x_max = X_pca[:, 0].min() - 5, X_pca[:, 0].max() + 5
y_min, y_max = X_pca[:, 1].min() - 5, X_pca[:, 1].max() + 5
xx, yy = np.meshgrid(np.arange(x_min, x_max, 0.5),
                     np.arange(y_min, y_max, 0.5))

Z = knn.predict(np.c_[xx.ravel(), yy.ravel()])
Z = Z.reshape(xx.shape)

print("Starting MQTT Client...")
client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2,reconnect_on_failure=True)
client.on_message = on_message
client.on_disconnect = lambda client, userdata, flag, rc, properties=None: print("Disconnected. Attempting to reconnect...")
client.on_connect = on_connect
client.connect(BROKER, PORT, 60)
#client.subscribe(TOPIC)

client.loop_start()

while True:
    if plot_knn:
        show_knn_map(sampled_input_pca, room_pred, probability) #fixed! running this in main thread will not corrupt with mqtt client
        plot_knn = 0
    time.sleep(1)   #maintain main thread alive