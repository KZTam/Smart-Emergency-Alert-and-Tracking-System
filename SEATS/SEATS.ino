#include <WiFi.h>
#include <TinyGPS++.h>
#include <Arduino.h>
#include <time.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <Wire.h>
#include <map>
#include <vector>

#define LED 2
#define GPS_RX 16
#define GPS_TX 17
#define SOS_PB 15

#define GPS_BAUD 9600

//GPS serial instance
TinyGPSPlus gps;
HardwareSerial gpsSerial(2);
struct tm *tm_my;

//gyro
Adafruit_MPU6050 mpu;
bool mpu_flag;
sensors_event_t a, g, temp;

//Timer instance
TimerHandle_t gps_rx = NULL;
TimerHandle_t gryoscope_rx = NULL;
TimerHandle_t wifi_scan = NULL;

//wifi (mobile hotspot) and IoT using HiveMQ
const char* ssid = "Suddenspark";
const char* password = "password";
WiFiClient espClient;
PubSubClient client(espClient);
const char* mqtt_server = "broker.hivemq.com";
const char* topic = "seats/emergency/alert";
uint16_t mqtt_port = 1883;

//Student name (the one who wear it)
String NAME = "Victim #1";

//WiFi RSSI handler
#define WINDOW_SIZE 5 //for moving average filter
#define WIFI_SCAN_INTERVAL 5000
int16_t wifi_router = 0;
long wifi_router_prev = 0;

//other variables
long led_counter_prev = 0, led_counter;
uint8_t led_state;
long interval = 50;

char gpsData;


void LED_blink(uint8_t pin){
  led_state = !led_state;
  digitalWrite(LED, led_state);
}


void WiFi_Init(){
  WiFi.disconnect(true);
  WiFi.mode(WIFI_STA);

  Serial.print("Connecting to WiFi");

  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi Connected!");  
}


void mpu6050_init(){
  if(!mpu.begin()){
    Serial.println("Failed to find MPU6050 gyro");
    mpu_flag = false;
    return;
  }else{
    Serial.println("MPU6050 gyro found");
    mpu_flag = true;
  }

  mpu.setAccelerometerRange(MPU6050_RANGE_8_G);
  mpu.setGyroRange(MPU6050_RANGE_250_DEG);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
}


void reconnect(){
  while (!client.connected()) {
    Serial.print("Attempting MQTT connection...");
    if (client.connect("SEATS_ESP32_Device")) {
      Serial.println("connected");
    } else {
      Serial.print("failed, rc=");
      Serial.print(client.state());
      delay(5000);
    }
  }  
}


StaticJsonDocument<1024> doc;
//StaticJsonDocument<400> scanData;  //plan: nest this scanData.json inside the doc.json
JsonObject scanData = doc.createNestedObject("wifi rssi");

void sendEmergencySignal(){

  //real code
  doc["name"] = NAME;
  doc["lat"] = gps.location.lat();
  doc["lon"] = gps.location.lng();

  //test data (test location (S45): 1.554268939007129, 103.64816749336921)
  // doc["name"] = NAME;
  // doc["lat"] = 1.554268939007129;
  // doc["lon"] = 103.64816749336921;  

  char buffer[1024];
  serializeJson(doc, buffer);
  //Serial.println(buffer);

  if(client.publish(topic, buffer)){
    Serial.println("SOS signal positive!");
    digitalWrite(4, 1);
  }else{
    Serial.println("SOS signal negative");
    digitalWrite(4, 0);
  }
}

long lastScanCheck = 0;
bool isScanning = false;

