#!/usr/bin/env python3
"""
ACR1281U RFID Reader + Arduino Gate Bridge
==========================================
Reads RFID cards from ACR1281U-C1, checks with backend, and opens Arduino gate.
Industrial-grade: auto-reconnects, thread-safe, reliable for 24/7 operation.
"""

import serial
import serial.tools.list_ports
import time
import requests
import threading
import sys

from rfid_scanner import RFIDScanner

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
BACKEND_URL       = "http://localhost:8000"
ARDUINO_PORT      = "/dev/cu.usbserial-140"
ARDUINO_BAUDRATE  = 115200

BACKEND_TIMEOUT   = 5      # seconds for HTTP requests
SERIAL_TIMEOUT    = 1      # seconds for serial read timeout
RECONNECT_DELAY   = 1      # seconds between reconnect attempts (fast recovery)
MAX_RECONNECTS    = 9999   # effectively unlimited
WATCHDOG_INTERVAL = 10     # seconds between keepalive pings to Arduino

# ─────────────────────────────────────────────
# Globals
# ─────────────────────────────────────────────
serial_lock = threading.Lock()   # Prevents concurrent writes from multiple threads
arduino_port_used = ARDUINO_PORT  # Will be updated by auto-detect


def log(message):
    """Print with timestamp, always flushed immediately."""
    timestamp = time.strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}", flush=True)


# ─────────────────────────────────────────────
# Arduino Connection
# ─────────────────────────────────────────────

def find_arduino_port():
    """Auto-detect Arduino port by scanning USB serial devices."""
    ports = serial.tools.list_ports.comports()
    for port in ports:
        desc_lower  = port.description.lower()
        device_lower = port.device.lower()
        if any(kw in desc_lower or kw in device_lower
               for kw in ['ch340', 'arduino', 'usb serial', 'usbserial']):
            log(f"Found Arduino on {port.device}: {port.description}")
            return port.device
    return ARDUINO_PORT


def connect_arduino(port):
    """Open serial connection to Arduino. Returns serial object or None."""
    try:
        log(f"Connecting to Arduino on {port}...")
        ser = serial.Serial(
            port,
            ARDUINO_BAUDRATE,
            timeout=SERIAL_TIMEOUT,
            write_timeout=2       # Don't block forever on write
        )
        time.sleep(1.5)           # Reduced from 2s — enough for Arduino reset
        ser.reset_input_buffer()
        ser.reset_output_buffer()

        # Quick ping to confirm Arduino is responsive
        ser.write(b"PING\n")
        deadline = time.time() + 2.0
        while time.time() < deadline:
            if ser.in_waiting:
                resp = ser.readline().decode('utf-8', errors='ignore').strip()
                if "PONG" in resp or "System Ready" in resp:
                    log("Arduino connected and responsive!")
                    return ser
            time.sleep(0.05)

        log("Arduino connected (no PONG — still usable)")
        return ser

    except serial.SerialException as e:
        log(f"Failed to connect to Arduino: {e}")
        return None


def reconnect_arduino(current_ser):
    """Close existing connection (if any) and reconnect. Returns new serial object."""
    if current_ser:
        try:
            current_ser.close()
        except Exception:
            pass

    for attempt in range(1, MAX_RECONNECTS + 1):
        log(f"Reconnect attempt {attempt}...")
        time.sleep(RECONNECT_DELAY)
        ser = connect_arduino(arduino_port_used)
        if ser:
            log("Arduino reconnected successfully!")
            return ser
        log(f"Reconnect failed, retrying in {RECONNECT_DELAY}s...")

    return None


# ─────────────────────────────────────────────
# Arduino Communication
# ─────────────────────────────────────────────

# Shared mutable reference so send_arduino_command can trigger reconnect
_arduino_state = {"ser": None}


