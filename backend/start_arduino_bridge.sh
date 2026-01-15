#!/bin/bash
# Start Arduino Serial Bridge for RFID

cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate

echo "Starting Arduino Serial Bridge..."
echo "Arduino detected on: /dev/cu.usbserial-120"
echo ""

# Run the bridge
python arduino_serial_bridge.py

