# Humsafar band firmware

Firmware for the Humsafar wearable band: an ESP32 with a MAX30100 heart-rate and SpO2 sensor, a DS18B20 temperature sensor and a vibration sensor (step counter). The band sends its readings to the Dependent app over Bluetooth Low Energy (BLE).

| Folder | What it is |
| --- | --- |
| `humsafar_band/humsafar_band.ino` | The band firmware, version 0.7. Flash this on the band. |
| `max30100_raw/max30100_raw.ino` | Raw sensor test, version 3. A diagnostic tool only. It prints the raw ir and red values of the MAX30100 and can record 15 seconds of samples. It is not part of the product. |

Each `.ino` sits in a folder with the same name because the Arduino IDE requires this.

## Build

- Arduino IDE, board **ESP32 Dev Module**, board package **esp32 by Espressif 3.3.12**.
- Do not use board package 4.0.0. The sketch does not compile with it (`BLEDevice.h: No such file or directory`). Do not click Update on the esp32 package.
- Libraries (Library Manager): **MAX30100lib** by OXullo Intersecting (tested with 1.2.1), **OneWire**, **DallasTemperature**.
- Serial Monitor: 115200 baud.

## Wiring (as in the code)

| Part | ESP32 pin |
| --- | --- |
| MAX30100 SDA | GPIO 21 |
| MAX30100 SCL | GPIO 22 |
| DS18B20 data | GPIO 4 |
| Vibration sensor | GPIO 27 |

The MAX30100 answers at I2C address 0x57 and its part ID is 0x11. Press the four sensor wires in firmly: a loose wire gives `sensor.begin() = FALSE`, temperatures of -128 C and swapped ir and red values.

## Serial commands

Type the letter in Serial Monitor, then Enter.

`humsafar_band.ino` (v0.7):

| Key | What it does |
| --- | --- |
| `c` | Next sensor light strength: 7.6, 11, 20.8, 27.1, 50 mA, then back to 7.6 mA. 50 mA saturates the sensor on a fingertip. |
| `s` | Switch the I2C speed between 100 kHz and 400 kHz. |
| `t` | Temperature sensor on or off. |
| `p` | Print the I2C scan again. |

`max30100_raw.ino` (v3): `c` light strength, `r` record 15 seconds of samples and print them between `DATA START` and `DATA END`, `t` chip temperature on or off. After a recording, unplug the USB cable for 15 seconds before the next test (see the note below).

Each second the band prints one line: `steps | temperature | HR | SpO2 | finger=yes/no | fifoResets=N`.

## Why the start order matters (sensor FIFO)

The MAX30100 stores only 16 samples, about 160 ms. If the program is busy for longer (for example while Bluetooth starts, or while a long list is printed), the sensor drops new samples and the library then reads "nothing" for ever: the readings freeze and no heartbeat is found, so the band shows `finger=no` and heart rate 0. The sensor keeps this state through an ESP32 restart (EN button). Only a full power-off (unplug the USB cable for 15 seconds) clears it.

Version 0.7 therefore (1) starts Bluetooth before the sensor, (2) empties the sensor FIFO when the sensor starts, and (3) checks the sensor's overflow counter every 200 ms and empties the FIFO if samples were lost (it prints `FIFO was full (samples lost). FIFO emptied.` and counts it in `fifoResets`). Do not move the Bluetooth start back after the sensor start, and do not add long blocking code to `loop()`.

## Bluetooth (BLE)

- Device name: `Humsafar Band`.
- Standard Heart Rate service 0x180D, characteristic 0x2A37 (notify).
- Humsafar service `7d1c0001-5a2e-4f3b-9b6a-4f5d9a1c0b01`, characteristic `7d1c0002-5a2e-4f3b-9b6a-4f5d9a1c0b01` (read and notify), 9 bytes, little-endian:

| Byte | Meaning |
| --- | --- |
| 0 | Version (1) |
| 1 | Heart rate in bpm (0 = no reading) |
| 2 | SpO2 in percent (0 = no reading) |
| 3-4 | Temperature in C x 100, int16 (0x7FFF = sensor error) |
| 5-8 | Step count, uint32 |

Example: `01 4E 5F 21 0A 00 00 00 00` is version 1, heart rate 78, SpO2 95, 25.93 C, 0 steps.

## Status and limits

- Heart rate and SpO2 are read from the real sensor (v0.7, tested 20 Dec 2026 at 20.8 mA and 27.1 mA with a finger on the sensor).
- **The readings are not clinically validated.** The band is a student project and is not a medical device. Single heart-rate spikes happen.
- A reading counts only if a real heartbeat was seen in the last 5 seconds. Otherwise heart rate and SpO2 are reported as 0.

## v0.8 smoothing (20 Dec 2026)

- Heart rate outside 40 to 180 bpm and SpO2 below 80 percent are not used.
- The value sent is the median of the last 5 valid values, and only after 3 values exist.
- After a finger is detected, nothing is sent for the first 8 seconds. A short finger dropout starts this wait again.
- No valid value for 5 seconds starts the history again. The packet format is unchanged (0 = no reading).
- The serial line now ends with rawHR= (the library value before smoothing), for checking.
