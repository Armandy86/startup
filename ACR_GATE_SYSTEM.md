# 🎯 ACR1281U + Arduino Gate System - Complete Guide

## ✅ **System Status**

Your system is now fully integrated:

```
🔄 RFID Flow:
┌─────────────────┐
│  ACR1281U-C1    │ ← Tap ID Card
│  (PC-connected) │
└────────┬────────┘
         │ USB
         ▼
┌─────────────────┐
│  Python Bridge  │ ← Reads UID via pyscard
│ acr_gate_bridge │
└────┬───────┬────┘
     │       │
     │       └──────┐ Serial
     │              ▼
     │       ┌─────────────┐
     │       │   Arduino   │ ← Opens gate/servo
     │       │  (Gate/LED) │
     │       └─────────────┘
     │
     ▼ HTTP
┌─────────────────┐
│  FastAPI Backend│ ← Checks user in database
│  (localhost:8000)│
└────────┬────────┘
         │ WebSocket
         ▼
┌─────────────────┐
│  React Frontend │ ← Shows success/user name
│  (localhost:3000)│
└─────────────────┘
```

---

## 🚀 **Quick Start**

### **Step 1: Start Backend**
```bash
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
```

### **Step 2: Start Frontend**
```bash
cd /Users/armandybollozos/Desktop/startupmac/frontend
npm start &
```

### **Step 3: Start ACR + Arduino Bridge**
```bash
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
python acr_gate_bridge.py
```

### **Step 4: Tap Your ID Card!**
- Tap your registered RFID card on the ACR1281U
- ✅ **Dashboard shows:** User name + photo
- ✅ **Arduino:** Gate opens + Green LED
- ❌ **Unknown card:** Red LED blinks

---

## 📋 **What Happens When You Tap a Card?**

### **✅ Registered Card (Success):**
```
1. 🆔 ACR1281U reads card UID (e.g., "7FC916E7")
2. 📡 Bridge queries backend: GET /users/by-rfid/7FC916E7
3. ✅ Backend finds user in database
4. 📤 Bridge sends to Arduino: "SUCCESS" → Green LED
5. 🚪 Bridge sends to Arduino: "OPEN_GATE" → Servo opens
6. 📱 Backend broadcasts to frontend: User name + photo displayed
7. ⏱️  Gate auto-closes after 3 seconds
```

### **❌ Unknown Card (Fail):**
```
1. 🆔 ACR1281U reads card UID
2. 📡 Bridge queries backend
3. ❌ Backend: User not found
4. 📤 Bridge sends to Arduino: "FAIL" → Red LED blinks
5. 🚪 Gate stays closed
6. 📱 Dashboard shows: "Unknown card"
```

---

## 🎛️ **Hardware Connections**

### **ACR1281U-C1 (RFID Reader):**
- Connected to: **PC via USB**
- No Arduino connection needed
- Auto-detected by pyscard library

### **Arduino (Gate Controller):**
- Connected to: **PC via USB Serial**
- Port: `/dev/cu.usbserial-140` (auto-detected)
- Controls:
  - **Servo** (Pin 9) - Gate open/close
  - **Green LED** (Pin 5) - Success indicator
  - **Red LED** (Pin 4) - Fail indicator

---

## 🔧 **Configuration**

### **Update Arduino Port (if needed):**
Edit `acr_gate_bridge.py`:
```python
ARDUINO_PORT = "/dev/cu.usbserial-140"  # Change this
```

To find your Arduino port:
```bash
ls /dev/cu.* | grep usb
```

### **Update Backend URL (if needed):**
```python
BACKEND_URL = "http://localhost:8000"  # Change if backend is on different host
```

---

## 📊 **Bridge Script Features**

The `acr_gate_bridge.py` script includes:

✅ **Auto-detection:**
- Finds ACR1281U reader automatically
- Auto-detects Arduino port
- Tests backend connection on startup

✅ **Error Handling:**
- Handles disconnected readers
- Retries on backend timeout
- Graceful shutdown with Ctrl+C

✅ **Duplicate Prevention:**
- 2-second cooldown between same card reads
- Prevents accidental double-taps

✅ **Real-time Status:**
- Shows Arduino responses (gate open/close)
- Displays user info on successful scan
- Logs all events with timestamps

---

## 🐛 **Troubleshooting**

### **❌ "No RFID readers found"**
**Solution:**
```bash
# Check if ACR1281U is detected
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
python -c "from smartcard.System import readers; print(readers())"

# Should show: ACS ACR1281U
```

If not detected:
- Unplug and replug USB cable
- Check System Preferences → Security & Privacy → USB permissions

---

### **❌ "Failed to connect to Arduino"**
**Solution:**
```bash
# Find Arduino port
ls /dev/cu.* | grep usb

# Test Arduino connection
python test_gate.py
```

Make sure:
- Arduino is plugged in via USB
- Arduino Serial Monitor is **closed**
- No other program is using the port

---

### **❌ "Backend not reachable"**
**Solution:**
```bash
# Check if backend is running
curl http://localhost:8000/connection_test

# If not running, start it:
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
```