def send_arduino_command(command):
    """
    Thread-safe serial write to Arduino.
    Auto-reconnects if the connection is lost.
    Catches ALL exception types — never lets errors propagate to callers.
    """
    global _arduino_state

    try:
        with serial_lock:
            for attempt in range(3):
                ser = _arduino_state["ser"]
                if ser is None or not ser.is_open:
                    log("Serial not open — reconnecting...")
                    ser = reconnect_arduino(ser)
                    _arduino_state["ser"] = ser
                    if ser is None:
                        log("Could not reconnect to Arduino")
                        return

                try:
                    ser.reset_output_buffer()        # clear any stale outgoing data
                    ser.write(f"{command}\n".encode())
                    ser.flush()
                    log(f"-> Arduino: {command}")

                    # Brief wait then drain any response (non-blocking)
                    time.sleep(0.05)
                    _drain_serial(ser)
                    return

                except Exception as e:
                    # Catches SerialException, OSError, termios.error, pyscard
                    # errors, and anything else the OS or pyserial might throw.
                    log(f"Serial write error (attempt {attempt+1}/3): {e}")
                    try:
                        ser.close()
                    except Exception:
                        pass
                    _arduino_state["ser"] = None
                    time.sleep(0.2)

            log("Failed to send command after 3 attempts")

    except Exception as e:
        # Last-resort guard — should never reach here, but prevents the
        # exception from ever escaping into the rfid_scanner callback handler.
        log(f"Unexpected error in send_arduino_command: {e}")


def _drain_serial(ser):
    """Read and log any pending Arduino output without blocking."""
    try:
        while ser.in_waiting:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if line:
                log(f"<- Arduino: {line}")
    except Exception:
        pass


# ─────────────────────────────────────────────
# Backend Communication
# ─────────────────────────────────────────────

def check_backend_connection():
    """Verify backend is reachable before starting."""
    try:
        r = requests.get(f"{BACKEND_URL}/connection_test", timeout=3)
        if r.status_code == 200:
            log("Backend connection OK")
            return True
    except Exception as e:
        log(f"Backend not reachable: {e}")
    return False


# ─────────────────────────────────────────────
# RFID Card Processing
# ─────────────────────────────────────────────

# Prevent the RFID callback from processing the same card concurrently
_processing_lock = threading.Lock()


def process_rfid_card(card_uid):
    """
    Process detected RFID card with FACE VERIFICATION.
    Called from RFID scanner thread — fully thread-safe.
    """
    # Skip if another card is already being processed
    if not _processing_lock.acquire(blocking=False):
        log(f"Busy processing previous card — skipping {card_uid}")
        return

    try:
        log("")
        log("=" * 60)
        log(f"RFID Card Detected: {card_uid}")
        log("=" * 60)

        # Query backend for secure face + RFID verification
        try:
            r = requests.get(
                f"{BACKEND_URL}/verify_gate_entry/{card_uid}",
                timeout=BACKEND_TIMEOUT
            )
        except requests.exceptions.Timeout:
            log("Backend timeout — sending FAIL to Arduino")
            send_arduino_command("FAIL")
            return
        except requests.exceptions.ConnectionError:
            log(f"Backend not reachable at {BACKEND_URL} — sending FAIL")
            send_arduino_command("FAIL")
            return
        except Exception as e:
            log(f"Unexpected backend error: {e}")
            send_arduino_command("FAIL")
            return

        if r.status_code != 200:
            log(f"Backend HTTP error {r.status_code} — sending FAIL")
            send_arduino_command("FAIL")
            return

        data    = r.json()
        action  = data.get("action", "DENY")
        reason  = data.get("reason", "Unknown")
        user    = data.get("user")

        if action == "VISITOR_MODE":
            # ─── SECURITY GUARD / ADMIN CARD — VISITOR REGISTRATION MODE ───
            guard = data.get("guard", {})
            guard_name = guard.get("guard_name", "Security Guard")
            log(f"ADMIN CARD: {guard_name} — Visitor Registration Mode activated")
            # Show on OLED and beep (no gate open)
            send_arduino_command(f"SUCCESS:{guard_name}")
            log("Visitor mode active — waiting for visitor face scan on website")

        elif action == "ALLOW" and data.get("success"):
            # ─── GRANT ACCESS ───
            log(f"VERIFIED: {user['full_name']} ({user['id_no']})")
            attendance = data.get("attendance", {})
            if attendance:
                log(f"  {attendance.get('action','')} at {attendance.get('time','')}")

            send_arduino_command(f"SUCCESS:{user['full_name']}")
            time.sleep(0.15)   # short gap so Arduino processes SUCCESS before OPEN
            send_arduino_command("OPEN_GATE")
            log("Gate opened! Attendance logged!")

        else:
            # ─── DENY ACCESS ───
            log(f"ACCESS DENIED: {reason}")

            face_user = data.get("face_user")
            if face_user:
                log(f"  Face: {face_user['full_name']} | Card: {user['full_name'] if user else '?'}")
                log("  MISMATCH — face and card do not belong to the same person!")
                name = user['full_name'] if user else "Unknown"
                send_arduino_command(f"FAIL:{name}")
            elif user:
                log(f"  Card: {user['full_name']} ({user['id_no']})")
                send_arduino_command(f"FAIL:{user['full_name']}")
            else:
                send_arduino_command("FAIL")

        log("=" * 60)

    finally:
        _processing_lock.release()


