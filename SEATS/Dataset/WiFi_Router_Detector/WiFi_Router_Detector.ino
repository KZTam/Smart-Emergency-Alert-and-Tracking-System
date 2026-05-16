#include <WiFi.h>
#include <PubSubClient.h>

// --- CONFIGURATION ---
const char* ssid = "Suddenspark";
const char* password = "cjiv6912";
const char* mqtt_server = "broker.hivemq.com";
const char* topic = "Suddenspark/esp32/router_data";
uint16_t mqtt_port = 1883;

WiFiClient espClient;
PubSubClient client(espClient);

void setup_wifi() {
  delay(10);
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    Serial.print(".");
    delay(500);
  }
}

void reconnect() {
  while (!client.connected()) {
    if (client.connect("ESP32_Scanner")) {
      // Connected
    } else {
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(9600);
  setup_wifi();
  client.setServer(mqtt_server, mqtt_port);
  
  // CRITICAL: Increase buffer size to handle full WiFi scan lists
  // Default is often 256 bytes, which is too small for 10+ networks.
  client.setBufferSize(2048); 

  pinMode(2, OUTPUT);
  Serial.println("Router Detector setup completed");
}

uint8_t led_level = 0;

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop();

  // 1. Scan Networks
  int n = WiFi.scanNetworks();  //might face some latency at here if have massive routers
  
  if (n > 0) {
    // 2. Build JSON
    String json = "{";
    for (int i = 0; i < n; ++i) {
      json += "\"" + WiFi.BSSIDstr(i) + "\": " + String(WiFi.RSSI(i));
      if (i < n - 1) json += ",";
    }
    json += "}";

    // 3. Publish to MQTT (to Router_record.py)
    // Converting String to char array for publication
    if (client.publish(topic, json.c_str())) {
      Serial.print("Published: ");
      Serial.print(n);
      Serial.println(" " + json);
    } else {
      Serial.println("Fail to publish (Check Buffer Size?)");
    }
  }

  // 4. Wait 2 seconds before next scan
  led_level = !led_level;
  digitalWrite(2, led_level);
  delay(1000); 
}
