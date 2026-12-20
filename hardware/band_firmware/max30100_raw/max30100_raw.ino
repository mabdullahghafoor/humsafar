// Humsafar MAX30100 raw-value test, version 3 (20 Dec 2026). No Bluetooth, no DS18B20.
// v3 changes:
//  - The chip temperature is OFF by default. In version 2 it was read once per second and it disturbed one sample each second
//    (the bad "min" value). Type t to switch it on or off.
//  - New command r: records 15 seconds of samples (1500 samples, about 100 per second) in memory, then prints them all as
//    lines "ir,red". Hold your finger steady on the sensor BEFORE you type r and keep it still until "DATA END" appears.
//    Copy ALL lines from "DATA START" to "DATA END" into a text file and send it. Claude analyses it for a heartbeat.
// Commands (type the letter, then Enter): c = next light strength (7.6, 11, 20.8, 27.1, 50 mA), r = record, t = chip temperature on/off.
// Library: "MAX30100lib" (OXullo Intersecting). Board: "ESP32 Dev Module", package 3.3.12.
// Not compiled by Claude: Sarim compiles it.

#include <Wire.h>
#include "MAX30100.h"

MAX30100 sensor;

const LEDCurrent CURRENTS[] = {MAX30100_LED_CURR_7_6MA, MAX30100_LED_CURR_11MA, MAX30100_LED_CURR_20_8MA,
                               MAX30100_LED_CURR_27_1MA, MAX30100_LED_CURR_50MA};
const char *CURRENT_NAMES[] = {"7.6 mA", "11 mA", "20.8 mA", "27.1 mA", "50 mA"};
int currentIndex = 2;  // start at 20.8 mA

const int N = 1500;
uint16_t irBuf[N];
uint16_t redBuf[N];
int recorded = 0;
bool recording = false;

bool tempOn = false;
uint16_t lastIr = 0, lastRed = 0;
uint16_t samplesThisSecond = 0;
unsigned long lastPrint = 0;
unsigned long lastWindow = 0;

void applyCurrent() {
  sensor.setLedsCurrent(CURRENTS[currentIndex], CURRENTS[currentIndex]);
  Serial.print("LED current (IR and red): ");
  Serial.println(CURRENT_NAMES[currentIndex]);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("Humsafar MAX30100 raw test v3");
  Wire.begin(21, 22);
  bool ok = sensor.begin();
  Serial.print("sensor.begin() = ");
  Serial.println(ok ? "true (part ID found)" : "FALSE (sensor not answering)");
  sensor.setMode(MAX30100_MODE_SPO2_HR);
  sensor.resetFifo();
  Wire.setClock(100000);
  Wire.setTimeOut(100);
  applyCurrent();
  Serial.println("Commands: c = light strength, r = record 15 s, t = chip temperature on/off");
}

void dumpRecording() {
  Serial.println("DATA START");
  Serial.println("ir,red");
  for (int i = 0; i < recorded; i++) {
    Serial.print(irBuf[i]);
    Serial.print(",");
    Serial.println(redBuf[i]);
  }
  Serial.print("DATA END, samples: ");
  Serial.println(recorded);
}

void loop() {
  unsigned long now = millis();

  while (Serial.available() > 0) {
    char ch = (char)Serial.read();
    if (ch == 'c' || ch == 'C') {
      currentIndex = (currentIndex + 1) % 5;
      applyCurrent();
    } else if (ch == 'r' || ch == 'R') {
      recorded = 0;
      recording = true;
      Serial.println("Recording 15 seconds. Keep your finger still...");
    } else if (ch == 't' || ch == 'T') {
      tempOn = !tempOn;
      if (tempOn) sensor.startTemperatureSampling();
      Serial.print("Chip temperature: ");
      Serial.println(tempOn ? "ON" : "OFF");
    }
  }

  sensor.update();
  uint16_t ir, red;
  while (sensor.getRawValues(&ir, &red)) {
    lastIr = ir;
    lastRed = red;
    samplesThisSecond++;
    if (recording && recorded < N) {
      irBuf[recorded] = ir;
      redBuf[recorded] = red;
      recorded++;
    }
  }

  if (recording) {
    if (recorded >= N) {
      recording = false;
      dumpRecording();
    }
    return;  // while recording: no printing, so no samples are lost
  }

  if (now - lastPrint >= 100) {
    lastPrint = now;
    Serial.print(lastIr);
    Serial.print(", ");
    Serial.println(lastRed);
  }
  if (now - lastWindow >= 1000) {
    lastWindow = now;
    Serial.print("samples this second: ");
    Serial.print(samplesThisSecond);
    if (tempOn && sensor.isTemperatureReady()) {
      Serial.print("  | chip temperature: ");
      Serial.print(sensor.retrieveTemperature(), 1);
      Serial.print(" C");
      sensor.startTemperatureSampling();
    }
    Serial.println();
    samplesThisSecond = 0;
  }
}
