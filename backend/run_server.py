#!/usr/bin/env python3
"""
Server startup script for laptop-to-Raspberry Pi connection
This script runs the FastAPI server on all network interfaces

Run with the backend virtualenv (not .doc_venv):
  cd backend && source .venv/bin/activate && python run_server.py
"""

import os
import socket
import subprocess
import sys

try:
    import uvicorn
except ModuleNotFoundError:
    print(
        "\n❌ uvicorn is not installed in this Python environment.\n\n"
        "Use the backend venv (do not use .doc_venv):\n"
        "  cd backend\n"
        "  python3 -m venv .venv          # one-time setup\n"
        "  source .venv/bin/activate      # macOS/Linux\n"
        "  pip install -r requirements.txt\n"
        "  python run_server.py\n"
    )
    sys.exit(1)

def get_local_ip():
    """Get the local IP address of this machine"""
    try:
        # Connect to a remote address to determine local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception:
        return "127.0.0.1"

def check_port_availability(port):
    """Check if a port is available"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('', port))
            return True
    except OSError:
        return False

def main():
    # Configuration
    PORT = 8000
    HOST = "0.0.0.0"  # Listen on all network interfaces
    
    # Get local IP for display
    local_ip = get_local_ip()
    
    print("=" * 60)
    print("🚀 FACE RECOGNITION SERVER STARTUP")
    print("=" * 60)
    print(f"📱 Local IP Address: {local_ip}")
    print(f"🌐 Server will be accessible at:")
    print(f"   • http://{local_ip}:{PORT}")
    print(f"   • http://localhost:{PORT}")
    print(f"   • http://127.0.0.1:{PORT}")
    print()
    print("📋 For Raspberry Pi connection:")
    print(f"   • Use IP: {local_ip}")
    print(f"   • Port: {PORT}")
    print("=" * 60)
    
    # Check if port is available
    if not check_port_availability(PORT):
        print(f"❌ ERROR: Port {PORT} is already in use!")
        print("   Please stop any existing server or change the port.")
        sys.exit(1)
    
    print(f"✅ Port {PORT} is available")
    print("🚀 Starting server...")
    print("=" * 60)
    
    try:
        # Start the FastAPI server
        uvicorn.run(
            "main:app",
            host=HOST,
            port=PORT,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Error starting server: {e}")

if __name__ == "__main__":
    main()
