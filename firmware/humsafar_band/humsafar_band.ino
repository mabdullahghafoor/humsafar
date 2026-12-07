// Humsafar band firmware v0.3 (ESP32 + MAX30100 + DS18B20 + vibration sensor)
// Based on the seller's sensor code. Adds Bluetooth (BLE).
//
// v0.2 change (25 Nov 2026): heart rate and SpO2 are reported as 0 ("no reading")
// unless the MAX30100 has detected a real heartbeat in the last BEAT_TIMEOUT_MS.
// This stops reflections from a desk or clothing from sending false vitals.
// The 9-byte packet format is unchanged (version byte stays 1).
//
// v0.3 change (7 Dec 2026): if the MAX30100 is not detected at start-up (for example a
// loose wire), the band no longer stops. Bluetooth still starts, heart rate and SpO2 are
// reported as 0, and the band tries to start the sensor again every 5 seconds.
//
// Libraries (Arduino IDE > Library Manager): "MAX30100lib" (OXullo Intersecting),
// "OneWire", "DallasTemperature". Board: "ESP32 Dev Module".
//
// BLE:
//  - Device name: "Humsafar Band"
//  - Standard Heart Rate service 0x180D, characteristic 0x2A37 (notify)
//  - Humsafar service 7d1c0001-5a2e-4f3b-9b6a-4f5d9a1c0b01
//      characteristic 7d1c0002-... (read + notify), 9 bytes, little-endian:
//        byte 0      : version (1)
//        byte 1      : heart rate bpm (0 = no reading)
//        byte 2      : SpO2 percent (0 = no reading)
//        bytes 3-4   : temperature in C x 100, int16 (0x7FFF = sensor error)
//        bytes 5-8   : step count, uint32

#include <Wire.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include "MAX30100_PulseOximeter.h"
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>

const int DS18B20_PIN = 4;
const int VIBRATION_PIN = 27;

const unsigned long STEP_DEBOUNCE_MS = 300;
const unsigned long SEND_INTERVAL_MS = 1000;
const unsigned long TEMP_INTERVAL_MS = 1000;
const unsigned long TEMP_CONVERSION_MS = 750;
const unsigned long BEAT_TIMEOUT_MS = 5000;  // no beat for this long = finger is off
const unsigned long POX_RETRY_MS = 5000;     // v0.3: how often to retry a missing sensor

#define HR_SERVICE_UUID        "180D"
#define HR_MEASUREMENT_UUID    "2A37"
#define BAND_SERVICE_UUID      "7d1c0001-5a2e-4f3b-9b6a-4f5d9a1c0b01"
#define BAND_DATA_UUID         "7d1c0002-5a2e-4f3b-9b6a-4f5d9a1c0b01"

OneWire oneWire(DS18B20_PIN);
DallasTemperature tempSensor(&oneWire);
PulseOximeter pox;

volatile unsigned long stepCount = 0;
volatile unsigned long lastStepTime = 0;

unsigned long lastSendTime = 0;
unsigned long lastTempRequestTime = 0;
unsigned long tempReadyTime = 0;
float temperatureC = DEVICE_DISCONNECTED_C;
bool tempConversionPending = false;

unsigned long lastBeatTime = 0;  // millis() of the last detected heartbeat
bool beatSeen = false;           // true once at least one beat was detected
bool poxReady = false;           // v0.3: true once the MAX30100 has started
unsigned long lastPoxTry = 0;

BLEServer *bleServer = nullptr;
BLECharacteristic *hrChar = nullptr;
BLECharacteristic *bandChar = nullptr;
bool bleConnected = false;

class ServerCallbacks : public BLEServerCallbacks {
  void onConnect(BLEServer *server) { bleConnected = true; }
  void onDisconnect(BLEServer *server) {
    bleConnected = false;
    BLEDevice::startAdvertising();  // let the phone find us again
  }
};

void IRAM_ATTR onVibration() {
  unsigned long now = millis();
  if (now - lastStepTime >= STEP_DEBOUNCE_MS) {
    stepCount++;
    lastStepTime = now;
  }
}

// Called by the MAX30100 library (from pox.update()) each time it detects a heartbeat.
void onBeatDetected() {
  lastBeatTime = millis();
  beatSeen = true;
}

