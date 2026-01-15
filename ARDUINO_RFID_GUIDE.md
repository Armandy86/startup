# 🎯 Arduino RFID System - Complete Guide

## ✅ Current Status

### Working:
- ✅ Backend server running on port 8000
- ✅ Frontend running on port 3000  
- ✅ Arduino connected on `/dev/cu.usbserial-120`
- ✅ Arduino code uploaded and responding
- ✅ MySQL database connected
- ✅ Login system working (admin / password123)

---

## 🚀 How to Use RFID System

### Step 1: Start the Arduino Bridge

The bridge connects your Arduino RFID reader to the backend server.

**Option A: Run in a new terminal (recommended for testing)**
```bash
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
python arduino_serial_bridge.py
```

**Option B: Run in background**
```bash
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
nohup python arduino_serial_bridge.py > /tmp/arduino_bridge.log 2>&1 &

# View logs:
tail -f /tmp/arduino_bridge.log
```

### Step 2: Register RFID Cards to Users

Before cards can work, you need to assign them to users.

**Method 1: Using the Registration Tool** (easiest)
```bash
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
python register_rfid_card.py
```

Follow the prompts:
1. Enter the RFID card UID (shown when you tap it)
2. Enter the user's full name
3. Done!

**Method 2: Through the Web Interface**
1. Login to frontend (http://localhost:3000)
2. Go to "Register User" page
3. Click "Assign RFID Card" button
4. Tap your card on the reader
5. Fill in user details
6. Submit

### Step 3: Test RFID Card Tapping

Once the bridge is running:

1. **Go to the frontend** (http://localhost:3000)
2. **Make sure you're logged in** (admin / password123)
3. **Tap an RFID card** on your Arduino reader

**What should happen:**
- 🟢 Green LED blinks on Arduino (card detected)
- 💻 Frontend shows card UID
- 👤 If card is registered, user info appears
- 🚪 Servo opens if face recognition passes (if enabled)

---

## 🔍 Testing RFID Detection

### Quick Test (Without Full System)

Run this test to see if cards are being read:

```bash
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
python test_arduino_quick.py
```

Then **tap your card** - it should show the UID like: `RFID: A1B2C3D4`

---

## 📋 RFID Card Management Commands

### View all registered cards:
```bash
cd backend
source ../venv/bin/activate
python register_rfid_card.py
# Select option 2 (View registered cards)
```

### Register a new card:
```bash
cd backend
source ../venv/bin/activate
python register_rfid_card.py
# Select option 1 (Register new card)
```

### Remove card registration:
```bash
cd backend
source ../venv/bin/activate
python register_rfid_card.py
# Select option 3 (Remove registration)
```

---

## 🔧 Troubleshooting

### Card not detected when tapped?

1. **Check RFID wiring:**
   - SDA → Pin 10
   - SCK → Pin 13
   - MOSI → Pin 11
   - MISO → Pin 12
   - RST → Pin 8
   - 3.3V → 3.3V
   - GND → GND

2. **Test Arduino directly:**
   ```bash
   python test_arduino_quick.py
   # Tap card when prompted
   ```

3. **Check if bridge is running:**
   ```bash
   ps aux | grep arduino_serial_bridge
   ```

### "User not found" when tapping card?

The card isn't registered yet. Register it:
```bash
python register_rfid_card.py
```

### Servo not moving?

1. **Check servo wiring:**
   - Signal (Orange) → Pin 9
   - VCC (Red) → 5V
   - GND (Brown) → GND

2. **Test servo manually:**
   Open Arduino Serial Monitor and type:
   - `OPEN_GATE` - Servo should move to 0°
   - `CLOSE_GATE` - Servo should move to 90°

### LEDs not working?

1. **Check LED wiring:**
   - Red LED → Pin 4 → 220Ω resistor → GND
   - Green LED → Pin 5 → 220Ω resistor → GND
   - **Note:** Long leg (+) to Arduino pin, short leg (-) to resistor

2. **Check LED polarity** - LEDs only work in one direction

---

## 📊 System Architecture

```
RFID Card Tap
      ↓
Arduino (RC522 + Servo + LEDs)
      ↓ (USB Serial)
Arduino Serial Bridge (Python)
      ↓ (WebSocket)
Backend Server (FastAPI)
      ↓ (HTTP/WebSocket)
Frontend (React)
      ↓
User sees card info
```

---

## 🎯 Expected Behavior

### When you tap a registered card:

1. **Arduino:**
   - 🟢 Green LED blinks twice (card detected)
   - 📡 Sends UID to bridge via serial

2. **Bridge:**
   - 📥 Receives UID from Arduino
   - 🔍 Queries backend for user
   - 📤 Sends to WebSocket

3. **Backend:**
   - 🔍 Looks up user by RFID UID
   - ✅ Returns user data if found
   - ❌ Returns "not found" if unregistered

4. **Frontend:**
   - 💻 Shows user info (name, ID, department)
   - 📸 Loads user photo
   - 🎉 Success notification

5. **Arduino (on success):**
   - 🟢 Green LED turns ON
   - 🚪 Servo opens gate (moves to 0°)
   - ⏱️ Waits 3 seconds
   - 🔴 Red LED turns ON
   - 🚪 Servo closes gate (moves to 90°)

---

## 🚀 Quick Start Checklist

- [ ] Backend running (http://localhost:8000)
- [ ] Frontend running (http://localhost:3000)
- [ ] Arduino connected (`/dev/cu.usbserial-120`)
- [ ] Arduino code uploaded
- [ ] Arduino bridge started (`python arduino_serial_bridge.py`)
- [ ] At least one RFID card registered
- [ ] RFID reader wired correctly
- [ ] Servo and LEDs connected

---

## 📞 Need Help?

Run diagnostics:
```bash
# Test Arduino connection
python test_arduino_quick.py

# Check backend RFID endpoint
curl http://localhost:8000/rfid/status

# View registered cards
python register_rfid_card.py
```

---

**You're all set! Start the bridge and tap your card! 🎉**

