/*
 * AgriSmart AI - ESP32 Soil Moisture & Temperature IoT Node
 * ---------------------------------------------------------
 * Hardware:
 *   - ESP32 DevKit v1 (or compatible ESP32 board)
 *   - Capacitive Soil Moisture Sensor v1.2 connected to GPIO 34 (ADC1_CH6)
 *   - DHT22 Temperature & Humidity Sensor connected to GPIO 4
 *
 * Libraries Required (Arduino Library Manager):
 *   - DHT sensor library by Adafruit
 *   - WiFi & HTTPClient (included in ESP32 Arduino Core)
 *
 * Note: AgriSmart AI uses sensor telemetry to generate irrigation
 * recommendations only — it does not trigger automatic valve control.
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>

// -------- Wi-Fi & Backend Configuration --------
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// Replace with your computer's LAN IP or deployed Flask backend URL
const char* SERVER_URL = "http://192.168.1.100:5000/api/sensor-data";
const char* DEVICE_API_KEY = ""; // Optional: match IOT_DEVICE_API_KEY in .env

// -------- Farmer & Crop Metadata --------
const char* FARMER_ID = "demo_farmer";
const char* CROP_NAME = "Tomato";

// -------- Sensor Pins & Calibration --------
#define SOIL_PIN 34
#define DHT_PIN 4
#define DHT_TYPE DHT22

// Calibrate these ADC values for your capacitive sensor (12-bit ADC: 0-4095)
const int AIR_VALUE = 3200;   // Dry air reading (0% moisture)
const int WATER_VALUE = 1350; // Submerged in water (100% moisture)

const unsigned long POST_INTERVAL_MS = 60000; // Send every 60 seconds
unsigned long lastPostTime = 0;

DHT dht(DHT_PIN, DHT_TYPE);

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;
  Serial.print("Connecting to WiFi: ");
  Serial.println(WIFI_SSID);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("Connected! IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("WiFi connection timed out. Will retry next cycle.");
  }
}

float readSoilMoisturePercent() {
  long sum = 0;
  const int samples = 10;
  for (int i = 0; i < samples; i++) {
    sum += analogRead(SOIL_PIN);
    delay(20);
  }
  int raw = sum / samples;
  float pct = map(raw, AIR_VALUE, WATER_VALUE, 0, 100);
  if (pct < 0) pct = 0;
  if (pct > 100) pct = 100;
  return pct;
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  dht.begin();
  connectWiFi();
}

void loop() {
  if (millis() - lastPostTime < POST_INTERVAL_MS && lastPostTime != 0) {
    delay(200);
    return;
  }
  lastPostTime = millis();

  connectWiFi();
  if (WiFi.status() != WL_CONNECTED) return;

  float moisture = readSoilMoisturePercent();
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  if (isnan(temperature) || isnan(humidity)) {
    Serial.println("DHT22 read failed; using fallback default values.");
    temperature = 28.0;
    humidity = 60.0;
  }

  HTTPClient http;
  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");
  if (strlen(DEVICE_API_KEY) > 0) {
    http.addHeader("X-Device-Key", DEVICE_API_KEY);
  }

  String payload = "{";
  payload += "\"farmer_id\":\"" + String(FARMER_ID) + "\",";
  payload += "\"crop\":\"" + String(CROP_NAME) + "\",";
  payload += "\"soil_moisture\":" + String(moisture, 1) + ",";
  payload += "\"temperature\":" + String(temperature, 1) + ",";
  payload += "\"humidity\":" + String(humidity, 1) + ",";
  payload += "\"source\":\"esp32_iot\",";
  payload += "\"is_demo\":false";
  payload += "}";

  Serial.println("POST " + String(SERVER_URL));
  Serial.println(payload);

  int statusCode = http.POST(payload);
  String response = http.getString();
  Serial.print("HTTP Status: ");
  Serial.println(statusCode);
  Serial.println(response);
  http.end();
}
