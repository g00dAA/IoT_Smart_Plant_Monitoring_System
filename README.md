# IoT Smart Plant Monitoring and Irrigation System

An ESP8266 system that keeps track of a potted plant. It reads soil moisture, air temperature, humidity and water level, runs the pump on its own when the plant needs water, and shows everything live on an Android app. You can also switch the pump on from the app, and the water-level interlock overrides both the automatic and the manual pump command.

Team project for the course **CIE 405 Electric Machines**, University of Science and Technology – Zewail City, Spring 2023.

<p align="center">
  <img src="docs/images/prototype.jpeg" alt="The finished prototype next to the plant" width="720">
</p>

## Highlights

- **Closed-loop pump control** from three sensors, built as a master/slave hierarchy. The water-level signal is the master: if the water level is high, the pump stays off, whatever the other signals say.
- **Several analog sensors on one analog pin.** The ESP8266 has a single ADC input, so a CD74HC4051 multiplexer switches between the soil-moisture and water-level sensors.
- **Cloud and mobile app.** Readings go to Firebase Realtime Database. An MIT App Inventor app shows them and has a manual pump switch.
- **Exhaustive tests of the control logic.** 128 test cases cover every combination of 7 inputs, and a C++ verifier re-runs the pump logic on a PC. All 128 passed.
- **A finished hardware prototype.** Wired from a schematic and mounted on a laser-cut base plate, with a bill of materials of 795 EGP.

## How it works

```mermaid
flowchart LR
    DHT["DHT11<br/>temperature + humidity"] -->|D4| ESP["ESP8266 NodeMCU"]
    SOIL["Soil-moisture sensor"] -->|channel 0| MUX["CD74HC4051<br/>analog multiplexer"]
    WATER["Water-level sensor"] -->|channel 1| MUX
    MUX -->|"A0 (select pin D5)"| ESP
    ESP -->|D3| RELAY["Relay module"]
    RELAY --> PUMP["6 V DC pump<br/>(4 x AA batteries)"]
    ESP -->|"I2C (D1, D2)"| OLED["128x64 OLED"]
    ESP <-->|Wi-Fi| FB[("Firebase<br/>Realtime Database")]
    FB <--> APP["Android app<br/>(MIT App Inventor)"]
```

Each pass of the main loop does four things:
1. Reads the DHT11.
2. Reads the soil-moisture and water-level sensors through the multiplexer.
3. Decides whether the pump should run.
4. Uploads the readings to Firebase and refreshes the OLED.

### Control logic

| Signal | Condition (10-bit ADC readings) |
|---|---|
| Decision 1: soil is dry | moisture reading ≥ 750 |
| Decision 2: it is hot | temperature ≥ 30 °C |
| Manual control | Firebase is ready, sign-up succeeded, and `/Pump` in the database is `"1"` (the app button) |
| **Master control** | water-level reading < 600 (the water level is not high) |

**The pump is ON when master control is true AND (Decision 1 OR Decision 2 OR manual control).**

When the water level is high:
- The firmware switches the pump off.
- It writes `"0"` to both `MasterControl` and `Pump` in Firebase, so the app's button updates too.

The report also gives this logic as a comparator-and-gate circuit:

<p align="center">
  <img src="docs/images/logic-circuit.png" alt="Logic circuit: comparators for moisture, temperature and water level feeding the slave and master control signals" width="820">
</p>

The firmware also uses two lower thresholds, `Moisture_Wet` = 500 and `Water_Low` = 450, but only for the status messages on the serial monitor. Moisture and water level are shown in the app and on the OLED as `raw × 100 / 1024` %, which is not calibrated to physical units.

## Hardware

| Component | Role | ESP8266 pin |
|---|---|---|
| ESP8266 NodeMCU | Controller and Wi-Fi | – |
| DHT11 | Air temperature and humidity | D4 |
| Soil-moisture sensor | Soil moisture | A0, through mux channel 0 |
| Water-level sensor | Water level | A0, through mux channel 1 |
| CD74HC4051 | 8-channel analog multiplexer | select D5, output to A0 |
| 5 V 1-channel relay module | Switches the pump | D3 |
| 6 V DC pump and hoses | Waters the plant | through the relay, powered by 4 × AA |
| SSD1306 OLED, 128 × 64 | Local display | I2C at 0x3C, SDA D2, SCL D1 |

<p align="center">
  <img src="docs/images/schematic.png" alt="Wiring schematic" width="820">
</p>

<p align="center">
  <img src="docs/images/assembly.jpeg" alt="The electronics on the laser-cut base plate" width="420">
</p>

## Cloud and mobile app

The firmware signs in to Firebase anonymously. It reads and writes these paths:

| Path | Written by | Value |
|---|---|---|
| `/Smart_Plant_Monitoring/Temperature` | ESP8266 | °C |
| `/Smart_Plant_Monitoring/Humidity` | ESP8266 | % |
| `/Smart_Plant_Monitoring/Moisture` | ESP8266 | % of the ADC range |
| `/Smart_Plant_Monitoring/Water` | ESP8266 | % of the ADC range |
| `/Smart_Plant_Monitoring/MasterControl` | ESP8266 | `"1"` while the water level is not high |
| `/Smart_Plant_Monitoring/Pump` | app (and the ESP8266, to reset it) | `"1"` = manual pump on |

