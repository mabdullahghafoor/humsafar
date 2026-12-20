// Humsafar band firmware v0.8 (ESP32 + MAX30100 + DS18B20 + vibration sensor)
// Based on the seller's sensor code. Adds Bluetooth (BLE).
//
// v0.8 change (20 Dec 2026): SMOOTHING, after Sarim's reference check against a blood pressure machine (v0.7: average gap
// about 6 bpm at rest, but single spikes up to 204 bpm, 3 to 7 percent of the lines, and the first seconds were the least accurate).
// 1. The start setting is 27.1 mA (as in the merged v0.7).
// 2. Heart rate outside 40 to 180 bpm and SpO2 below 80 percent are not used.
// 3. The value sent is the median of the last 5 valid values, and only after 3 values exist.
// 4. After a finger is detected, nothing is sent for the first 8 seconds.
// 5. No valid value for 5 seconds starts the history again. The packet format is unchanged (0 = no reading).
// The serial line now ends with rawHR= (the library value before smoothing), for checking. Not compiled by Claude.
//
// v0.7 change (20 Dec 2026): FIX for "finger=no, heart rate 0" (found with Sarim's raw tests).
// The MAX30100 library has a known weakness: the sensor FIFO holds only 16 samples (about 160 ms). If the program is busy for
// longer (Bluetooth start-up took longer than that in v0.5 and v0.6), the FIFO fills, the sensor drops new samples, and the
// library then thinks there is nothing to read, forever. The readings freeze and no heartbeat is ever found.
// Changes: 1. Bluetooth starts BEFORE the sensor. 2. The FIFO is emptied when the sensor starts. 3. A stall guard checks
// the sensor's overflow counter every 200 ms and empties the FIFO if samples were lost ("FIFO emptied" is printed).
// Everything else is as in v0.6 (I2C 100 kHz, I2C scan at start-up, serial commands c, s, t, p).
// Not compiled by Claude: Sarim compiles it with board package 3.3.12.
//
// v0.6 change (18 Dec 2026): TEST BUILD to find why the band crashes with a finger on the sensor.
// Two crashes (16 Dec) were inside the ESP32 I2C driver. The MAX30100 library sets the I2C speed to
// 400 kHz when it starts, and many cheap MAX30100 boards have weak pull-ups. Changes:
//  1. After the sensor starts, the I2C speed is set to 100 kHz (slower, safer) and an I2C time-out of 100 ms is set.
//  2. At start-up an I2C scan prints every device found. The MAX30100 should show as 0x57, and its part ID should be 0x11.
//  3. Serial Monitor (115200) commands (type the letter, then Enter):
//       c = next sensor light strength (as in v0.5)
//       s = switch I2C speed between 100 kHz and 400 kHz (test A/B)
//       t = temperature sensor on or off (test A/B, takes it out of the picture)
//       p = print the I2C scan again
// The 9-byte Bluetooth packet is unchanged. Not compiled by Claude: Sarim compiles it with core 3.3.12.
//
// v0.2 change (25 Nov 2026): heart rate and SpO2 are reported as 0 ("no reading")
// unless the MAX30100 has detected a real heartbeat in the last BEAT_TIMEOUT_MS.
// This stops reflections from a desk or clothing from sending false vitals.
// The 9-byte packet format is unchanged (version byte stays 1).
//
// v0.5 change (10 Dec 2026): the sensor light strength can be changed while the band runs, so one
// flash is enough to find the right setting. Open Serial Monitor (115200) and type the letter c
// (then Enter) to move to the next setting: 7.6 mA, 11 mA, 20.8 mA, 27.1 mA, 50 mA, then back to 7.6 mA.
// The band starts at 7.6 mA. Each change is printed.
// Tested on the band on 10 Dec 2026 (Sarim, ESP32 core 3.3.12): it runs, Bluetooth works and the light strength changes,
// but heart rate and SpO2 still read 0 at every strength (sensor or soldering suspected).
//
// v0.4 change (9 Dec 2026): the MAX30100 infra-red LED current is set to 7.6 mA. The library
// default (50 mA) can saturate the sensor on a fingertip or wrist, so no heartbeat is ever
// found and heart rate and SpO2 stay 0. Serial Monitor (115200) now prints the firmware version.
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

