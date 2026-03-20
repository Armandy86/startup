#include <SPI.h>
#include <MFRC522.h>
#include <Servo.h>
#include <U8g2lib.h>
#include <Wire.h>
#include <math.h>

// -------------------- OLED Setup --------------------
U8G2_SH1106_128X64_NONAME_1_HW_I2C u8g2(U8G2_R0); // Page buffer mode
float t = 0;
unsigned long lastOLEDUpdate = 0;
const unsigned long OLED_INTERVAL = 30;  // ms between frames

// -------------------- OLED Message Display --------------------
bool showingMessage = false;
unsigned long messageStartTime = 0;
const unsigned long MESSAGE_DURATION = 3000;
char displayName[32] = "";
char displayStatus[12] = "";  // "SUCCESS" or "DENIED"

// -------------------- RFID + Servo Setup --------------------
#define RST_PIN         8
#define SS_PIN          10
#define SERVO_PIN       9
#define LED_RED         4
#define LED_GREEN       5
#define BUTTON_PIN      7

#define SERVO_CLOSED    90
#define SERVO_OPEN      0

#define GATE_OPEN_TIME  1500
#define CARD_COOLDOWN   1500   // increased to 1.5s to avoid double-reads

MFRC522 rfid(SS_PIN, RST_PIN);
Servo gateServo;

char lastCardUID[32] = "";
unsigned long lastCardTime = 0;
bool gateOpen = false;
unsigned long gateOpenTime = 0;

// -------------------- Non-blocking LED Blink State --------------------
// Replaces ALL delay()-based LED functions
struct BlinkState {
  int pin;
  int totalBlinks;
  int blinksDone;
  int delayMs;
  bool ledOn;
  unsigned long lastToggle;
  bool active;
  bool endHigh;   // leave LED HIGH when done?
} blink;

void startBlink(int pin, int times, int delayMs, bool endHigh) {
  blink.pin       = pin;
  blink.totalBlinks = times * 2;  // each blink = 1 ON + 1 OFF
  blink.blinksDone = 0;
  blink.delayMs   = delayMs;
  blink.ledOn     = false;
  blink.lastToggle = millis();
  blink.active    = true;
  blink.endHigh   = endHigh;
  digitalWrite(pin, LOW);  // start low
}

void updateBlink() {
  if (!blink.active) return;
  if (millis() - blink.lastToggle < (unsigned long)blink.delayMs) return;

  blink.lastToggle = millis();
  blink.ledOn = !blink.ledOn;
  digitalWrite(blink.pin, blink.ledOn ? HIGH : LOW);
  blink.blinksDone++;

  if (blink.blinksDone >= blink.totalBlinks) {
    blink.active = false;
    digitalWrite(blink.pin, blink.endHigh ? HIGH : LOW);
  }
}

// -------------------- Serial Command Buffer --------------------
// Replaces readStringUntil() which can block for 1000ms on bad data
#define CMD_BUF_SIZE 64
char cmdBuf[CMD_BUF_SIZE];
int cmdBufLen = 0;

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(100);   // CRITICAL: short timeout prevents loop lockup

  // Don't use while(!Serial) — it locks Arduino if USB hiccups
  // Just a tiny delay so host can open port
  delay(200);

  // RFID & Servo
  SPI.begin();
  rfid.PCD_Init();
  gateServo.attach(SERVO_PIN);
  gateServo.write(SERVO_CLOSED);

  pinMode(LED_RED, OUTPUT);
  pinMode(LED_GREEN, OUTPUT);
  pinMode(BUTTON_PIN, INPUT_PULLUP);

  digitalWrite(LED_RED, HIGH);
  digitalWrite(LED_GREEN, LOW);

  // Init blink state
  blink.active = false;

  // OLED
  u8g2.begin();

  // Clear serial buffer of any startup noise
  while (Serial.available()) Serial.read();

  Serial.println("=== System Ready ===");
}