# ─────────────────────────────────────────────
# Arduino Status Reader (background thread)
# ─────────────────────────────────────────────

def arduino_reader_thread():
    """
    Dedicated background thread that continuously reads from Arduino.
    Keeps the serial buffer drained and sends periodic watchdog PINGs
    so dead USB connections are detected and reconnected quickly.
    """
    last_ping_time = time.time()

    while True:
        try:
            ser = _arduino_state["ser"]
            if ser and ser.is_open:
                # ── Drain incoming data ──────────────────────────────────────
                while ser.in_waiting:
                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    if line and not line.startswith("RFID:"):
                        if "GATE_OPEN" in line:
                            log("Gate is OPEN")
                        elif "GATE_CLOSED" in line:
                            log("Gate is CLOSED")
                        elif "System Ready" in line or "PONG" in line:
                            log(f"Arduino: {line}")
                        else:
                            log(f"Arduino: {line}")

                # ── Watchdog PING ─────────────────────────────────────────────
                now = time.time()
                if now - last_ping_time >= WATCHDOG_INTERVAL:
                    last_ping_time = now
                    try:
                        ser.write(b"PING\n")
                        ser.flush()
                    except Exception as e:
                        log(f"Watchdog PING failed — marking connection dead: {e}")
                        try:
                            ser.close()
                        except Exception:
                            pass
                        _arduino_state["ser"] = None

            time.sleep(0.05)

        except (serial.SerialException, OSError):
            time.sleep(0.5)  # Wait before retrying
        except Exception:
            time.sleep(0.5)


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────

def main():
    global arduino_port_used

    log("")
    log("=" * 60)
    log("ACR1281U + Arduino Gate Bridge  [Industrial Mode]")
    log("=" * 60)
    log(f"Backend : {BACKEND_URL}")
    log(f"Baudrate: {ARDUINO_BAUDRATE}")
    log("=" * 60)
    log("")

    # Verify backend is up
    if not check_backend_connection():
        log("Cannot start — backend not available. Start the backend first.")
        return 1

    # Find & connect to Arduino
    arduino_port_used = find_arduino_port()
    ser = connect_arduino(arduino_port_used)
    if not ser:
        log("Cannot start — Arduino not connected. Check USB cable and port.")
        return 1

    _arduino_state["ser"] = ser

    # Start background reader thread (keeps serial buffer clear)
    reader = threading.Thread(target=arduino_reader_thread, daemon=True)
    reader.start()
    log("Serial reader thread started")

    log("")
    log("All systems ready!")
    log("=" * 60)
    log("Waiting for RFID cards...")
    log("Press Ctrl+C to stop")
    log("=" * 60)
    log("")

    # RFID scanner — callback is called from scanner's own thread
    rfid_scanner = RFIDScanner(on_card_detected=process_rfid_card)

    try:
        if not rfid_scanner.start_scanning():
            log("Failed to start RFID scanner")
            log("  Check: ACR1281U is connected and pyscard is installed")
            _arduino_state["ser"].close()
            return 1

        # Keep main thread alive (all work happens in threads)
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        log("")
        log("=" * 60)
        log("Shutting down...")
        log("=" * 60)
        rfid_scanner.stop_scanning()
        s = _arduino_state["ser"]
        if s and s.is_open:
            s.close()
        log("Bridge stopped cleanly.")
        log("=" * 60)

    except Exception as e:
        log(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        if "rfid_scanner" in dir():
            rfid_scanner.stop_scanning()
        s = _arduino_state["ser"]
        if s and s.is_open:
            s.close()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