// v0.5: the settings that the letter c steps through (the library default is 50 mA).
const LEDCurrent IR_CURRENTS[] = {MAX30100_LED_CURR_7_6MA, MAX30100_LED_CURR_11MA, MAX30100_LED_CURR_20_8MA,
                                  MAX30100_LED_CURR_27_1MA, MAX30100_LED_CURR_50MA};
const char *IR_CURRENT_NAMES[] = {"7.6 mA", "11 mA", "20.8 mA", "27.1 mA", "50 mA"};
const int IR_CURRENT_COUNT = 5;
int irCurrentIndex = 3;

// v0.6: test switches
uint32_t i2cSpeedHz = 100000;  // the library sets 400000 when it starts; we lower it afterwards
bool tempEnabled = true;

// v0.6: prints every I2C device and the MAX30100 part ID (should be 0x11)
void scanI2c() {
  Serial.println("I2C scan:");
  int found = 0;
  for (uint8_t addr = 1; addr < 127; addr++) {
    Wire.beginTransmission(addr);
    uint8_t err = Wire.endTransmission();
    if (err == 0) {
      Serial.print("  found device at 0x");
      Serial.println(addr, HEX);
      found++;
    }
  }
  if (found == 0) Serial.println("  no I2C device found (check wiring and power)");
  Wire.beginTransmission(0x57);
  Wire.write(0xFF);  // MAX30100 part ID register
  if (Wire.endTransmission(false) == 0 && Wire.requestFrom((uint8_t)0x57, (uint8_t)1) == 1) {
    Serial.print("  MAX30100 part ID: 0x");
    Serial.println(Wire.read(), HEX);
  } else {
    Serial.println("  could not read the MAX30100 part ID");
  }
}

// v0.7: stall guard. The MAX30100 holds only 16 samples (about 160 ms). If the program does not read them in time
// (for example while Bluetooth starts), the sensor FIFO is full and the sensor drops new samples. The library then
// computes "0 samples to read" forever, so the readings freeze, heart rate stays 0 and finger=no.
// This code watches the sensor's overflow counter and empties the FIFO when it is not zero.
const uint8_t MAX30100_ADDR = 0x57;
const uint8_t REG_FIFO_WRITE_POINTER = 0x02;
const uint8_t REG_FIFO_OVERFLOW_COUNTER = 0x03;
const uint8_t REG_FIFO_READ_POINTER = 0x04;
const unsigned long FIFO_CHECK_MS = 200;
unsigned long lastFifoCheck = 0;
unsigned long fifoResets = 0;

uint8_t maxRead(uint8_t reg) {
  Wire.beginTransmission(MAX30100_ADDR);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom((int)MAX30100_ADDR, 1);
  return Wire.read();
}

void maxWrite(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(MAX30100_ADDR);
  Wire.write(reg);
  Wire.write(value);
  Wire.endTransmission();
}

void resetSensorFifo() {
  maxWrite(REG_FIFO_WRITE_POINTER, 0);
  maxWrite(REG_FIFO_OVERFLOW_COUNTER, 0);
  maxWrite(REG_FIFO_READ_POINTER, 0);
}

// Call this often from loop(). Empties the FIFO if the sensor reports lost samples.
void fifoStallGuard(unsigned long now) {
  if (!poxReady || now - lastFifoCheck < FIFO_CHECK_MS) return;
  lastFifoCheck = now;
  if ((maxRead(REG_FIFO_OVERFLOW_COUNTER) & 0x0F) != 0) {
    resetSensorFifo();
    fifoResets++;
    Serial.println("FIFO was full (samples lost). FIFO emptied.");
  }
}

