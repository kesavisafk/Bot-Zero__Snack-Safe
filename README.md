# Snack Safe

A 3D-printed lock box that only opens after you have walked enough steps to "earn" the snack inside.
Put your snack in the box, turn the knob to the snack's calories, press, close the lid, and carry the box around.
An MPU6050 motion sensor counts your steps and a servo-driven bolt unlocks the box when the count reaches zero.


> **Status:** the CAD files for the hinges, locking mechanism and handle were not able to be printed out during the length of the event, the finished product and its media will be uploaded to this repository afterwards.

# Finished Prototype


![Final](media/snacksafe_final.png)


---

# Original Video


https://github.com/user-attachments/assets/91051f17-ffbe-43fb-9966-fd96c32b82d6


# Updated Video


[![Watch the video](https://youtube.com)](https://youtu.be/VFNWlFqFt2I)



## How it works

1. **Set:** with the lid open, turn the knob to the snack's calories (steps of 5 kcal). The LCD shows the calories and
   the steps they equal (default 25 steps per kcal, so 200 kcal = 5,000 steps).
2. **Lock:** press the knob, then close the lid within 10 seconds. The servo drives the bolt through the tab on the
   snack base and the red LED comes on.
3. **Walk:** carry the box in your hand. The LCD counts the steps left down. The red LED flickers on each counted step.
4. **Unlock:** at zero the servo pulls the bolt back and the green LED lights. Press the knob to start the next snack.

Your progress is saved, so a power cut does not reset it. **Emergency release:** hold the knob for 15 seconds.
There is also a safety cap of 20,000 steps and the box refuses to lock if it cannot find the motion sensor.

## Specs

| | |
|---|---|
| Size | 160 x 130 mm face, about 98 mm deep (+40 mm handle on top, +8 mm hinge knuckles underneath) |
| Snack space | about 152 x 122 x 60 mm, visible through a 120 x 80 mm acrylic window in the back |
| Brain | ESP32 DevKit |
| Sensor | MPU6050 accelerometer (step counting) |
| Lock | SG90 / MG90S servo + pinion + rack bolt (20 mm travel) |
| Display / input | 16x2 I2C LCD, rotary encoder with button, red and green LEDs |
| Power | 18650 7.4V cell pack, TP5100 USB-C charger, 5 V buck converter |

## Folder contents

```
README.md
PROJECT_SUBMITTION.md
hardware/              print-ready STL files, already oriented, plus a zip of them
   WIRING.md           pin table and power wiring
   CAD                 STEP files (import into Onshape/Fusion) + snacksafe_v9.py (generates all of them)
src/
  snacksafe_full.ino      the main firmware
  mpu6050_step_test.ino   stand-alone sensor + I2C scanner + step test
media/                 photos and demo screenshots
docs/                  extra documents
```

## Bill of materials

| Item | Qty | Notes |
|---|---|---|
| ESP32 DevKit (classic, 30/38 pin) | 1 | |
| MPU6050 (GY-521) | 1 | solder the header pins |
| 16x2 LCD with I2C backpack | 1 | 80 x 36 mm PCB, holes 75 x 31 mm |
| KY-040 rotary encoder | 1 | 6 mm D-shaft |
| SG90 or MG90S servo | 1 | |
| 5 mm LEDs red + green, 220 ohm resistors | 1 each / 2 | |
| 18650 cell 7.4V pack, TP5100 charging module, 5 V buck, slide switch | 1 each | |
| 1000 uF capacitor | 1 | across the 5 V rail near the servo |
| 3 mm acrylic sheet, cut to **135 x 95 mm** | 1 | glued into the back window recess |
| Print-in-place hinges, **55 mm long, 40 mm wide, 8 mm high**, screw holes 35 mm apart | 2 | from the MakerWorld hinge generator |
| M3 x 10 countersunk screws | 14 | 8 hinges + 6 back plate |
| M3 x 6 screws | 4 | LCD |
| M4 x 25 screws | 2 | handle, screwed up from inside the snack box |
| Small self-tapping screws (come with the servo) | 2 | servo flange |
| Optional: 28 mm speaker, PAM8403 module | 1 | grille is modeled, firmware does not play sound yet |

## Printing

All STL files in `printable/` are already turned the right way up. **Do not rotate them.**

| File | Settings | Orientation / notes |
|---|---|---|
| `1_console` | PLA or PETG, 0.2 mm, 3-4 walls, 15% infill | front face on the bed. The sideways 5 mm bolt bore may sag: use supports there or drill it out with a 5 mm bit |
| `2_snack_base` | PETG, 0.2 mm, 4 walls, 15% | window side on the bed. No supports |
| `3_handle` | PETG, 0.2 mm, 4 walls, 25% | lies flat |
| `4_knob` | PLA, 0.16-0.2 mm, 3 walls | bore side down |
| `5_bolt` | PETG or nylon, 0.12-0.16 mm, 100% infill | rack teeth up |
| `6_pinion` | PETG or nylon, 0.12-0.16 mm, 100% infill | lies flat |
| `7_back_plate` | PETG, 0.2 mm, 4 walls, 30% | countersunk face on the bed, rib facing up |
| `8_hinge` | PETG, 0.2 mm, 4 walls, 30% | countersunk face on the bed, pin facing up |

- **Bed size:** the console and base are 160 x 130 mm, so you need a bed of about 170 x 140 mm.
- **Time:** roughly **6-12 hours** on a fast printer, **14-19 hours** on a standard one, about 0.55-0.65 kg of
  filament. This is an estimate from part volume, so check it in your slicer.
- **Screw holes:** M3 pilot holes in the posts and bosses are 3.0 mm, and the back plate clearance holes are 3.6 mm
  with a 7 mm countersink. If screws are still too tight, ream the holes with a 3.0 mm drill. If they are
  too loose, reduce `M3_PILOT` in the CAD script and reprint.
- **Hinges:** the printed hinge holes are of 3.0 mm, M3 screws will fit right in.

## Assembly

1. **Print and test-fit** the console and base before printing the rest if you want to be careful.
2. **Console electronics:** press the encoder through the front plate and tighten its nut, push the LEDs into their
   holes (a dab of glue helps), screw the LCD onto its four standoffs with M3 x 6 screws, and slide the charger module
   into the tray on the left wall (USB-C end at the slot). The ESP32, battery and boost converter have no dedicated
   mounts. Fix them in the free space with foam tape, and keep the battery away from the servo and bolt.
3. **Servo:** drop it into the cradle on the right wall from the open back, shaft pointing along the wall, then fix
   its flange with the two small screws.
4. **Bolt:** slide it in with the pin tip first through the two guide-block bores, with the rack toward the bottom of
   the case, in the retracted (unlocked) position.
5. **Pinion:** power the box so the servo goes to the unlocked angle (175 degrees), then press the pinion onto the
   servo splines so its teeth mesh with the rack, and fix it with the servo's horn screw. Check the bolt travels about
   20 mm and swap `SERVO_LOCKED` / `SERVO_UNLOCKED` in the firmware if it moves the wrong way.
6. **Back plate:** screw it on with six M3 x 10 countersunk screws. The rib on its inside faces the rack, and the
   slot near the bolt is for the snack base's tab.
7. **Hinges:** fit the two hinges on the bottom face (centered 40 mm either side), with their knuckles down. Screw each
   leaf into the bosses with M3 x 10 countersunk screws. The base's tab must slide into the plate slot as you close it.
8. **Handle:** screw it to the top of the snack base with two M4 x 25 screws, going up through the posts inside the box.
9. **Window:** glue the acrylic into the recess on the back of the base.
10. **Test the lock empty** and check the 15 second override works before trusting it with snacks.

## Firmware

1. Install in the Arduino IDE: **ESP32 board support (core 3.x)**, and the libraries *LiquidCrystal I2C*
   (Frank de Brabander), *ESP32Servo* and *MPU6050* (Electronic Cats).
2. Board: **ESP32 Dev Module**. Open `firmware/snacksafe_full.ino` and upload.
3. Settings near the top of the file:

| Setting | Default | What it does |
|---|---|---|
| `STEPS_PER_KCAL` | 25 | walking effort per calorie (0.04 kcal per step) |
| `LOCK_DELAY_S` | 10 | seconds you have to close the lid before the bolt extends |
| `SERVO_LOCKED` / `SERVO_UNLOCKED` | 5 / 175 | servo angles. Swap them if the bolt goes the wrong way |
| `LCD_ADDR` | 0x27 | use 0x3F if the screen stays blank |
| `ALLOW_OVERRIDE`, `OVERRIDE_HOLD_MS` | true, 15000 | emergency release by holding the knob |
| `HI_THRESH`, `LO_THRESH`, `MIN_GAP_MS`, `CONSEC_NEEDED`, `REGULARITY`, `MAX_PEAK` | tight | step detector tuning |

### Tuning the step counter
- Counting **too much:** raise `HI_THRESH` (0.06, then 0.07), raise `CONSEC_NEEDED` (8), lower `REGULARITY` (0.30).
- Counting **too little:** lower `HI_THRESH` (0.04 or 0.03).
- To see the signal, set `CAL_MODE` to 1 and use Tools, then Serial Plotter, while you walk with the mounted case.
  Real steps show as regular peaks above the threshold.
- Walk about 100 steps and compare against your own count or your phone's.

### If the MPU6050 is not found
Upload `firmware/mpu6050_step_test.ino` and open the Serial Monitor at 115200 baud. It checks the SDA/SCL line levels,
scans the I2C bus, tries swapped wires, and tells you what is wrong (usually power, unsoldered header pins, or a bad
jumper wire).

## Troubleshooting

| Problem | Fix |
|---|---|
| M3 screws will not go in | ream the 3.0 mm pilot holes, or raise `M3_PILOT` and reprint |
| Servo will not fit its cradle | the pocket has 0.4 mm of play. Increase `SERVO_CLEAR` in the CAD script, or sand the pocket |
| Bolt binds or is stiff | drill the bores out to 5.4 mm, check the pin is straight, and lightly lubricate it |
| Bolt moves the wrong way | swap `SERVO_LOCKED` and `SERVO_UNLOCKED` |
| LCD blank | adjust the contrast pot on the backpack, and try address 0x3F |
| ESP32 resets when the servo moves | the 5 V rail is dipping: bigger capacitor or a stronger supply |
| Box locks but will not count | run `mpu6050_step_test.ino`, check the sensor orientation and mounting |
| Box locked with the lid open | the countdown ended before the lid closed. Walk it down, or hold the knob 15 s |

## Regenerating or editing the CAD

The model is generated by `cad/snacksafe_v9.py` (needs Python and `pip install cadquery`). Run
`python snacksafe_v9.py` and it writes STEP and STL files to an `out/` folder. Main settings at the top of the
file: `W`, `H` (face size), `M3_PILOT`, `M3_CLEAR` (screw holes), `LCD_STANDOFF` (measure your LCD from
PCB top to the front of its bezel), `SERVO_CLEAR` (servo pocket play).

## Known limitations
- Anyone can swing the case at a steady rhythm to cheat the step counter. The settings only block accidental counting.
- No dedicated mounts for the ESP32, battery and boost converter.
- The LCD standoff height (11 mm) is an estimate, so measure your module.
- The speaker is modeled but not used by the firmware.
- Print-in-place hinges come from a separate generator and are not part of this download.
