/*
 * MPU6050 STEP COUNTER TEST  -  classic ESP32 dev board, SDA=GPIO21, SCL=GPIO22
 *
 * Uses the same MPU6050 library calls as your working jump-controller code
 * (library "MPU6050" by Electronic Cats / Jeff Rowberg: initialize() + getAcceleration()),
 * and ignores the WHO_AM_I mismatch just like that code did.
 *
 * Wiring:  VCC -> 3V3,  GND -> GND,  SDA -> GPIO21,  SCL -> GPIO22
 * Serial Monitor: 115200 baud.
 *
 * Before touching the sensor it reads the SDA/SCL pin levels and scans the I2C bus, so if the
 * sensor is not found you will see WHY (power / pull-ups / shorted line / swapped wires).
 * PLOT_MODE 1 = raw signal for Tools > Serial Plotter.
 */
#include <Wire.h>
#include <MPU6050.h>
#include <math.h>

#define PLOT_MODE 0

const int PIN_SDA = 21;
const int PIN_SCL = 22;

// ---- step tuning (units: g) ----
const float HI_THRESH = 0.04f;
const float LO_THRESH = 0.015f;
const float MAX_PEAK  = 0.70f;
const unsigned long MIN_GAP_MS = 350, MAX_GAP_MS = 1300;
const float LP_ALPHA = 0.4f;

MPU6050 *mpu = nullptr;
uint8_t mpuAddr = 0x68;
long steps = 0;
bool walking = false;
unsigned long lastSample = 0, lastPrint = 0;

void printAddr(uint8_t a) { Serial.print("0x"); if (a < 16) Serial.print("0"); Serial.print(a, HEX); }

int scanBus() {
  int found = 0;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.print("  found "); printAddr(a);
      Serial.println(a == 0x27 || a == 0x3F ? "  (LCD backpack)" :
                     a == 0x68 || a == 0x69 ? "  (MPU6050 / clone / RTC)" : "");
      found++;
      if (a == 0x68 || a == 0x69) mpuAddr = a;
    }
  }
  return found;
}

// Idle level of the two lines BEFORE I2C starts. Both should be HIGH (pulled up by the GY-521 board).
void checkLines() {
  pinMode(PIN_SDA, INPUT); pinMode(PIN_SCL, INPUT);
  delay(50);
  int sda = digitalRead(PIN_SDA), scl = digitalRead(PIN_SCL);
  Serial.print("Line levels before I2C start:  SDA(GPIO21)="); Serial.print(sda ? "HIGH" : "LOW");
  Serial.print("   SCL(GPIO22)="); Serial.println(scl ? "HIGH" : "LOW");
  if (sda && scl) Serial.println("  OK: both lines idle high -> sensor board is powered and wires reach it.");
  else if (!sda && !scl) Serial.println("  BOTH LOW: sensor has no power (VCC/GND wrong or loose), or both wires are on GND.");
  else if (!sda) Serial.println("  SDA is stuck LOW: SDA wire shorted to GND / wrong pin, or a damaged module.");
  else Serial.println("  SCL is stuck LOW: SCL wire shorted to GND / wrong pin, or a damaged module.");
}

void findSensor() {
  while (true) {
    checkLines();
    Wire.begin(PIN_SDA, PIN_SCL);
    Wire.setClock(100000);
    delay(500);                                   // same power-up wait as your working code
    Serial.println("Scanning I2C (GPIO21=SDA, GPIO22=SCL)...");
    if (scanBus() > 0) return;

    Serial.println("  nothing found. Trying SDA/SCL swapped...");
    Wire.end(); Wire.begin(PIN_SCL, PIN_SDA); delay(100);
    int m = scanBus();
    Wire.end();
    if (m > 0) Serial.println(">>> Found when SWAPPED: swap the SDA and SCL wires, then reset.");
    else {
      Serial.println("NO DEVICES. Check, in this order:");
      Serial.println("  1. GY-521 power LED lit? (VCC to 3V3 pin, GND to a GND pin)");
      Serial.println("  2. Header pins soldered? Press the module against the pins / try another jumper wire");
      Serial.println("  3. Wires really on GPIO21 (SDA) and GPIO22 (SCL), not D21/D22 labels on some other board");
      Serial.println("  4. Does this exact sensor still work on your other board? If not, the module may be damaged");
    }
    delay(3000);
  }
}

float readMagG(bool &ok) {
  int16_t ax, ay, az;
  mpu->getAcceleration(&ax, &ay, &az);
  ok = !(ax == 0 && ay == 0 && az == 0);          // all zeros = no data
  float x = ax / 16384.0f, y = ay / 16384.0f, z = az / 16384.0f;
  return sqrtf(x * x + y * y + z * z);
}

int detectSteps(float mag, unsigned long now) {
  static float filt = 1.0f, base = 1.0f, pk = 0;
  static bool armed = true, peaking = false;
  static int pkN = 0, consec = 0;
  static unsigned long lastStep = 0, crossT = 0;

  filt = (1 - LP_ALPHA) * filt + LP_ALPHA * mag;
  base = 0.995f * base + 0.005f * filt;
  float hp = filt - base;
  int add = 0;
#if PLOT_MODE
  Serial.print("signal:"); Serial.print(mag - base, 3);
  Serial.print(",threshold:"); Serial.print(HI_THRESH, 3);
  Serial.print(",steps_x0.01:"); Serial.println(steps * 0.01f, 2);
#endif
  if (peaking) {
    pk = fmaxf(pk, fabsf(mag - base));
    if (++pkN >= 4) {
      peaking = false;
      if (pk > MAX_PEAK) { consec = 0; lastStep = crossT; walking = false; }
      else {
        if (lastStep != 0 && crossT - lastStep <= MAX_GAP_MS) consec++; else consec = 1;
        lastStep = crossT;
        if (consec == 4) { add = 4; walking = true; }
        else if (consec > 4) add = 1;
      }
    }
  } else {
    if (hp < LO_THRESH) armed = true;
    if (armed && hp > HI_THRESH && now - lastStep >= MIN_GAP_MS) {
      armed = false; peaking = true; pkN = 0; pk = fabsf(mag - base); crossT = now;
    }
  }
  if (consec > 0 && now - lastStep > MAX_GAP_MS + 200) { consec = 0; walking = false; }
  return add;
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  findSensor();

  mpu = new MPU6050(mpuAddr);
  mpu->initialize();                               // exactly what your working code did
  delay(200);
  Serial.print("MPU ready at "); printAddr(mpuAddr);
  Serial.println(" (WHO_AM_I mismatch is ignorable on clone chips).");
  Serial.println("Start walking!");
}

void loop() {
  unsigned long now = millis();
  if (now - lastSample < 20) return;               // 50 Hz
  lastSample = now;

  bool ok;
  float mag = readMagG(ok);
  if (!ok) { Serial.println("sensor returns all zeros (wire loose or chip asleep)"); return; }

  int add = detectSteps(mag, now);
  if (add) {
    steps += add;
#if !PLOT_MODE
    Serial.print("STEPS: "); Serial.println(steps);
#endif
  }
#if !PLOT_MODE
  if (now - lastPrint > 2000) {
    lastPrint = now;
    Serial.print("[alive] steps="); Serial.print(steps);
    Serial.print("  mag="); Serial.print(mag, 2); Serial.print("g");
    Serial.println(walking ? "  walking" : "  idle");
  }
#endif
}
