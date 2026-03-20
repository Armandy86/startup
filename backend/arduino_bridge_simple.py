#!/usr/bin/env python3
"""
Simplified Arduino Bridge - Direct RFID to Backend Connection
"""

import serial
import time
import requests
import sys

# Configuration
ARDUINO_PORT = '/dev/cu.usbserial-120'
BAUD_RATE = 115200
BACKEND_URL = "http://localhost:8000"

def log(message):
    """Print with immediate flush"""
    print(message, flush=True)

def connect_arduino():
    """Connect to Arduino"""
    try:
        log(f"🔌 Connecting to Arduino on {ARDUINO_PORT}...")
        ser = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=1)
        time.sleep(2)  # Wait for Arduino reset
        ser.reset_input_buffer()
        
        # Test connection
        ser.write(b"PING\n")
        time.sleep(0.5)
        
        if ser.in_waiting:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            if "PONG" in response:
                log("✅ Arduino connected and responding!")
            else:
                log(f"⚠️  Arduino connected (response: {response})")
        else:
            log("✅ Arduino connected!")
        
        return ser
    except Exception as e:
        log(f"❌ Connection failed: {e}")
        return None

def process_rfid_card(ser, card_uid):
    """Process detected RFID card with FACE VERIFICATION"""
    log(f"\n🆔 RFID Card Detected: {card_uid}")
    
    try:
        # Query backend for SECURE face+RFID verification
        response = requests.get(
            f"{BACKEND_URL}/verify_gate_entry/{card_uid}",
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            action = data.get('action', 'DENY')
            reason = data.get('reason', 'Unknown')
            user = data.get('user')
            
            if action == 'ALLOW' and data.get('success'):
                # Face + RFID MATCH
                log(f"✅ VERIFIED: {user['full_name']} ({user['id_no']})")
                attendance = data.get('attendance', {})
                if attendance:
                    log(f"   {attendance.get('action', '')} at {attendance.get('time', '')}")
                
                # Send success with name to Arduino (OLED display)
                success_cmd = f"SUCCESS:{user['full_name']}\n"
                ser.write(success_cmd.encode())
                log("📤 Sent SUCCESS to Arduino")
                time.sleep(0.5)
                
                # Open gate
                ser.write(b"OPEN_GATE\n")
                log("📤 Sent OPEN_GATE to Arduino")
                
                return True
            else:
                # DENIED - mismatch, no face, or unregistered card
                log(f"🚫 DENIED: {reason}")
                if user:
                    ser.write(f"FAIL:{user['full_name']}\n".encode())
                else:
                    ser.write(b"FAIL\n")
                log("📤 Sent FAIL to Arduino")
        else:
            log(f"❌ Backend error: {response.status_code}")
            ser.write(b"FAIL\n")
            
    except requests.exceptions.RequestException as e:
        log(f"❌ Backend connection error: {e}")
        log(f"   Is backend running on {BACKEND_URL}?")
        ser.write(b"FAIL\n")
    except Exception as e:
        log(f"❌ Error: {e}")
        ser.write(b"FAIL\n")
    
    return False

def main():
    log("=" * 70)
    log("🚀 Arduino Serial Bridge - Simplified Version")
    log("=" * 70)
    log(f"Arduino Port: {ARDUINO_PORT}")
    log(f"Backend URL: {BACKEND_URL}")
    log("=" * 70)
    log("")
    
    # Connect to Arduino
    ser = connect_arduino()
    if not ser:
        log("❌ Failed to connect to Arduino. Exiting.")
        return 1
    
    log("\n✅ Bridge Running! Monitoring RFID cards...\n")
    log("👉 Tap an RFID card on the reader...\n")
    
    last_card = ""
    last_card_time = 0
    
    try:
        while True:
            # Read from Arduino
            if ser.in_waiting:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                
                if line:
                    # log(f"📥 Arduino: {line}")
                    
                    # Check for RFID card
                    if line.startswith("RFID:"):
                        card_uid = line.split(":", 1)[1].strip()
                        
                        # Prevent duplicate reads (cooldown: 2 seconds)
                        current_time = time.time()
                        if card_uid != last_card or (current_time - last_card_time) > 2:
                            last_card = card_uid
                            last_card_time = current_time
                            process_rfid_card(ser, card_uid)
                        else:
                            log(f"⏭️  Skipping duplicate card read")
                    
                    elif line.startswith("STATUS:GATE_OPEN"):
                        log("🚪 Gate opened!")
                    
                    elif line.startswith("STATUS:GATE_CLOSED"):
                        log("🚪 Gate closed!")
                    
                    elif "System Ready" in line:
                        log("✅ Arduino system ready")
            
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        log("\n\n⏹️  Bridge stopped by user")
    except Exception as e:
        log(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if ser and ser.is_open:
            ser.close()
            log("🔌 Arduino disconnected")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