// -------------------- Main Loop --------------------
void loop() {
  unsigned long currentMillis = millis();

  // Reset t every ~6 minutes to prevent float precision decay
  if (t > 1200.0f) t = 0.0f;

  // 1) OLED update (non-blocking)
  if (currentMillis - lastOLEDUpdate >= OLED_INTERVAL) {
    lastOLEDUpdate = currentMillis;
    updateOLED();
  }

  // 2) Non-blocking LED blink tick
  updateBlink();

  // 3) Serial commands (non-blocking, character-by-character)
  checkSerialCommands();

  // 4) Gate auto-close timer
  checkGateTimer();

  // 5) RFID card read
  if (rfid.PICC_IsNewCardPresent() && rfid.PICC_ReadCardSerial()) {
    if (currentMillis - lastCardTime > CARD_COOLDOWN) {
      char cardUID[32];
      buildCardUID(cardUID);

      // Only send if different card OR cooldown elapsed
      if (strcmp(cardUID, lastCardUID) != 0 || (currentMillis - lastCardTime) > (CARD_COOLDOWN * 3)) {
        strncpy(lastCardUID, cardUID, sizeof(lastCardUID) - 1);
        lastCardTime = currentMillis;

        Serial.print("RFID:");
        Serial.println(cardUID);

        // Non-blocking green blink (2x, 80ms, leave LOW)
        startBlink(LED_GREEN, 2, 80, false);
      }
    }
    rfid.PICC_HaltA();
    rfid.PCD_StopCrypto1();
  }
}

// -------------------- OLED Animation --------------------
void updateOLED() {
  if (showingMessage && (millis() - messageStartTime > MESSAGE_DURATION)) {
    showingMessage = false;
  }

  if (showingMessage) {
    showMessageOLED();
  } else {
    showIdleOLED();
  }
}

void showIdleOLED() {
  t += 0.2f;

  u8g2.firstPage();
  do {
    for (int x = 0; x < 128; x++) {
      int y1 = 32 + (int)(20.0f * sinf((x * 0.15f) + t));
      int y2 = 32 + (int)(20.0f * cosf((x * 0.10f) + t * 1.3f));
      u8g2.drawPixel(x, y1);
      u8g2.drawPixel(x, y1 + 1);
      u8g2.drawPixel(x, y2);
    }
    u8g2.setFont(u8g2_font_ncenB08_tr);
    u8g2.drawStr(20 + (int)(30.0f * sinf(t * 0.5f)), 10, "HUMBA SA KALAHA");
  } while (u8g2.nextPage());
}

void showMessageOLED() {
  u8g2.firstPage();
  do {
    u8g2.drawFrame(0, 0, 128, 64);

    if (strcmp(displayStatus, "SUCCESS") == 0) {
      u8g2.setFont(u8g2_font_ncenB10_tr);
      int sw = u8g2.getStrWidth("SUCCESS");
      u8g2.drawStr((128 - sw) / 2, 16, "SUCCESS");
    } else {
      u8g2.setFont(u8g2_font_ncenB08_tr);
      int sw = u8g2.getStrWidth("ACCESS DENIED");
      u8g2.drawStr((128 - sw) / 2, 16, "ACCESS DENIED");
    }

    u8g2.drawHLine(10, 22, 108);

    if (strlen(displayName) > 16) {
      u8g2.setFont(u8g2_font_6x10_tr);
    } else {
      u8g2.setFont(u8g2_font_ncenB08_tr);
    }
    int nw = u8g2.getStrWidth(displayName);
    u8g2.drawStr((128 - nw) / 2, 40, displayName);

    u8g2.setFont(u8g2_font_5x7_tr);
    if (strcmp(displayStatus, "SUCCESS") == 0) {
      int bw = u8g2.getStrWidth("Welcome!");
      u8g2.drawStr((128 - bw) / 2, 58, "Welcome!");
    } else {
      int bw = u8g2.getStrWidth("Face and ID mismatch");
      u8g2.drawStr((128 - bw) / 2, 58, "Face and ID mismatch");
    }
  } while (u8g2.nextPage());
}