// v0.8: smoothing of heart rate and SpO2 (median of the last 5 valid values).
// A single wrong value (a spike) can no longer be the median, so spikes are not sent.
const unsigned long HR_WARMUP_MS = 8000;     // after the finger is detected, nothing is sent for 8 s (the first seconds were the least accurate)
const unsigned long FILTER_STALE_MS = 5000;  // no valid value for 5 s = start the history again
const int FILTER_N = 5;                      // history size
const int FILTER_MIN = 3;                    // values needed before a reading is sent
const float HR_MIN = 40, HR_MAX = 180;       // heart rates outside this range are not used
const float SPO2_MIN = 80;                   // SpO2 below this is not used
uint8_t hrHist[FILTER_N], spo2Hist[FILTER_N];
int hrCount = 0, hrPos = 0, spo2Count = 0, spo2Pos = 0;
unsigned long lastHrPush = 0, lastSpo2Push = 0, fingerSince = 0;
bool fingerWas = false;

void pushValue(uint8_t *buf, int &pos, int &count, uint8_t value) {
  buf[pos] = value;
  pos = (pos + 1) % FILTER_N;
  if (count < FILTER_N) count++;
}

uint8_t medianOf(const uint8_t *buf, int n) {
  uint8_t tmp[FILTER_N];
  for (int i = 0; i < n; i++) tmp[i] = buf[i];
  for (int i = 1; i < n; i++) {  // simple sort, n is at most 5
    uint8_t v = tmp[i];
    int j = i - 1;
    while (j >= 0 && tmp[j] > v) { tmp[j + 1] = tmp[j]; j--; }
    tmp[j + 1] = v;
  }
  return tmp[n / 2];
}

// Starts the MAX30100. Returns true when it is ready.
bool startPox() {
  if (!pox.begin()) return false;
  Wire.setClock(i2cSpeedHz);  // v0.6: undo the library's 400 kHz
  Wire.setTimeOut(100);       // v0.6: do not wait forever on a stuck I2C bus
  pox.setIRLedCurrent(IR_CURRENTS[irCurrentIndex]);  // lower than the 50 mA default, which can saturate the sensor
  pox.setOnBeatDetectedCallback(onBeatDetected);
  resetSensorFifo();  // v0.7: start with an empty FIFO (the sensor keeps its old FIFO through an ESP32 reset)
  return true;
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
  Serial.println("Humsafar band firmware v0.8 (FIFO stall guard + smoothing)");

  Wire.begin(21, 22);
  Wire.setClock(i2cSpeedHz);
  Wire.setTimeOut(100);
  scanI2c();
  tempSensor.begin();
  tempSensor.setWaitForConversion(false);

  pinMode(VIBRATION_PIN, INPUT);
  attachInterrupt(digitalPinToInterrupt(VIBRATION_PIN), onVibration, RISING);

  setupBle();  // v0.7: Bluetooth first (it takes a few hundred ms); the sensor starts after it so its FIFO cannot fill up meanwhile

  Serial.println("Starting MAX30100...");
  poxReady = startPox();
  lastPoxTry = millis();
  if (!poxReady) {
    Serial.println("MAX30100 not detected. Check power, SDA, and SCL. Will retry.");
  }

  tempSensor.requestTemperatures();
  tempConversionPending = true;
  lastTempRequestTime = millis();
  tempReadyTime = lastTempRequestTime + TEMP_CONVERSION_MS;

  Serial.print("Sensor light strength: ");
  Serial.println(IR_CURRENT_NAMES[irCurrentIndex]);
  Serial.println("Place your finger on the MAX30100. Commands: c = light strength, s = I2C speed, t = temperature on/off, p = I2C scan.");
  Serial.println("Steps | Temperature (C) | HR (bpm) | SpO2 (%)");
}

