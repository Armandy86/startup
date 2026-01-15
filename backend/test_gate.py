#!/usr/bin/env python3
"""
Simple Gate Test Script
Tests if Arduino gate/servo is connected and working
"""

import serial
import serial.tools.list_ports
import time

def find_arduino_port():
    """Find Arduino COM port"""
    print("🔍 Searching for Arduino...")
    ports = serial.tools.list_ports.comports()
    
    # First, look for obvious Arduino ports (CH340, USB Serial, etc.)
    for port in ports:
        # Skip COM1 (often reserved/system port)
        if port.device.upper() == 'COM1':
            continue
        # Prioritize ports with Arduino-specific identifiers
        desc_lower = port.description.lower()
        if any(keyword in desc_lower for keyword in ['ch340', 'arduino', 'usb serial', 'usb-serial', 'usbserial']):
            print(f"✅ Found Arduino on {port.device}: {port.description}")
            return port.device
    
    # Check for macOS USB serial ports
    for port in ports:
        if 'cu.usbserial' in port.device.lower():
            print(f"✅ Found Arduino on {port.device}: {port.description}")
            return port.device
    
    # If no obvious Arduino found, list all ports (except COM1) for user selection
    available_ports = [p for p in ports if p.device.upper() != 'COM1']
    
    if available_ports:
        print("\n📋 Available COM ports (excluding COM1):")
        for i, port in enumerate(available_ports, 1):
            print(f"  {i}. {port.device} - {port.description}")
        
        try:
            choice = int(input("\nEnter port number (or 0 to exit): "))
            if choice == 0:
                return None
            if 1 <= choice <= len(available_ports):
                return available_ports[choice - 1].device
        except (ValueError, IndexError):
            pass
    
    print("❌ No Arduino found.")
    return None

def test_gate(port_name):
    """Test gate open/close"""
    try:
        print(f"\n🔌 Connecting to Arduino on {port_name}...")
        ser = serial.Serial(port_name, 115200, timeout=2)
        time.sleep(2)  # Wait for Arduino to initialize
        
        # Clear buffer
        ser.reset_input_buffer()
        
        print("✅ Connected to Arduino!")
        print("\n" + "="*50)
        print("GATE TEST")
        print("="*50)
        
        while True:
            print("\nOptions:")
            print("  1. Open Gate")
            print("  2. Close Gate")
            print("  3. Test Sequence (Open → Wait → Close)")
            print("  4. Exit")
            
            choice = input("\nEnter choice (1-4): ").strip()
            
            if choice == "1":
                print("\n🚪 Sending OPEN_GATE command...")
                ser.write(b"OPEN_GATE\n")
                time.sleep(0.5)
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if response:
                    print(f"   Arduino: {response}")
                print("✅ Gate should be OPEN now")
                
            elif choice == "2":
                print("\n🚪 Sending CLOSE_GATE command...")
                ser.write(b"CLOSE_GATE\n")
                time.sleep(0.5)
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if response:
                    print(f"   Arduino: {response}")
                print("✅ Gate should be CLOSED now")
                
            elif choice == "3":
                print("\n🔄 Testing gate sequence...")
                print("  1. Opening gate...")
                ser.write(b"OPEN_GATE\n")
                time.sleep(1)
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if response:
                    print(f"     Arduino: {response}")
                
                print("  2. Waiting 3 seconds...")
                time.sleep(3)
                
                print("  3. Closing gate...")
                ser.write(b"CLOSE_GATE\n")
                time.sleep(1)
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if response:
                    print(f"     Arduino: {response}")
                
                print("✅ Test sequence complete!")
                
            elif choice == "4":
                print("\n👋 Exiting...")
                break
            else:
                print("❌ Invalid choice. Please enter 1-4.")
        
        ser.close()
        print("✅ Connection closed")
        
    except serial.SerialException as e:
        print(f"❌ Serial error: {e}")
        print("   Make sure:")
        print("   - Arduino is connected via USB")
        print("   - No other program is using the COM port")
        print("   - Arduino Serial Monitor is closed")
    except KeyboardInterrupt:
        print("\n\n👋 Test interrupted by user")
        if 'ser' in locals():
            ser.close()
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════╗
║           Arduino Gate Test Tool                         ║
║           Tests servo/gate connection                    ║
╚══════════════════════════════════════════════════════════╝
    """)
    
    port = find_arduino_port()
    if port:
        test_gate(port)
    else:
        print("\n❌ Could not find Arduino. Exiting.")