void showOLEDMessage(const char* name, const char* status) {
  strncpy(displayName, name, sizeof(displayName) - 1);
  displayName[sizeof(displayName) - 1] = '\0';
  strncpy(displayStatus, status, sizeof(displayStatus) - 1);
  displayStatus[sizeof(displayStatus) - 1] = '\0';
  showingMessage = true;
  messageStartTime = millis();
}

// -------------------- RFID / Gate Functions --------------------
void buildCardUID(char* buf) {
  buf[0] = '\0';
  for (byte i = 0; i < rfid.uid.size; i++) {
    char hex[3];
    if (rfid.uid.uidByte[i] < 0x10) strcat(buf, "0");
    snprintf(hex, sizeof(hex), "%X", rfid.uid.uidByte[i]);
    strcat(buf, hex);
  }
}

// -------------------- Non-blocking Serial Command Reader --------------------
void checkSerialCommands() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();

    if (c == '\n' || c == '\r') {
      if (cmdBufLen > 0) {
        cmdBuf[cmdBufLen] = '\0';
        processCommand(cmdBuf);
        cmdBufLen = 0;
      }
    } else {
      if (cmdBufLen < CMD_BUF_SIZE - 1) {
        cmdBuf[cmdBufLen++] = c;
      } else {
        // Buffer overflow - discard and reset
        cmdBufLen = 0;
      }
    }
  }
}

void processCommand(const char* command) {
  if (strcmp(command, "OPEN_GATE") == 0) {
    openGate();
  }
  else if (strcmp(command, "CLOSE_GATE") == 0) {
    closeGate();
  }
  else if (strncmp(command, "SUCCESS:", 8) == 0) {
    showOLEDMessage(command + 8, "SUCCESS");
    showSuccess();
  }
  else if (strcmp(command, "SUCCESS") == 0) {
    showSuccess();
  }
  else if (strncmp(command, "FAIL:", 5) == 0) {
    showOLEDMessage(command + 5, "DENIED");
    showFail();
  }
  else if (strcmp(command, "FAIL") == 0) {
    showOLEDMessage("Unknown", "DENIED");
    showFail();
  }
  else if (strcmp(command, "PING") == 0) {
    Serial.println("PONG");
  }
  else if (strcmp(command, "STATUS") == 0) {
    sendStatus();
  }
  else {
    Serial.print("UNKNOWN_COMMAND:");
    Serial.println(command);
  }
}

void openGate() {
  // Cancel any running blink first
  blink.active = false;
  digitalWrite(LED_RED, LOW);
  digitalWrite(LED_GREEN, HIGH);
  gateServo.write(SERVO_OPEN);
  gateOpen = true;
  gateOpenTime = millis();
}

void closeGate() {
  blink.active = false;
  digitalWrite(LED_GREEN, LOW);
  digitalWrite(LED_RED, HIGH);
  gateServo.write(SERVO_CLOSED);
  gateOpen = false;
}

void checkGateTimer() {
  if (gateOpen && (millis() - gateOpenTime > GATE_OPEN_TIME)) closeGate();
}

// Non-blocking: schedules 3 fast red blinks, leaves LED HIGH when done
void showSuccess() { openGate(); }

void showFail() {
  // Turn green off, start 3x red blink (150ms), leave HIGH at end
  digitalWrite(LED_GREEN, LOW);
  startBlink(LED_RED, 3, 150, true);
}

void sendStatus() {
  Serial.print("STATUS:");
  Serial.print("GATE=");
  Serial.print(gateOpen ? "OPEN" : "CLOSED");
  Serial.print(",LAST_CARD=");
  Serial.print(lastCardUID);
  Serial.print(",UPTIME=");
  Serial.println(millis() / 1000);
}