void WiFi_Scan_RSSI(){
  if(!isScanning){
    WiFi.scanNetworks(true);
    lastScanCheck = millis();
    isScanning = true;
  }

  if(isScanning && (millis() - lastScanCheck > 5000)){
    wifi_router = WiFi.scanComplete();
    //Serial.println(wifi_router);
    if(wifi_router > 0){
      for(int16_t i = 0; i < wifi_router; i++){
        String bssid = WiFi.BSSIDstr(i);
        scanData[bssid] = (int8_t)WiFi.RSSI(i);
      }
      //char wifi_buffer[400];
      // serializeJson(scanData,wifi_buffer);  //bug (reason: timer stack size not enough, can try move this to void loop)
      // sprintf(wifi_buffer,"%c",scanData);
      // Serial.println(wifi_buffer);
    }
    WiFi.scanDelete();
    isScanning = false;
  }
}

//receive GPS data
void GPS_RxCallback(TimerHandle_t xTimer){
  while(gpsSerial.available() >0){
    gps.encode(gpsSerial.read());
  }
  if(gps.location.isUpdated()){
    //Serial.println("location updated");
  }
}


//receive Gryo data
void GRYOSCOPE_RxCallback(TimerHandle_t xTimer){
  mpu.getEvent(&a, &g, &temp);
}


void setup() {
  //COM
  Serial.begin(9600);
  gpsSerial.begin(GPS_BAUD, SERIAL_8N1, GPS_RX, GPS_TX);
  WiFi_Init();
  client.setServer(mqtt_server,mqtt_port);
  if(client.setBufferSize(16384)){ //bigger size for data transmission, will increase a bit process time
    Serial.println("mqtt client buffer size set");
  }else{
    Serial.println("mqtt client sizing error");
  }
  //BLE_Init();

  //sensor
  mpu6050_init();

  //Timer
  gps_rx = xTimerCreate(
    "gps_rx",
    1000 / portTICK_PERIOD_MS,
    pdTRUE,
    NULL,
    GPS_RxCallback
    );
  while(gps_rx == NULL){
    Serial.println("gps_rx timer create failed");
    LED_blink(LED);
    delay(200);
  }
  if(mpu_flag){
    gryoscope_rx = xTimerCreate(
      "gryoscope_rx",
      200 / portTICK_PERIOD_MS,
      pdTRUE,
      NULL,
      GRYOSCOPE_RxCallback
    );
    while(gryoscope_rx == NULL){
      Serial.println("gryoscope_rx timer create failed");
      LED_blink(LED);
      delay(200);    
    }
  }


  xTimerStart(gps_rx, 0);
  if(mpu_flag) xTimerStart(gryoscope_rx, 0);
  //xTimerStart(wifi_scan, 0);

  //GPIO
  pinMode(LED, OUTPUT);
  pinMode(4, OUTPUT);
  pinMode(SOS_PB, INPUT);
  //attachInterrupt(SOS_PB, SOS_PB_Pressed, FALLING);
  digitalWrite(LED,0);
  digitalWrite(4, 0);
  led_state = 0;

  Serial.println("SEATS OK");
}

bool SOS_PB_IDLE = pdTRUE;
bool gyro_activation_idle = true;
bool activated_directly = true;

void loop() {
  if(!client.connected())
    reconnect();

  client.loop();

  if(!digitalRead(SOS_PB) && SOS_PB_IDLE){  //activated by button
    sendEmergencySignal();  //send SOS data to HiveMQ cloud via MQTT
    SOS_PB_IDLE = pdFALSE;
  }else if(digitalRead(SOS_PB) && SOS_PB_IDLE == pdFALSE){
    SOS_PB_IDLE = pdTRUE;
  }

  if((a.acceleration.y < 7.5) && (a.acceleration.z >3.8) && gyro_activation_idle){  //activated by sudden acceleration (falling), not yet tune
    sendEmergencySignal();  //send SOS data to HiveMQ cloud via MQTT
    gyro_activation_idle = false;
  }else if((a.acceleration.y > 8.5) && (a.acceleration.z < 1.5) && gyro_activation_idle == false){  //acceleration lesser, removing debounce
    gyro_activation_idle = true;
  }

  WiFi_Scan_RSSI();

  if(millis() - led_counter_prev > interval){
    LED_blink(LED);
    led_counter_prev = millis();
  }
}
