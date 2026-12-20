# IoT Smart Plant Monitoring and Irrigation System

We built an ESP8266 system that keeps track of a potted plant. It reads soil moisture, air temperature, humidity and water level, runs the pump on its own when the plant needs water, and shows everything live on an Android app. You can also switch the pump on from the app, and a water-level interlock overrides both the automatic and the manual pump command.

We built it as a team project for the course **CIE 405 Electric Machines**, University of Science and Technology – Zewail City, Spring 2023.

<p align="center">
  <img src="docs/images/prototype.jpeg" alt="The finished prototype next to the plant" width="720">
</p>

## Highlights

- **Closed-loop pump control.** We designed the control from three sensors as a master/slave hierarchy. The water-level signal is the master: if the water level is high, the pump stays off, whatever the other signals say.
- **Several analog sensors on one analog pin.** The ESP8266 has a single ADC input, so we added a CD74HC4051 multiplexer to switch between the soil-moisture and water-level sensors.
- **Cloud and mobile app.** We send the readings to Firebase Realtime Database and built an MIT App Inventor app that shows them and has a manual pump switch.
- **Exhaustive tests of the control logic.** We generated 128 test cases, one for every combination of 7 inputs, and wrote a C++ verifier that re-runs the pump logic on a PC. All 128 passed.
- **A finished hardware prototype.** We wired it from our schematic and mounted it on a laser-cut base plate we designed. The parts cost 795 EGP.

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

On each pass of the main loop, our firmware does four things:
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

We also designed this logic as a comparator-and-gate circuit:

<p align="center">
  <img src="docs/images/logic-circuit.png" alt="Logic circuit: comparators for moisture, temperature and water level feeding the slave and master control signals" width="820">
</p>

We also set two lower thresholds, `Moisture_Wet` = 500 and `Water_Low` = 450, but we use them only for the status messages on the serial monitor. Moisture and water level are shown in the app and on the OLED as `raw × 100 / 1024` %, which is not calibrated to physical units.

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

We drew this schematic, wired the circuit from it, and mounted the electronics on our laser-cut base plate:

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

We built the app in MIT App Inventor. It shows the four readings as progress bars, and its pump button only works while `MasterControl` is `"1"`.

<p align="center">
  <img src="docs/images/app-manual-off.jpeg" alt="App with manual control off" width="240">
  &nbsp;&nbsp;
  <img src="docs/images/app-manual-on.jpeg" alt="App with manual control on" width="240">
</p>

## Design analysis

Before choosing the multiplexer, we compared two ways to connect several analog sensors to the ESP8266. We calculated both comparisons from datasheets; we did not measure them on the hardware.

- **Multiplexer vs a second microcontroller over I2C.** Reading through the CD74HC4051 has a worst-case delay of 90 + 340 + 340 ns = **770 ns** after the select pin changes. Sending one reading from an Arduino Uno to the ESP8266 over I2C needs at least 29 clock cycles, which is **290 µs** at the default 100 kHz. That is about 377 times longer. The multiplexer is also cheaper and smaller than adding an Arduino Uno board, so we chose it.
- **Processing power.** We also compared the two boards: the ESP8266 has a 32-bit RISC core at 80 MHz, while the Arduino Uno has an 8-bit AVR at 16 MHz.

## Testing

We tested the control logic off the device, on a PC, in two steps:

- **`Test Cases/Generation/`**: we wrote `Generation.py` (Python, `itertools` and `pandas`) to list every combination of the inputs and write the expected outputs to `output.csv`. The CSV holds 128 cases (2⁷), one for every combination of 7 inputs:
  - water-level range
  - Firebase ready
  - sign-up OK
  - database read OK
  - soil-moisture range
  - temperature range
  - user input
- **`Test Cases/Verification/`**: we wrote `Verification.cpp` in C++. It reads `output.csv`. For each case it draws random values inside each input range, runs the pump logic, and compares the result with the expected outputs. It prints *Passed* or *Failed* per case. It uses `windows.h`, so it builds on Windows.

Result: **128 of 128 test cases passed.**

<p align="center">
  <img src="docs/images/test-results.png" alt="Verifier output: all 128 test cases passed" width="620">
</p>

## DHT11 protocol study

To understand the sensor's protocol, we also wrote our own DHT11 reader without a library (`Code/Code/DHT11Reading/DHT11Reading.ino`):
1. It sends the start pulse.
2. It reads 40 bits by comparing how long the line stays high with how long it stays low.
3. It checks the checksum.

Our presentation walks through this step by step. In the final firmware, we used the `DHTesp` library instead.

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
docs/images/                 # figures used in this README (from our report)
Phase 3 Report.pdf           # our full report (37 pages)
Presentation.pdf             # our slides (89)
Smart_Plant_Monitoring.apk   # our Android app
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
5. **App:** `Smart_Plant_Monitoring.apk` is linked to our original Firebase project. The App Inventor source (`.aia`) is not in this repository.

## Limitations

Known limitations of our design:

- The control is a simple on/off threshold with no hysteresis, so the pump can switch often near a threshold.
- The thresholds are raw ADC values, not calibrated moisture or water-level units.
- The main loop uses blocking `delay()` calls.

## Documentation

- [`Phase 3 Report.pdf`](Phase%203%20Report.pdf): our full report, with the components and bill of materials, multiplexer and I2C analysis, CAD views and laser-cut file, assembly, app, code walk-through and tests.
- [`Presentation.pdf`](Presentation.pdf): our project slides, including the DHT11 protocol walk-through.
