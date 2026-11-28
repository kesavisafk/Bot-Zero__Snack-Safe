#include <Wire.h>
#include <math.h>
#include <LiquidCrystal_I2C.h>
#include <ESP32Servo.h>
#include <Preferences.h>
#include <MPU6050.h>

const int PIN_SDA = 21, PIN_SCL = 22;
const int PIN_ENC_A = 32, PIN_ENC_B = 33, PIN_ENC_BTN = 25;
const int PIN_SERVO = 18;
const int PIN_LED_RED = 26, PIN_LED_GREEN = 27;

const int   LOCK_DELAY_S     = 10;             
const float STEPS_PER_KCAL   = 25.0;           
const int   KCAL_STEP = 5, KCAL_MIN = 5, KCAL_MAX = 800;
const long  MAX_STEPS        = 20000;          
const int   SERVO_LOCKED     = 5;              
const int   SERVO_UNLOCKED   = 175;
const bool  ALLOW_OVERRIDE   = true;           
const unsigned long OVERRIDE_HOLD_MS = 15000;
const uint8_t LCD_ADDR       = 0x27;           
#define CAL_MODE 0                              // 1 = print mag/hp to Serial Plotter for tuning

const float HI_THRESH = 0.05f;                 
const float LO_THRESH = 0.02f;                 
const float MAX_PEAK  = 0.60f;                
const unsigned long MIN_GAP_MS = 400, MAX_GAP_MS = 1300;   
const int   CONSEC_NEEDED = 6;                 
const float REGULARITY    = 0.40f;             
const float LP_ALPHA = 0.4f;

LiquidCrystal_I2C lcd(LCD_ADDR, 16, 2);
MPU6050 mpu(0x68);
Servo bolt;
Preferences prefs;

enum State { ST_SETUP, ST_WAIT_CLOSE, ST_LOCKED, ST_UNLOCKED };
State state = ST_SETUP;
int  kcal = 100;
long remainingSteps = 0;
bool sensorOK = false;
unsigned long servoOffAt = 0, ledBlinkUntil = 0;
unsigned long waitStart = 0;
unsigned long lastSample = 0, lastLcd = 0;
long lastSaved = 0;
int  sensorFails = 0;

void lcdLine(uint8_t row, const char *txt) {
  char buf[17]; snprintf(buf, sizeof buf, "%-16s", txt);
  lcd.setCursor(0, row); lcd.print(buf);
}

void moveServo(int angle) {
  if (!bolt.attached()) bolt.attach(PIN_SERVO, 500, 2400);
  bolt.write(angle);
  servoOffAt = millis() + 900;                
}

void saveState() {
  prefs.putInt("state", (int)state); prefs.putLong("rem", remainingSteps); prefs.putInt("kcal", kcal);
  lastSaved = remainingSteps;
}

void setLeds() {
  digitalWrite(PIN_LED_RED,   state == ST_LOCKED ? HIGH : LOW);
  digitalWrite(PIN_LED_GREEN, state == ST_LOCKED ? LOW  : HIGH);
}

void scanI2C() {                               
  Serial.println("I2C scan:");
  int n = 0;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { Serial.print("  0x"); Serial.println(a, HEX); n++; }
  }
  if (!n) Serial.println("  nothing found - check MPU6050 wiring");
}

bool tryInitSensor() {
  Wire.beginTransmission(0x68);
  if (Wire.endTransmission() != 0) return false;   
  mpu.initialize();                                
  delay(100);
  int16_t ax, ay, az;
  mpu.getAcceleration(&ax, &ay, &az);
  return !(ax == 0 && ay == 0 && az == 0);
}

bool readMagG(float &g) {
  int16_t ax, ay, az;
  mpu.getAcceleration(&ax, &ay, &az);
  if (ax == 0 && ay == 0 && az == 0) return false;
  float x = ax / 16384.0f, y = ay / 16384.0f, z = az / 16384.0f;  
  g = sqrtf(x * x + y * y + z * z);
  return true;
}