void loop() {
  unsigned long now = millis();

  // v0.5: type c in Serial Monitor to try the next sensor light strength.
  while (Serial.available() > 0) {
    char ch = (char)Serial.read();
    if (ch == 'c' || ch == 'C') {
      irCurrentIndex = (irCurrentIndex + 1) % IR_CURRENT_COUNT;
      if (poxReady) pox.setIRLedCurrent(IR_CURRENTS[irCurrentIndex]);
      Serial.print("Sensor light strength now: ");
      Serial.println(IR_CURRENT_NAMES[irCurrentIndex]);
    } else if (ch == 's' || ch == 'S') {
      i2cSpeedHz = (i2cSpeedHz == 100000) ? 400000 : 100000;
      Wire.setClock(i2cSpeedHz);
      Serial.print("I2C speed now: ");
      Serial.print(i2cSpeedHz / 1000);
      Serial.println(" kHz");
    } else if (ch == 't' || ch == 'T') {
      tempEnabled = !tempEnabled;
      Serial.print("Temperature sensor: ");
      Serial.println(tempEnabled ? "ON" : "OFF");
    } else if (ch == 'p' || ch == 'P') {
      scanI2c();
    }
  }

  if (poxReady) {
    pox.update();  // must run very often
  } else if (now - lastPoxTry >= POX_RETRY_MS) {
    lastPoxTry = now;
    poxReady = startPox();
    if (poxReady) {
      Serial.println("MAX30100 started.");
    }
  }
  fifoStallGuard(now);  // v0.7: empty the sensor FIFO if samples were lost

  if (!tempEnabled) {
    temperatureC = DEVICE_DISCONNECTED_C;  // reported as sensor error while it is switched off
    tempConversionPending = false;
  }
  if (tempEnabled && tempConversionPending && (long)(now - tempReadyTime) >= 0) {
    temperatureC = tempSensor.getTempCByIndex(0);
    tempConversionPending = false;
  }
  if (tempEnabled && !tempConversionPending && now - lastTempRequestTime >= TEMP_INTERVAL_MS) {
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

    // v0.8: smoothing. A new finger starts a new history; the values are only sent after HR_WARMUP_MS.
    if (fingerOn && !fingerWas) fingerSince = now;
    if (!fingerOn) {
      hrCount = 0; hrPos = 0; spo2Count = 0; spo2Pos = 0;
    }
    fingerWas = fingerOn;

    float hrF = poxReady ? pox.getHeartRate() : 0;
    float spo2F = poxReady ? pox.getSpO2() : 0;
    // Values outside the possible range are dropped (they were the spikes, for example 150 to 204 at rest).
    uint8_t hrRaw = (fingerOn && hrF >= HR_MIN && hrF <= HR_MAX) ? (uint8_t)(hrF + 0.5f) : 0;
    uint8_t spo2Raw = (fingerOn && spo2F >= SPO2_MIN && spo2F <= 100) ? (uint8_t)(spo2F + 0.5f) : 0;
    if (hrRaw > 0) { pushValue(hrHist, hrPos, hrCount, hrRaw); lastHrPush = now; }
    if (spo2Raw > 0) { pushValue(spo2Hist, spo2Pos, spo2Count, spo2Raw); lastSpo2Push = now; }
    if (hrCount > 0 && now - lastHrPush > FILTER_STALE_MS) { hrCount = 0; hrPos = 0; }
    if (spo2Count > 0 && now - lastSpo2Push > FILTER_STALE_MS) { spo2Count = 0; spo2Pos = 0; }

    bool warm = fingerOn && (now - fingerSince >= HR_WARMUP_MS);
    uint8_t hr = (warm && hrCount >= FILTER_MIN) ? medianOf(hrHist, hrCount) : 0;
    uint8_t spo2 = (warm && spo2Count >= FILTER_MIN) ? medianOf(spo2Hist, spo2Count) : 0;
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
    Serial.print(fingerOn ? "yes" : "no");
    Serial.print(" | fifoResets=");
    Serial.print(fifoResets);
    Serial.print(" | rawHR=");
    Serial.println((int)hrF);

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
