#!/bin/bash
# Monitor ACR Gate Bridge Status

echo "========================================================================"
echo "🔍 ACR + Arduino Gate Bridge - Status Monitor"
echo "========================================================================"
echo ""

# Check if bridge is running
if ps aux | grep -v grep | grep acr_gate_bridge.py > /dev/null; then
    echo "✅ Bridge is RUNNING"
    PID=$(ps aux | grep -v grep | grep acr_gate_bridge.py | awk '{print $2}')
    echo "   PID: $PID"
else
    echo "❌ Bridge is NOT running"
    echo ""
    echo "To start it:"
    echo "  cd /Users/armandybollozos/Desktop/startupmac/backend"
    echo "  source ../venv/bin/activate"
    echo "  python acr_gate_bridge.py"
    exit 1
fi

echo ""
echo "📊 System Status:"
echo "========================================================================"

# Check backend
if lsof -ti:8000 > /dev/null 2>&1; then
    echo "✅ Backend: Running (http://localhost:8000)"
else
    echo "❌ Backend: Not running"
fi

# Check frontend
if lsof -ti:3000 > /dev/null 2>&1; then
    echo "✅ Frontend: Running (http://localhost:3000)"
else
    echo "❌ Frontend: Not running"
fi

# Check Arduino
if ls /dev/cu.usbserial-* > /dev/null 2>&1; then
    ARDUINO_PORT=$(ls /dev/cu.usbserial-* 2>/dev/null | head -1)
    echo "✅ Arduino: Connected ($ARDUINO_PORT)"
else
    echo "❌ Arduino: Not detected"
fi

# Check ACR1281U
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate 2>/dev/null
READERS=$(python3 -c "from smartcard.System import readers; print(len(readers()))" 2>/dev/null)
if [ "$READERS" -gt "0" ]; then
    echo "✅ ACR1281U: Connected ($READERS slots detected)"
else
    echo "❌ ACR1281U: Not detected"
fi

# Check database users
USERS=$(curl -s http://localhost:8000/get_users 2>/dev/null | python3 -c "import sys, json; print(len(json.load(sys.stdin)))" 2>/dev/null)
if [ -n "$USERS" ]; then
    echo "✅ Database: $USERS user(s) registered"
else
    echo "⚠️  Database: Could not check users"
fi

echo ""
echo "========================================================================"
echo "📋 Bridge Log (last 20 lines):"
echo "========================================================================"
if [ -f /tmp/acr_bridge.log ]; then
    tail -20 /tmp/acr_bridge.log
else
    echo "⚠️  Log file not found"
fi

echo ""
echo "========================================================================"
echo "🎯 Ready to Scan!"
echo "========================================================================"
echo "👉 Tap your ID card on the ACR1281U reader"
echo "📱 Watch the dashboard at: http://localhost:3000"
echo ""
echo "To view live logs:"
echo "  tail -f /tmp/acr_bridge.log"
echo ""
echo "To stop the bridge:"
echo "  pkill -f acr_gate_bridge.py"
echo "========================================================================"

