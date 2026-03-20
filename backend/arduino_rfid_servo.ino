#include <SPI.h>
#include <MFRC522.h>
#include <Servo.h>
#include <U8g2lib.h>
#include <Wire.h>
#include <math.h>

// -------------------- OLED Setup --------------------
U8G2_SH1106_128X64_NONAME_1_HW_I2C u8g2(U8G2_R0); // Page buffer mode
float t = 0;  // animation time
unsigned long lastOLEDUpdate = 0;
const unsigned long OLED_INTERVAL = 30;  // ms between frames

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
#define CARD_COOLDOWN   1000

MFRC522 rfid(SS_PIN, RST_PIN);
Servo gateServo;

String lastCardUID = "";
unsigned long lastCardTime = 0;
bool gateOpen = false;
unsigned long gateOpenTime = 0;

void setup() {
  Serial.begin(115200);
  while (!Serial);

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

  // OLED
  u8g2.begin();

  Serial.println("=== System Ready ===");
}

// -------------------- Main Loop --------------------
void loop() {
  unsigned long currentMillis = millis();

  // 1️⃣ Update OLED (non-blocking)
  if (currentMillis - lastOLEDUpdate >= OLED_INTERVAL) {
    lastOLEDUpdate = currentMillis;
    updateOLED();
  }

  // 2️⃣ RFID + Gate logic
  checkSerialCommands();
  checkGateTimer();

  if (rfid.PICC_IsNewCardPresent() && rfid.PICC_ReadCardSerial()) {
    if (currentMillis - lastCardTime > CARD_COOLDOWN) {
      String cardUID = getCardUID();
      if (cardUID != lastCardUID || (currentMillis - lastCardTime) > CARD_COOLDOWN) {
        lastCardUID = cardUID;
        lastCardTime = currentMillis;

        Serial.print("RFID:");
        Serial.println(cardUID);
        blinkLED(LED_GREEN, 2, 100);
      }
    }
    rfid.PICC_HaltA();
    rfid.PCD_StopCrypto1();
  }
}

// -------------------- OLED Animation --------------------
void updateOLED() {
  t += 0.2;  // advance time

  u8g2.firstPage();
  do {
    // Trippy sine + cosine waves
    for (int x = 0; x < 128; x++) {
      float y1 = 32 + 20 * sin((x * 0.15) + t);
      float y2 = 32 + 20 * cos((x * 0.10) + t*1.3);
      u8g2.drawPixel(x, (int)y1);
      u8g2.drawPixel(x, (int)y1 + 1);
      u8g2.drawPixel(x, (int)y2);
    }
    // Moving text
    u8g2.setFont(u8g2_font_ncenB08_tr);
    u8g2.drawStr(20 + (int)(30*sin(t*0.5)), 10, "HUMBA SA KALAHA");
  } while (u8g2.nextPage());
}

// -------------------- RFID / Gate Functions --------------------
String getCardUID() {
  String uid = "";
  for (byte i = 0; i < rfid.uid.size; i++) {
    if (rfid.uid.uidByte[i] < 0x10) uid += "0";
    uid += String(rfid.uid.uidByte[i], HEX);
  }
  uid.toUpperCase();
  return uid;
}

void checkSerialCommands() {
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();
    if (command == "OPEN_GATE") openGate();
    else if (command == "CLOSE_GATE") closeGate();
    else if (command == "SUCCESS") showSuccess();
    else if (command == "FAIL") showFail();
    else if (command == "PING") Serial.println("PONG");
    else if (command == "STATUS") sendStatus();
    else {
      Serial.print("UNKNOWN_COMMAND:");
      Serial.println(command);
    }
  }
}

void openGate() {
  digitalWrite(LED_RED, LOW);
  digitalWrite(LED_GREEN, HIGH);
  gateServo.write(SERVO_OPEN);
  gateOpen = true;
  gateOpenTime = millis();
}

void closeGate() {
  digitalWrite(LED_GREEN, LOW);
  digitalWrite(LED_RED, HIGH);
  gateServo.write(SERVO_CLOSED);
  gateOpen = false;
}

void checkGateTimer() {
  if (gateOpen && (millis() - gateOpenTime > GATE_OPEN_TIME)) closeGate();
}

void showSuccess() { openGate(); }

void showFail() {
  digitalWrite(LED_GREEN, LOW);
  for (int i=0;i<3;i++){
    digitalWrite(LED_RED,HIGH); delay(150);
    digitalWrite(LED_RED,LOW); delay(150);
  }
  digitalWrite(LED_RED,HIGH);
}

void blinkLED(int pin,int times,int delayMs){
  for(int i=0;i<times;i++){
    digitalWrite(pin,HIGH); delay(delayMs);
    digitalWrite(pin,LOW); delay(delayMs);
  }
}

void sendStatus(){
  Serial.print("STATUS:");
  Serial.print("GATE=");
  Serial.print(gateOpen?"OPEN":"CLOSED");
  Serial.print(",LAST_CARD=");
  Serial.print(lastCardUID);
  Serial.print(",UPTIME=");
  Serial.println(millis()/1000);
}