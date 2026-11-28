# Snack Safe - wiring (classic ESP32 DevKit)

The firmware in `firmware/snacksafe_full.ino` uses exactly these pins. There is **no lid switch** and the
**speaker is not driven by the current firmware** (see the optional section at the bottom).

## Parts
ESP32 DevKit (30/38-pin) | MPU6050 (GY-521) | 16x2 LCD with I2C backpack (PCF8574, address 0x27 or 0x3F) |
KY-040 rotary encoder | SG90 or MG90S servo | 2x 5 mm LEDs (red = locked, green = unlocked) + 2x 220 ohm |
BSS138 4-channel I2C level shifter | 18650 cell + TP4056 USB-C charger module (with protection) |
5 V boost converter (MT3608 set to 5.0 V, or a 5 V power-bank module) | slide switch | 1000 uF capacitor

## Power
USB-C -> TP4056 -> 18650 -> slide switch -> 5 V boost -> **5V rail**

- 5V rail -> ESP32 VIN, LCD VCC, servo red wire, level shifter HV
- ESP32 3V3 pin -> MPU6050 VCC, encoder "+", level shifter LV
- Every ground joined into one GND rail
- 1000 uF capacitor across 5V and GND right next to the servo
- Set the boost converter to 5.0 V with a multimeter BEFORE connecting the ESP32
- The servo needs 5 V. Do not run it from the ESP32 3V3 pin.

## Pin table
| Part | Part pin | ESP32 pin |
|---|---|---|
| MPU6050 | SDA / SCL | GPIO21 / GPIO22 |
| MPU6050 | VCC / GND | 3V3 / GND |
| Level shifter | LV1 / LV2 | GPIO21 (SDA) / GPIO22 (SCL) |
| Level shifter | HV1 / HV2 | LCD SDA / LCD SCL |
| Level shifter | LV / HV / GND | 3V3 / 5V / GND |
| LCD backpack | VCC / GND | 5V / GND |
| Encoder KY-040 | CLK / DT / SW | GPIO32 / GPIO33 / GPIO25 |
| Encoder KY-040 | + / GND | 3V3 / GND |
| Servo | signal (orange) | GPIO18 |
| Servo | red / brown | 5V / GND |
| Red LED (LOCKED) | GPIO26 -> 220 ohm -> LED -> GND | GPIO26 |
| Green LED (UNLOCKED) | GPIO27 -> 220 ohm -> LED -> GND | GPIO27 |

Why the level shifter: the LCD backpack runs at 5 V with pull-ups to 5 V, which can damage the 3.3 V ESP32 pins.
The MPU6050 sits on the 3.3 V side of the same SDA/SCL lines.

GPIO 0, 2, 12 and 15 are boot-strapping pins, which is why none are used.

## Charger module placement
The USB-C charger module sits in the small tray on the console's left wall (28 x 17 mm board, USB-C end toward the
slot). Wire its OUT+/OUT- (or B+/B-) as shown in the power chain above.

## Optional: speaker with a PAM8403 amplifier (NOT used by the current firmware)
The grille and speaker ring are in the CAD, but the sketch does not play sounds. If you add code later:
- PAM8403 VCC -> 5V, GND -> GND
- GPIO14 -> 10 kohm -> PAM8403 L input, plus 1 kohm from L input to GND (cuts the signal level)
- Speaker wires to L+ and L- (not to ground), 470 uF capacitor across the module's VCC/GND
