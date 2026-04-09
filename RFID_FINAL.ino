#include <WiFi.h>
#include <Wire.h>
#include <Adafruit_PN532.h>
#include <HTTPClient.h>

// WiFi credentials
const char* ssid = "turtlebots";
const char* password = "turtlebots";

// Your PC IP (same network)
const char* serverName = "http://192.168.8.188:5002/rfid";

// PN532 I2C
#define SDA_PIN 21
#define SCL_PIN 22

Adafruit_PN532 nfc(SDA_PIN, SCL_PIN);

void setup() {
  Serial.begin(115200);

  Wire.begin(SDA_PIN, SCL_PIN);
  nfc.begin();

  uint32_t versiondata = nfc.getFirmwareVersion();
  if (!versiondata) {
    Serial.println("PN532 not found");
    while (1);
  }

  nfc.SAMConfig();

  // Connect WiFi
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nConnected!");
}

void loop() {
  uint8_t uid[7];
  uint8_t uidLength;

  if (nfc.readPassiveTargetID(PN532_MIFARE_ISO14443A, uid, &uidLength)) {
    String uidString = "";

    for (int i = 0; i < uidLength; i++) {
      uidString += String(uid[i], HEX);
    }

    Serial.println("Card UID: " + uidString);

    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;

      String url = String(serverName) + "?uid=" + uidString;
      http.begin(url);

      int httpResponseCode = http.GET();

      if (httpResponseCode > 0) {
        Serial.println("Sent to server");
      } else {
        Serial.println("Error sending");
      }

      http.end();
    }

    delay(2000); // prevent spam
  }
}
