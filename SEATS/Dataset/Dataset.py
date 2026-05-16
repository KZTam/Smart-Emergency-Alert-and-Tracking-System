import paho.mqtt.client as mqtt
import pandas as pd
import json
import os
from datetime import datetime


MQTT_BROKER = "broker.hivemq.com" 
MQTT_TOPIC = "Suddenspark/esp32/router_data"

# CHANGE THIS LABEL when you move to a new room!
CURRENT_ROOM_LABEL = "E1G02 booth"
OUTPUT_FILE = "wifi_dataset_pulai_1.csv"

def on_connect(client, userdata, flags, rc):
    print(f"Connected to MQTT Broker with result code {rc}")
    client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    try:
        # 1. Decode JSON
        payload_str = msg.payload.decode('utf-8')
        data = json.loads(payload_str)
        
        # 2. Add Label and Timestamp
        data['room'] = CURRENT_ROOM_LABEL
        #data['timestamp'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S") #no need
        
        # 3. Save to CSV
        df = pd.DataFrame([data])

        if os.path.isfile(OUTPUT_FILE):
            master_df = pd.read_csv(OUTPUT_FILE)
            master_df = pd.concat([master_df, df], ignore_index=True)
        else:
            master_df = df

        master_df = master_df.fillna(-100)
        cols = [c for c in master_df.columns if c not in ['room']]
        master_df = master_df[cols + ['room']]
        master_df.to_csv(OUTPUT_FILE, index=False)

        print(f"[{CURRENT_ROOM_LABEL}] Data recorded: {len(data)-1} Routers detected.")
        
    except Exception as e:
        print(f"Error processing message: {e}")

# Setup MQTT Client
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.connect(MQTT_BROKER, 1883, 60)

# Start the loop
print(f"Recording data for: {CURRENT_ROOM_LABEL}")
print("Waiting for ESP32 data...")
client.loop_forever()