int8_t readEncoder() {                         
  static uint8_t prev = 0; static int8_t acc = 0;
  static const int8_t tbl[16] = {0,-1,1,0, 1,0,0,-1, -1,0,0,1, 0,1,-1,0};
  uint8_t cur = (digitalRead(PIN_ENC_A) << 1) | digitalRead(PIN_ENC_B);
  prev = ((prev << 2) | cur) & 0x0F;
  acc += tbl[prev];
  if (acc >= 4)  { acc = 0; return  1; }
  if (acc <= -4) { acc = 0; return -1; }
  return 0;
}

bool btnShort = false; unsigned long btnHeld = 0;
void readButton(unsigned long now) {           
  static bool down = false; static unsigned long t0 = 0, lastChange = 0;
  bool raw = digitalRead(PIN_ENC_BTN) == LOW;
  btnShort = false;
  if (raw != down && now - lastChange > 30) {
    lastChange = now;
    if (raw) { down = true; t0 = now; }
    else { down = false; if (now - t0 < 1500) btnShort = true; }
  }
  btnHeld = down ? now - t0 : 0;
}

int detectSteps(float mag, unsigned long now) { 
  static float filt = 1.0f, base = 1.0f, pk = 0;
  static bool armed = true, peaking = false;
  static int pkN = 0, consec = 0;
  static unsigned long lastStep = 0, crossT = 0, prevIv = 0;
  filt = (1 - LP_ALPHA) * filt + LP_ALPHA * mag;
  base = 0.995f * base + 0.005f * filt;
  float hp = filt - base;
  int add = 0;
#if CAL_MODE
  Serial.printf("%.3f,%.3f\n", mag - base, hp);
#endif
  if (peaking) {
    pk = fmaxf(pk, fabsf(mag - base));
    if (++pkN >= 4) {                        
      peaking = false;
      if (pk > MAX_PEAK) { consec = 0; prevIv = 0; lastStep = crossT; }  
      else {
        unsigned long iv = crossT - lastStep;
        bool inRange = (lastStep != 0 && iv <= MAX_GAP_MS);
        bool regular = (prevIv == 0) || (fabsf((float)iv - (float)prevIv) <= REGULARITY * prevIv);
        if (inRange && regular) consec++; else consec = 1;     
        prevIv = inRange ? iv : 0;
        lastStep = crossT;
        if (consec == CONSEC_NEEDED) add = CONSEC_NEEDED;      
        else if (consec > CONSEC_NEEDED) add = 1;
      }
    }
  } else {
    if (hp < LO_THRESH) armed = true;
    if (armed && hp > HI_THRESH && now - lastStep >= MIN_GAP_MS) {
      armed = false; peaking = true; pkN = 0; pk = fabsf(mag - base); crossT = now;
    }
  }
  if (consec > 0 && now - lastStep > MAX_GAP_MS + 200) { consec = 0; prevIv = 0; }
  return add;
}

void enterSetup() { state = ST_SETUP; moveServo(SERVO_UNLOCKED); setLeds(); saveState(); lcd.clear(); }

void startLock() {
  remainingSteps = constrain((long)(kcal * STEPS_PER_KCAL), 1L, MAX_STEPS);
  moveServo(SERVO_LOCKED); state = ST_LOCKED; sensorFails = 0;
  setLeds(); saveState(); lcd.clear();
}