The app shows the four readings as progress bars. Its pump button only works while `MasterControl` is `"1"`.

<p align="center">
  <img src="docs/images/app-manual-off.jpeg" alt="App with manual control off" width="240">
  &nbsp;&nbsp;
  <img src="docs/images/app-manual-on.jpeg" alt="App with manual control on" width="240">
</p>

## Design analysis

The report compares two ways to connect several analog sensors to the ESP8266. Both comparisons are calculated from datasheets, not measured on the hardware.

- **Multiplexer vs a second microcontroller over I2C.** Reading through the CD74HC4051 has a worst-case delay of 90 + 340 + 340 ns = **770 ns** after the select pin changes. Sending one reading from an Arduino Uno to the ESP8266 over I2C needs at least 29 clock cycles, which is **290 µs** at the default 100 kHz. That is about 377 times longer. The multiplexer is also cheaper and smaller than adding an Arduino Uno board.
- **Processing power.** The ESP8266 has a 32-bit RISC core at 80 MHz. The Arduino Uno has an 8-bit AVR at 16 MHz.

## Testing

The control logic was tested off the device, on a PC:

- **`Test Cases/Generation/`**: `Generation.py` (Python, `itertools` and `pandas`) lists every combination of the inputs and writes the expected outputs to `output.csv`. The CSV holds 128 cases (2⁷), one for every combination of 7 inputs:
  - water-level range
  - Firebase ready
  - sign-up OK
  - database read OK
  - soil-moisture range
  - temperature range
  - user input

  The script in this folder is an earlier version with 6 inputs (64 cases, no user input). The 7-input version that produced the CSV is printed in the report.
- **`Test Cases/Verification/`**: `Verification.cpp` reads `output.csv`. For each case it draws random values inside each input range, runs the pump logic, and compares the result with the expected outputs. It prints *Passed* or *Failed* per case. It uses `windows.h`, so it builds on Windows.

Result: **128 of 128 test cases passed.**

<p align="center">
  <img src="docs/images/test-results.png" alt="Verifier output: all 128 test cases passed" width="620">
</p>

## DHT11 protocol study

`Code/Code/DHT11Reading/DHT11Reading.ino` reads the DHT11 without a library:
1. It sends the start pulse.
2. It reads 40 bits by comparing how long the line stays high with how long it stays low.
3. It checks the checksum.

The presentation walks through this step by step. The final firmware uses the `DHTesp` library instead. As committed, this sketch refers to an undefined `TIMEOUT` and returns a value from `loop()`, so it needs a small fix before it compiles.

## Repository layout

```
Code/Code/
├── Program/                 # main firmware
│   ├── Program.ino          # setup() and loop()
│   ├── helper_functions.h   # pins, thresholds, Firebase paths, declarations
│   └── helper_functions.cpp # sensor reading, pump control, Firebase, OLED
├── DHT11Reading/            # bit-level DHT11 decoder (protocol study)
└── Test Cases/
    ├── Generation/          # test-case generator (Python) and output.csv
    └── Verification/        # C++ verifier and output.csv
docs/images/                 # figures used in this README (from the report)
Phase 3 Report.pdf           # full report (37 pages)
Presentation.pdf             # slides (89)
Smart_Plant_Monitoring.apk   # Android app
```

## Build and run

1. **Arduino IDE:** install the ESP8266 board package and select **NodeMCU 1.0 (ESP-12E Module)**.
2. **Libraries:** install these three:
   - Firebase Arduino Client Library for ESP8266 and ESP32 (`Firebase_ESP_Client.h`)
   - DHT sensor library for ESPx (`DHTesp.h`)
   - ESP8266 and ESP32 OLED driver for SSD1306 displays (`SSD1306Wire.h`)
3. **Firebase:**
   - Create a Realtime Database and turn on anonymous sign-in.
   - In `helper_functions.h`, set your own Wi-Fi name and password (`ssid`, `pass`), your API key (`API_KEY`) and your database URL (`DATABASE_URL`).
4. **Upload:** upload `Code/Code/Program/Program.ino`. Open the serial monitor at 115200 baud.
5. **App:** `Smart_Plant_Monitoring.apk` is linked to the original Firebase project. The App Inventor source (`.aia`) is not in this repository.

## Limitations

- The control is a simple on/off threshold with no hysteresis, so the pump can switch often near a threshold.
- The thresholds are raw ADC values, not calibrated moisture or water-level units.
- The main loop uses blocking `delay()` calls.

## Documentation

- [`Phase 3 Report.pdf`](Phase%203%20Report.pdf): components and bill of materials, multiplexer and I2C analysis, CAD views and laser-cut file, assembly, app, code walk-through and tests.
- [`Presentation.pdf`](Presentation.pdf): the project slides, including the DHT11 protocol walk-through.