void setupBle() {
  BLEDevice::init("Humsafar Band");
  bleServer = BLEDevice::createServer();
  bleServer->setCallbacks(new ServerCallbacks());

  BLEService *hrService = bleServer->createService(HR_SERVICE_UUID);
  hrChar = hrService->createCharacteristic(HR_MEASUREMENT_UUID,
                                           BLECharacteristic::PROPERTY_NOTIFY);
  hrChar->addDescriptor(new BLE2902());
  hrService->start();

  BLEService *bandService = bleServer->createService(BAND_SERVICE_UUID);
  bandChar = bandService->createCharacteristic(
      BAND_DATA_UUID,
      BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  bandChar->addDescriptor(new BLE2902());
  bandService->start();

  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(BAND_SERVICE_UUID);
  adv->setScanResponse(true);
  BLEDevice::startAdvertising();
  Serial.println("Bluetooth ready. Name: Humsafar Band");
}

void setup() {
  Serial.begin(115200);
  delay(500);

  Wire.begin(21, 22);
  tempSensor.begin();
  tempSensor.setWaitForConversion(false);

  pinMode(VIBRATION_PIN, INPUT);
  attachInterrupt(digitalPinToInterrupt(VIBRATION_PIN), onVibration, RISING);

  Serial.println("Starting MAX30100...");
  poxReady = pox.begin();
  lastPoxTry = millis();
  if (poxReady) {
    pox.setOnBeatDetectedCallback(onBeatDetected);
  } else {
    Serial.println("MAX30100 not detected. Check power, SDA, and SCL. Will retry.");
  }

  tempSensor.requestTemperatures();
  tempConversionPending = true;
  lastTempRequestTime = millis();
  tempReadyTime = lastTempRequestTime + TEMP_CONVERSION_MS;

  setupBle();
  Serial.println("Place your finger on the MAX30100.");
  Serial.println("Steps | Temperature (C) | HR (bpm) | SpO2 (%)");
}

void loop() {
  unsigned long now = millis();

  if (poxReady) {
    pox.update();  // must run very often
  } else if (now - lastPoxTry >= POX_RETRY_MS) {
    lastPoxTry = now;
    poxReady = pox.begin();
    if (poxReady) {
      pox.setOnBeatDetectedCallback(onBeatDetected);
      Serial.println("MAX30100 started.");
    }
  }

  if (tempConversionPending && (long)(now - tempReadyTime) >= 0) {
    temperatureC = tempSensor.getTempCByIndex(0);
    tempConversionPending = false;
  }
  if (!tempConversionPending && now - lastTempRequestTime >= TEMP_INTERVAL_MS) {
    tempSensor.requestTemperatures();
    tempConversionPending = true;
    lastTempRequestTime = now;
    tempReadyTime = now + TEMP_CONVERSION_MS;
  }

  if (now - lastSendTime >= SEND_INTERVAL_MS) {
    lastSendTime = now;

    noInterrupts();
    unsigned long steps = stepCount;
    interrupts();

    // A reading counts only if a real heartbeat was seen in the last BEAT_TIMEOUT_MS.
    bool fingerOn = poxReady && beatSeen && (now - lastBeatTime < BEAT_TIMEOUT_MS);

    float hrF = poxReady ? pox.getHeartRate() : 0;
    float spo2F = poxReady ? pox.getSpO2() : 0;
    uint8_t hr = (fingerOn && hrF > 20 && hrF < 250) ? (uint8_t)(hrF + 0.5f) : 0;
    uint8_t spo2 = (fingerOn && spo2F > 0 && spo2F <= 100) ? (uint8_t)(spo2F + 0.5f) : 0;
    int16_t temp100 = (temperatureC == DEVICE_DISCONNECTED_C)
                          ? (int16_t)0x7FFF
                          : (int16_t)(temperatureC * 100.0f);

    Serial.print(steps);
    Serial.print(" | ");
    if (temp100 == 0x7FFF) Serial.print("Sensor error");
    else Serial.print(temperatureC, 1);
    Serial.print(" | ");
    Serial.print(hr);
    Serial.print(" | ");
    Serial.print(spo2);
    Serial.print(" | finger=");
    Serial.println(fingerOn ? "yes" : "no");

    uint8_t packet[9];
    packet[0] = 1;
    packet[1] = hr;
    packet[2] = spo2;
    packet[3] = (uint8_t)(temp100 & 0xFF);
    packet[4] = (uint8_t)((temp100 >> 8) & 0xFF);
    packet[5] = (uint8_t)(steps & 0xFF);
    packet[6] = (uint8_t)((steps >> 8) & 0xFF);
    packet[7] = (uint8_t)((steps >> 16) & 0xFF);
    packet[8] = (uint8_t)((steps >> 24) & 0xFF);

    bandChar->setValue(packet, sizeof(packet));
    if (bleConnected) {
      bandChar->notify();
      if (hr > 0) {
        uint8_t hrPacket[2] = {0x00, hr};  // flags: 8-bit heart rate
        hrChar->setValue(hrPacket, sizeof(hrPacket));
        hrChar->notify();
      }
    }
  }
}
