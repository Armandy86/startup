#!/usr/bin/env python3
"""
ACR1281U RFID Reader + Arduino Gate Bridge
==========================================
Reads RFID cards from ACR1281U-C1, checks with backend, and opens Arduino gate
"""

import serial
import serial.tools.list_ports
import time
import requests
from rfid_scanner import RFIDScanner
import sys

# Configuration
BACKEND_URL = "http://localhost:8000"
ARDUINO_PORT = "/dev/cu.usbserial-140"  # Update if needed
ARDUINO_BAUDRATE = 115200

def log(message):
    """Print with timestamp"""
    timestamp = time.strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}", flush=True)  # Force immediate output

def find_arduino_port():
    """Auto-detect Arduino port"""
    log("🔍 Searching for Arduino...")
    ports = serial.tools.list_ports.comports()
    
    for port in ports:
        desc_lower = port.description.lower()
        device_lower = port.device.lower()
        
        # Look for USB serial devices
        if any(keyword in desc_lower or keyword in device_lower 
               for keyword in ['ch340', 'arduino', 'usb serial', 'usbserial']):
            log(f"✅ Found Arduino on {port.device}: {port.description}")
            return port.device
    
    log("❌ Arduino not found, using default port")
    return ARDUINO_PORT

def connect_arduino(port):
    """Connect to Arduino"""
    try:
        log(f"🔌 Connecting to Arduino on {port}...")
        ser = serial.Serial(port, ARDUINO_BAUDRATE, timeout=2)
        time.sleep(2)  # Wait for Arduino to initialize
        ser.reset_input_buffer()
        log("✅ Arduino connected!")
        return ser
    except serial.SerialException as e:
        log(f"❌ Failed to connect to Arduino: {e}")
        log(f"   Please check:")
        log(f"   - Arduino is connected via USB")
        log(f"   - Correct port: {port}")
        log(f"   - No other program is using the port")
        return None

def send_arduino_command(ser, command):
    """Send command to Arduino"""
    try:
        ser.write(f"{command}\n".encode())
        log(f"📤 → Arduino: {command}")
        time.sleep(0.3)
        
        # Read response
        if ser.in_waiting:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            if response:
                log(f"📥 ← Arduino: {response}")
    except Exception as e:
        log(f"❌ Error sending command: {e}")

def check_backend_connection():
    """Check if backend is running"""
    try:
        response = requests.get(f"{BACKEND_URL}/connection_test", timeout=3)
        if response.status_code == 200:
            log("✅ Backend connection OK")
            return True
    except Exception as e:
        log(f"❌ Backend not reachable: {e}")
        log(f"   Please start the backend server first!")
        return False

def process_rfid_card(ser, card_uid):
    """
    Process detected RFID card:
    1. Query backend for user
    2. If registered, open gate
    3. Update dashboard via backend
    """
    log("")
    log("=" * 70)
    log(f"🆔 RFID Card Detected: {card_uid}")
    log("=" * 70)
    
    try:
        # Query backend for user
        log(f"📡 Checking with backend...")
        response = requests.get(
            f"{BACKEND_URL}/users/by-rfid/{card_uid}",
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get('success') and data.get('user'):
                user = data['user']
                
                # User found - display info
                log("✅ USER REGISTERED!")
                log(f"   👤 Name: {user['full_name']}")
                log(f"   🆔 ID: {user['id_no']}")
                log(f"   🏢 Department: {user['department']}")
                log(f"   🎭 Role: {user['role']}")
                log("")
                
                # Send SUCCESS signal (Green LED)
                send_arduino_command(ser, "SUCCESS")
                time.sleep(0.3)
                
                # Open gate
                log("🚪 OPENING GATE...")
                send_arduino_command(ser, "OPEN_GATE")
                
                log("✅ Gate opened! Dashboard updated!")
                log("=" * 70)
                
                return True
                
            else:
                # Card not registered
                log("⚠️  CARD NOT REGISTERED")
                log(f"   Please register this card in the system")
                log("")
                
                # Send FAIL signal (Red LED)
                send_arduino_command(ser, "FAIL")
                
                log("=" * 70)
                return False
        else:
            log(f"❌ Backend error: HTTP {response.status_code}")
            send_arduino_command(ser, "FAIL")
            log("=" * 70)
            return False
            
    except requests.exceptions.Timeout:
        log(f"⏱️  Backend timeout - server too slow")
        send_arduino_command(ser, "FAIL")
        log("=" * 70)
        return False
        
    except requests.exceptions.ConnectionError:
        log(f"❌ Backend connection failed")
        log(f"   Is the backend running on {BACKEND_URL}?")
        send_arduino_command(ser, "FAIL")
        log("=" * 70)
        return False
        
    except Exception as e:
        log(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        send_arduino_command(ser, "FAIL")
        log("=" * 70)
        return False

def read_arduino_status(ser):
    """Read status messages from Arduino"""
    try:
        while ser.in_waiting:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if line:
                if line.startswith("STATUS:GATE_OPEN"):
                    log("🚪 ✅ Gate is OPEN")
                elif line.startswith("STATUS:GATE_CLOSED"):
                    log("🚪 🔒 Gate is CLOSED")
                elif "System Ready" in line:
                    log("✅ Arduino system ready")
                elif not line.startswith("RFID:"):
                    log(f"📥 Arduino: {line}")
    except Exception:
        pass

def main():
    """Main entry point"""
    log("")
    log("=" * 70)
    log("🚀 ACR1281U + Arduino Gate Bridge")
    log("=" * 70)
    log("📱 RFID Reader: ACR1281U-C1 (PC-connected)")
    log("🎛️  Arduino: Gate/Servo Control")
    log("🌐 Backend: " + BACKEND_URL)
    log("=" * 70)
    log("")
    
    # Check backend connection
    if not check_backend_connection():
        log("❌ Cannot start - backend not available")
        return 1
    
    # Find and connect to Arduino
    arduino_port = find_arduino_port()
    ser = connect_arduino(arduino_port)
    
    if not ser:
        log("❌ Cannot start - Arduino not connected")
        return 1
    
    log("")
    log("✅ All systems ready!")
    log("")
    log("=" * 70)
    log("🎯 WAITING FOR RFID CARDS...")
    log("=" * 70)
    log("👉 Tap your ID card on the ACR1281U reader")
    log("⌨️  Press Ctrl+C to stop")
    log("=" * 70)
    log("")
    
    # Create RFID scanner with callback
    def on_card_detected(card_uid):
        """Callback when card is detected"""
        process_rfid_card(ser, card_uid)
    
    rfid_scanner = RFIDScanner(on_card_detected=on_card_detected)
    
    try:
        # Start RFID scanner
        if not rfid_scanner.start_scanning():
            log("❌ Failed to start RFID scanner")
            log("   Please check:")
            log("   - ACR1281U is connected")
            log("   - pyscard is installed: pip install pyscard")
            ser.close()
            return 1
        
        # Main loop - just read Arduino status
        while True:
            read_arduino_status(ser)
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        log("")
        log("")
        log("=" * 70)
        log("⏹️  SHUTTING DOWN...")
        log("=" * 70)
        
        # Stop RFID scanner
        rfid_scanner.stop_scanning()
        
        # Close Arduino
        if ser and ser.is_open:
            ser.close()
            log("✅ Arduino disconnected")
        
        log("✅ Bridge stopped")
        log("=" * 70)
        
    except Exception as e:
        log(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        
        # Cleanup
        if 'rfid_scanner' in locals():
            rfid_scanner.stop_scanning()
        if ser and ser.is_open:
            ser.close()
        
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