void unlockNow() {
  remainingSteps = 0; moveServo(SERVO_UNLOCKED); state = ST_UNLOCKED; setLeds(); saveState();
  lcd.clear(); lcdLine(0, "UNLOCKED! Enjoy"); lcdLine(1, "Knob = new snack");
  for (int i = 0; i < 6; i++) {               
    digitalWrite(PIN_LED_GREEN, i % 2); digitalWrite(PIN_LED_RED, !(i % 2)); delay(120);
  }
  setLeds();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_ENC_A, INPUT_PULLUP); pinMode(PIN_ENC_B, INPUT_PULLUP); pinMode(PIN_ENC_BTN, INPUT_PULLUP);
  pinMode(PIN_LED_RED, OUTPUT); pinMode(PIN_LED_GREEN, OUTPUT);
  bolt.setPeriodHertz(50);

  Wire.begin(PIN_SDA, PIN_SCL); Wire.setClock(100000);
  delay(500);                                 
  lcd.init(); lcd.backlight();
  scanI2C();
  sensorOK = tryInitSensor();
  Serial.println(sensorOK ? "MPU6050 OK" : "MPU6050 NOT FOUND");

  prefs.begin("snack", false);
  state = (State)prefs.getInt("state", (int)ST_SETUP);
  remainingSteps = prefs.getLong("rem", 0);
  kcal = prefs.getInt("kcal", 100);
  lastSaved = remainingSteps;
  if (state == ST_WAIT_CLOSE) state = ST_SETUP;
  if (state == ST_LOCKED && remainingSteps > 0) moveServo(SERVO_LOCKED);
  else { if (state == ST_LOCKED) state = ST_UNLOCKED; moveServo(SERVO_UNLOCKED); }
  setLeds();

  lcd.clear(); lcdLine(0, "Snack Safe");
  lcdLine(1, sensorOK ? "Walk for snacks!" : "MPU6050 missing!");
  delay(1500); lcd.clear();
}

void loop() {
  unsigned long now = millis();
  if (servoOffAt && now > servoOffAt) { bolt.detach(); servoOffAt = 0; }
  if (ledBlinkUntil && now > ledBlinkUntil) { ledBlinkUntil = 0; setLeds(); }   
  readButton(now);
  int8_t enc = readEncoder();
  char buf[24];

  switch (state) {
    case ST_SETUP:
      if (enc) { kcal = constrain(kcal + enc * KCAL_STEP, KCAL_MIN, KCAL_MAX); lastLcd = 0; }
      if (now - lastLcd > 150) {
        lastLcd = now;
        lcdLine(0, "Snack calories:");
        snprintf(buf, sizeof buf, "%dkcal=%ldstep", kcal, constrain((long)(kcal * STEPS_PER_KCAL), 1L, MAX_STEPS));
        lcdLine(1, buf);
      }
      if (btnShort) {
        if (!sensorOK) sensorOK = tryInitSensor();          
        if (!sensorOK) { lcd.clear(); lcdLine(0, "MPU6050 missing"); lcdLine(1, "Check wiring"); delay(2000); lcd.clear(); }
        else { state = ST_WAIT_CLOSE; waitStart = now; lcd.clear(); }
      }
      break;

    case ST_WAIT_CLOSE: {                                   
      if (btnShort) { enterSetup(); break; }                
      long left = LOCK_DELAY_S - (long)((now - waitStart) / 1000);
      snprintf(buf, sizeof buf, "Locking in %lds", left < 0 ? 0 : left);
      lcdLine(0, "Close the lid!"); lcdLine(1, buf);
      digitalWrite(PIN_LED_RED, (now / 250) % 2);           
      if (now - waitStart >= (unsigned long)LOCK_DELAY_S * 1000UL) startLock();
      break;
    }

    case ST_LOCKED:
      if (now - lastSample >= 20) {                        
        lastSample = now;
        float mag;
        if (readMagG(mag)) {
          sensorFails = 0;
          int add = detectSteps(mag, now);
          if (add) {
            remainingSteps -= add;
            digitalWrite(PIN_LED_RED, LOW); ledBlinkUntil = now + 60;     
            if (remainingSteps <= 0) { unlockNow(); break; }
            if (lastSaved - remainingSteps >= 25) saveState();            
          }
        } else if (sensorFails < 1000) sensorFails++;
      }
      if (now - lastLcd > 250) {
        lastLcd = now;
        if (sensorFails > 100) { lcdLine(0, "SENSOR ERROR!"); lcdLine(1, "hold knob 15s"); }
        else {
          lcdLine(0, "LOCKED. Steps:");
          snprintf(buf, sizeof buf, "%ld to go", remainingSteps);
          lcdLine(1, buf);
        }
      }
      if (ALLOW_OVERRIDE && btnHeld > OVERRIDE_HOLD_MS) unlockNow();      
      break;

    case ST_UNLOCKED:
      if (btnShort) enterSetup();
      break;
  }
}