---

### **❌ Dashboard doesn't show user name**
**Possible causes:**
1. Frontend not connected to backend WebSocket
2. User not registered in database

**Solution:**
```bash
# Check frontend console (F12) for WebSocket errors

# Verify user is registered:
curl http://localhost:8000/get_users
```

---

### **❌ Gate opens but LED doesn't light**
**Cause:** Arduino wiring issue

**Solution:**
Check Arduino connections:
- Green LED: Pin 5 → LED → 220Ω resistor → GND
- Red LED: Pin 4 → LED → 220Ω resistor → GND

Test LEDs separately:
```bash
python test_gate.py
# Choose option 1 (Open Gate) - Green LED should light
```

---

## 📝 **Useful Commands**

### **Start everything in one terminal:**
```bash
# Terminal 1: Backend
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Frontend
cd /Users/armandybollozos/Desktop/startupmac/frontend
npm start

# Terminal 3: ACR Bridge
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
python acr_gate_bridge.py
```

### **Check all services:**
```bash
# Backend
lsof -i:8000

# Frontend
lsof -i:3000

# Arduino
ls -la /dev/cu.usbserial-*

# RFID Reader
python -c "from smartcard.System import readers; print(readers())"
```

### **View logs:**
```bash
# Backend logs
tail -f /tmp/backend_direct.log

# Bridge logs
# (Shows in terminal where acr_gate_bridge.py is running)
```

### **Test individual components:**
```bash
# Test ACR1281U reader
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
python rfid_scanner.py

# Test Arduino gate
python test_gate.py

# Test backend API
curl http://localhost:8000/users/by-rfid/7FC916E7
```

---

## 🎓 **How to Register New Users**

1. **Open dashboard:** http://localhost:3000
2. Click **"Register New Student/Staff"**
3. Fill in details:
   - Full Name
   - ID Number
   - Department
   - Role (Student/Staff)
   - Upload photo
4. Click **"Assign RFID Card"**
5. **Run the ACR bridge** if not already running
6. **Tap the card** on ACR1281U
7. Click **"Register"**
8. ✅ **Done!** User is now registered

---

## 🔄 **System Flow Diagram**

```
┌─────────────────────────────────────────────────────────────┐
│                    USER TAPS CARD                           │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
        ┌──────────────────────────┐
        │   ACR1281U Reader        │
        │   Reads UID: 7FC916E7    │
        └──────────┬───────────────┘
                   │
                   ▼
        ┌──────────────────────────┐
        │  Python Bridge Script    │
        │  acr_gate_bridge.py      │
        └───┬──────────────┬───────┘
            │              │
            │ HTTP GET     │ Serial
            ▼              ▼
    ┌──────────────┐  ┌──────────────┐
    │   Backend    │  │   Arduino    │
    │   Database   │  │  Gate/LED    │
    └──────┬───────┘  └──────┬───────┘
           │                 │
           │ User found?     │ SUCCESS
           ▼                 ▼
    ┌──────────────┐  ┌──────────────┐
    │ ✅ YES       │  │ Green LED ON │
    │ → Return     │  │ Gate OPENS   │
    │   user data  │  └──────────────┘
    └──────┬───────┘
           │ WebSocket
           ▼
    ┌──────────────┐
    │   Frontend   │
    │   Dashboard  │
    │ Shows name+  │
    │   photo      │
    └──────────────┘
```

---

## ✅ **System Checklist**

Before running, make sure:

- [ ] **XAMPP MySQL** is running
- [ ] **Backend** is running (port 8000)
- [ ] **Frontend** is running (port 3000)
- [ ] **ACR1281U** is plugged in (check `readers()`)
- [ ] **Arduino** is plugged in (check `/dev/cu.usbserial-*`)
- [ ] **At least one user** is registered with RFID

---

## 📞 **Need Help?**

### **Check system status:**
```bash
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
python -c "
from smartcard.System import readers
import serial.tools.list_ports
import requests

print('📊 System Status:')
print(f'✅ RFID Readers: {len(readers())}')
print(f'✅ USB Ports: {len(list(serial.tools.list_ports.comports()))}')
try:
    r = requests.get('http://localhost:8000/connection_test', timeout=2)
    print('✅ Backend: Running')
except:
    print('❌ Backend: Not running')
"
```

### **View all registered users:**
```bash
curl http://localhost:8000/get_users | python3 -m json.tool
```

---

## 🎉 **You're All Set!**

Your ACR1281U + Arduino gate system is ready!

**To start using it:**
1. Start backend + frontend (if not running)
2. Run `python acr_gate_bridge.py`
3. Tap your ID card
4. Watch the magic happen! ✨

**Dashboard will show:**
- ✅ User's name
- ✅ User's photo
- ✅ Success message
- ✅ Entry logged in database

**Arduino will:**
- ✅ Light up green LED
- ✅ Open the gate/servo
- ✅ Auto-close after 3 seconds

🚀 **Happy scanning!**

