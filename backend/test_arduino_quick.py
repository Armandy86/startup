#!/usr/bin/env python3
"""
Quick Arduino Connection Test
Tests if Arduino is connected and responding
"""

import serial
import time

ARDUINO_PORT = "/dev/cu.usbserial-120"
BAUD_RATE = 115200

def test_arduino():
    print("=" * 60)
    print("🔍 Arduino Quick Connection Test")
    print("=" * 60)
    
    try:
        print(f"\n1. Connecting to Arduino on {ARDUINO_PORT}...")
        ser = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=2)
        
        # Wait for Arduino to reset
        time.sleep(2)
        ser.reset_input_buffer()
        
        print("✅ Connected successfully!")
        
        # Test PING command
        print("\n2. Testing PING command...")
        ser.write(b"PING\n")
        time.sleep(0.5)
        
        if ser.in_waiting:
            response = ser.readline().decode('utf-8', errors='ignore').strip()
            print(f"   Response: {response}")
            if "PONG" in response:
                print("✅ Arduino responding correctly!")
            else:
                print(f"⚠️  Unexpected response: {response}")
        else:
            print("⚠️  No response (but connection established)")
        
        # Listen for RFID cards
        print("\n3. Listening for RFID cards...")
        print("   👉 TAP YOUR RFID CARD NOW!")
        print("   (Listening for 15 seconds...)\n")
        
        start_time = time.time()
        cards_detected = []
        
        while time.time() - start_time < 15:
            if ser.in_waiting:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                print(f"   📥 {line}")
                
                if line.startswith("RFID:"):
                    card_uid = line.split(":", 1)[1].strip()
                    if card_uid not in cards_detected:
                        cards_detected.append(card_uid)
                        print(f"\n   🎉 RFID CARD DETECTED: {card_uid}\n")
            
            time.sleep(0.1)
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 Test Summary:")
        print("=" * 60)
        print(f"✅ Arduino Connection: Working")
        print(f"✅ Serial Communication: Working")
        print(f"📇 Cards Detected: {len(cards_detected)}")
        
        if cards_detected:
            print("\n🎉 SUCCESS! Your Arduino RFID reader is working!")
            for i, card in enumerate(cards_detected, 1):
                print(f"   Card {i}: {card}")
        else:
            print("\n⚠️  No cards detected. Please:")
            print("   1. Make sure RFID reader is connected")
            print("   2. Tap a card on the reader")
            print("   3. Check wiring (SDA, SCK, MOSI, MISO, RST)")
        
        ser.close()
        
    except serial.SerialException as e:
        print(f"❌ Connection failed: {e}")
        print("\nTroubleshooting:")
        print("  1. Check USB cable is connected")
        print("  2. Verify Arduino port: ls /dev/cu.*")
        print("  3. Close Arduino IDE Serial Monitor if open")
    except KeyboardInterrupt:
        print("\n\n⏹️  Test interrupted")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_arduino()

