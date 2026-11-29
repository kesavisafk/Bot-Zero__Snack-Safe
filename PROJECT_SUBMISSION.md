# Project Submission

## 1. Team details

* **Team name:** Bot Zero
* **Team leader:** Kesav Krishna
* **Team members:** Isaac Bijo
* **College / institution:** Rajagiri School of Engineering and Technology
* **Contact email or phone (team leader):** kesav07k@gmail.com, 9946312855

## 2. Project overview

* **Project title:** Snack Safe
* **Problem statement:** People often consume snacks without considering their calorie content or the physical activity associated with burning those calories. SnackSafe humorously addresses this by introducing an unnecessary but entertaining barrier between people and their favourite snacks.
* **Proposed solution:** SnackSafe is an electronic snack-locking system that requires users to complete a calculated number of steps before accessing their snacks.
The user places a snack inside the safe, enters its calorie content and their body weight, and the system calculates the approximate number of steps required to unlock it. A display shows the target step count and tracks the user's progress. Once the target is reached, the locking mechanism automatically releases the safe.
* **Who benefits from this project?** Anyone who wants to make earning their snacks a little more fun.

## 3. Technical details

* **Hardware / components used:**
  * ESP32 DevKit microcontroller
  * MPU6050 accelerometer module
  * 16x2 LCD with I2C backpack
  * KY-040 rotary encoder with push button
  * SG90 / MG90S micro servo
  * Red and green LEDs (locked / unlocked indicators)
  * BSS138 I2C level shifter (protects the 3.3 V ESP32 from the LCD's 5 V)
  * 18650 Li-ion cell, TP4056 USB-C charging module, 5 V boost converter, slide switch, 1000 uF capacitor
  * 3D-printed enclosure (console, snack base, handle, knob, back plate), rack-and-pinion lock parts, print-in-place hinges and a 3 mm acrylic window
* **Software / programming languages / frameworks used:**
  * C++ (Arduino framework for ESP32) for the firmware, written in the Arduino IDE
  * Python with the CadQuery library to generate the parametric CAD model (STEP and STL files)
  * Onshape for viewing and editing the CAD, and a slicer for 3D printing
* **Sensors, boards, or modules used:** ESP32 DevKit, MPU6050 (3-axis accelerometer used as a pedometer), rotary encoder, 16x2 I2C LCD, SG90 servo, TP4056 charger module, 5 V boost module, I2C level shifter.
* **Communication protocols / connectivity (if any):** I2C (MPU6050 and LCD share the SDA/SCL bus), PWM (servo control), GPIO (encoder and LEDs) and USB serial for programming and debugging. There is no wireless connectivity in the current version.

## 4. Implementation

**How it works**
1. **Set the snack:** with the lid open, the user turns the rotary encoder to the snack's calories (steps of 5 kcal). The LCD shows the calories and the number of steps they equal, using 25 steps per kcal (about 0.04 kcal per step, typical for a 70 kg walker).
2. **Lock:** pressing the knob starts a 10-second countdown. The user closes the lid, and at the end of the countdown the servo drives a bolt through a tab on the snack base. The red LED comes on.
3. **Count steps:** the user carries the box. The MPU6050 is read 50 times a second and the LCD shows the steps remaining. The red LED flickers on every counted step.
4. **Unlock:** when the count reaches zero the servo retracts the bolt, the LEDs flash and the green LED stays on. Pressing the knob starts a new snack.
5. **Emergency release:** holding the knob for 5 seconds while locked unlocks the box, so a fault can never trap the snack for good.

**Architecture**
* The firmware is a small state machine: SETUP (choose calories), WAIT_CLOSE (countdown), LOCKED (counting steps) and UNLOCKED.
* The ESP32 reads the MPU6050 and the encoder, drives the LCD and LEDs, and sends a PWM signal to the servo.
* An 18650 battery with a USB-C charging module and a 5 V boost converter powers everything. The servo and LCD run from 5 V, the ESP32 and MPU6050 run at 3.3 V, and an I2C level shifter joins the two.

**Important design decisions**
* **Step detection:** the acceleration magnitude is smoothed with a low-pass filter and compared with a slow-moving baseline. A step is a peak above a threshold, but it only counts if (a) it is not a huge spike, which is treated as shaking, (b) it arrives at walking pace (between 0.4 s and 1.3 s apart), (c) the timing between steps is steady to within 40%, and (d) six steps in a row have been seen. This stops accidental counting from fidgeting or handling the case.
* **Lock mechanism:** a servo turns a pinion gear that moves a rack-shaped bolt about 20 mm. The bolt slides sideways, perpendicular to the direction someone would pull the lid, so forcing the lid pushes against the bolt and its guides and not against the servo gears.
* **Safety:** the box refuses to lock if the motion sensor is not found, step targets are capped at 20,000, and the 5-second knob override works at any time. The servo is not moved at power-up, so the bolt is never released by accident when power is applied.
* **Enclosure:** the model is generated by a Python script so every dimension can be changed. The electronics sit in a console closed by a back plate, so the snack never touches them, and the snack compartment has a clear acrylic window.

## 5. Setup and usage

**Requirements**
* The parts listed in `docs/BILL_OF_MATERIALS.md`
* A 3D printer with a bed of at least 170 x 140 mm
* Arduino IDE with ESP32 board support (core 3.x) and the libraries LiquidCrystal I2C, ESP32Servo and MPU6050 (Electronic Cats)
* Basic soldering and screwdriver tools

**Build and run**
1. Print the STL files in `hardware/printable/` (settings and orientation are in `docs/ASSEMBLY.md`).
2. Wire the electronics following `hardware/WIRING.md`.
3. Upload `src/mpu6050_step_test/mpu6050_step_test.ino` first to check that the sensor is found and steps are counted.
4. Upload `src/snacksafe_full/snacksafe_full.ino` to an ESP32 Dev Module.
5. Assemble the box following `docs/ASSEMBLY.md` and test the lock empty.

**Usage**
1. Put a snack in the box and turn the knob to its calories.
2. Press the knob and close the lid within 10 seconds.
3. Carry the box around until the LCD reaches zero and the green LED lights.
4. Take your snack, then press the knob to start again.

## 6. Demo

* **Demo video link (if available):** [add link here]
* **Photos / screenshots:** added to the `media/` folder.
* **Circuit diagram / CAD / block diagram:** `hardware/block_diagram.png`, `hardware/WIRING.md` and the CAD files in `hardware/cad/`.

## 7. Challenges and future improvements

* **Challenges faced:**
  * Fitting the lock, display, dial, speaker grille and electronics into a compact 160 x 130 mm box.
  * Print tolerances: our first prints had M3 holes that were too tight, a servo notch with no clearance, and a USB-C charging slot blocked by a screw post.
  * The MPU6050 was not detected on the I2C bus at first.
  * The step counter counted too many steps from shaking and fidgeting.
  * The 5 V LCD and the 3.3 V ESP32 had to share one I2C bus.
  * The servo moved the bolt to "unlocked" every time the box was powered on.
* **How you addressed them:**
  * Rotated the lock mechanism onto the side wall and rearranged the front plate, using a parametric CAD script so changes are quick.
  * Enlarged the M3 holes, added 0.4 mm of play and an open back to the servo pocket, and moved the USB-C slot to a free spot with a charger tray.
  * Wrote a test sketch that scans the I2C bus, checks the line levels and reports what is wrong, which helped trace pin and wiring problems.
  * Tightened the detector with a peak limit, a steady-rhythm check and a six-step minimum.
  * Added an I2C level shifter between the two voltage levels.
  * Removed the servo command from start-up and hold the servo signal pin low at boot, so the bolt only moves after a button action.
* **What would you improve next?**
  * Add body-weight input for a more accurate step target (steps = calories / (0.000577 x weight in kg)).
  * Save progress to flash memory so the count survives a power cut.
  * Add the speaker and sound feedback (the grille and speaker ring are already in the CAD).
  * Add a lid sensor so locking happens as soon as the lid closes.
  * Add a Bluetooth or phone app for stats and settings, and a battery level display.
  * Add mounts for the ESP32, battery and boost converter.

## 8. Credits and references

* **Inspiration:** the "Snack Safe" by Unnecessary Inventions.
* **Libraries and tools:** Arduino-ESP32 core by Espressif, LiquidCrystal_I2C by Frank de Brabander, ESP32Servo by Kevin Harrington and John K. Bennett, the MPU6050 library by Electronic Cats (based on Jeff Rowberg's I2Cdevlib), CadQuery, Onshape.
* **Hinges:** print-in-place hinge made with a hinge generator from MakerWorld.
* **AI assistance:** parts of the CAD script, firmware and documentation were developed with help from Claude (Anthropic) and reviewed by the team.
* **Datasheets:** MPU6050, SG90 servo, HD44780 16x2 LCD, TP4056.

## 9. Declaration

We confirm that the submitted work is our team's work and that all third-party material is appropriately credited.

* **Team leader name:** Kesav Krishna
* **Date:** 29 November 2026
