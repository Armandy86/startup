#!/usr/bin/env python3
"""
Simple Arduino Bridge Runner - Auto-configured for macOS
"""

import sys
import os

# Force the Arduino port
os.environ['ARDUINO_PORT'] = '/dev/cu.usbserial-120'

# Import and modify the bridge
from arduino_serial_bridge import ArduinoSerialBridge
import asyncio

def main():
    print("=" * 60)
    print("🚀 Starting Arduino Serial Bridge")
    print("=" * 60)
    print(f"Arduino Port: /dev/cu.usbserial-120")
    print(f"Backend URL: http://localhost:8000")
    print("=" * 60)
    
    bridge = ArduinoSerialBridge()
    # Force the port
    bridge.arduino_port = '/dev/cu.usbserial-120'
    
    try:
        print("\n▶️  Starting bridge...\n")
        asyncio.run(bridge.run())
    except KeyboardInterrupt:
        print("\n\n⏹️  Bridge stopped")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

