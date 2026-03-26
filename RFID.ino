#include <WiFi.h>
#include <Wire.h>
#include <Adafruit_PN532.h>
#include <HTTPClient.h>

// ---------------- WIFI ----------------
const char* ssid = "turtlebots";
const char* password = "turtlebots";

// 👉 PUT YOUR PYTHON PC IP HERE
const char* serverIP = "192.168.8.154";  
const int serverPort = 5001;

// ---------------- PN532 ----------------
#define SDA_PIN 8
#define SCL_PIN 9

Adafruit_PN532 nfc(SDA_PIN, SCL_PIN);

// ---------------- SETUP ----------------
void setup() {
  Serial.begin(115200);

  Wire.begin(SDA_PIN, SCL_PIN);

  // WiFi connect
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nConnected!");
  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());

  // NFC init
  nfc.begin();

  uint32_t versiondata = nfc.getFirmwareVersion();
  if (!versiondata) {
    Serial.println("Didn't find PN532");
    while (1);
  }

  nfc.SAMConfig();
  Serial.println("PN532 ready (I2C)");
}

// ---------------- LOOP ----------------
void loop() {
  uint8_t uid[7];
  uint8_t uidLength;

  if (nfc.readPassiveTargetID(PN532_MIFARE_ISO14443A, uid, &uidLength)) {

    String tagID = "";

    for (uint8_t i = 0; i < uidLength; i++) {
      tagID += String(uid[i], HEX);
    }

    tagID.toUpperCase();

    Serial.println("TAG: " + tagID);

    // Send to Python server
    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;

      String url = "http://" + String(serverIP) + ":" + String(serverPort) + "/rfid?tag=" + tagID;

      http.begin(url);
      int httpResponseCode = http.GET();

      Serial.print("HTTP Response: ");
      Serial.println(httpResponseCode);

      http.end();
    }

    delay(1500);
  }
}
