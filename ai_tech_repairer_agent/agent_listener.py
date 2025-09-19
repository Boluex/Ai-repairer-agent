#!/usr/bin/env python3
"""
AI Repair Agent - Lightweight client for remote repair sessions
Handles token input, system info, file picker, and reconnects
"""

import json
import os
import subprocess
import requests
import platform
import time
import sys
import os
from tkinter import Tk
from tkinter.filedialog import askopenfilename

# --- CONFIG ---
SERVER_URL = "http://your-ngrok-url.ngrok.io"  # Replace with your ngrok URL later
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
PLAN_FILE = os.path.join(AGENT_DIR, "action_plan.json")
SESSION_FILE = os.path.join(AGENT_DIR, "session.json")



def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def get_system_info():
    """Collect basic system info to send to server"""
    return {
        "os": platform.system(),
        "arch": platform.machine(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count()
    }

def prompt_tokens():
    """Ask user to enter service token and Chrome RDP code"""
    print("\n" + "="*50)
    print("       🤖 AI TECH REPAIRER AGENT v1.0")
    print("="*50)

    token = input("\nEnter your 8-digit service token (e.g., ABCD-EFGH): ").strip()
    rdp_code = input("Enter Chrome Remote Desktop code (12 digits): ").strip()

    if not token or not rdp_code:
        print("❌ Both tokens are required.")
        return prompt_tokens()  # Retry

    return token, rdp_code

def load_or_request_session():
    """Load saved session or create new one"""
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, 'r') as f:
                session = json.load(f)
            print(f"✅ Loaded previous session for {session.get('email', 'User')}")
            return session
        except Exception as e:
            print(f"⚠️ Could not load session: {e}")

    # Otherwise, start fresh
    token, rdp_code = prompt_tokens()

    # Simulate getting issue from website export or fallback input
    issue = "User did not provide issue"  # In real version, read from web export
    email = input("Enter your email (for session tracking): ").strip()

    session = {
        "token": token,
        "rdp_code": rdp_code,
        "email": email,
        "issue": issue,
        "connected_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    # Save session
    try:
        with open(SESSION_FILE, 'w') as f:
            json.dump(session, f, indent=2)
        print("💾 Session saved locally.")
    except Exception as e:
        print(f"⚠️ Could not save session: {e}")

    return session

def send_handshake(session):
    """Send initial connection data to server"""
    try:
        payload = {
            "token": session["token"],
            "rdp_code": session["rdp_code"],
            "email": session["email"],
            "issue": session["issue"],
            "system": get_system_info(),
            "connected_at": session["connected_at"]
        }
        res = requests.post(f"{SERVER_URL}/session/start", json=payload, timeout=10)
        if res.status_code == 200:
            print("✅ Connected to technician. Waiting for repair plan...")
            return True
        else:
            print(f"❌ Server rejected connection: {res.text}")
            return False
    except requests.exceptions.ConnectionError:
        print("📡 Connection failed: Unable to reach server. Check internet or URL.")
        return False
    except Exception as e:
        print(f"❌ Connection error: {e}")
        return False

def request_installer_path():
    """Open native file explorer to select installer"""
    print("📁 Installer path required...")
    Tk().withdraw()  # Hide root window
    path = askopenfilename(
        title="Select Software Installer",
        filetypes=[
            ("Executables", "*.exe *.sh *.deb *.run"),
            ("All Files", "*.*")
        ]
    )
    if path:
        print(f"✅ Selected: {path}")
        try:
            requests.post(f"{SERVER_URL}/installer-path", json={
                "token": json.load(open(SESSION_FILE))["token"],
                "path": path
            })
            print("📤 Installer path sent to technician.")
        except Exception as e:
            print(f"⚠️ Failed to send path: {e}")
    else:
        print("🚫 No file selected.")
    return path

def poll_for_plan():
    """Check every few seconds for a repair plan"""
    print("⏳ Waiting for repair plan from technician...")
    while True:
        if os.path.exists(PLAN_FILE):
            print("📥 Repair plan received. Executing with Rust...")

            # ✅ Use resource_path() to locate rust_executor
            rust_executable = resource_path("rust_executor/rust_executor")
            
            # On Windows, add .exe extension
            if sys.platform == "win32":
                rust_executable += ".exe"

            # Now run it
            result = subprocess.run(
                [rust_executable, "--command", "execute"],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                print("✅ Troubleshooting complete!")
            else:
                print("🔧 Some steps failed. Technician may take over.")
                print(result.stdout)
                if result.stderr:
                    print("❌ Errors:", result.stderr)
            break
        time.sleep(5)

def handle_rdp_reconnect(session):
    """Allow user to update RDP code if connection drops"""
    print("\n🔁 Chrome Remote Desktop disconnected.")
    print("💡 You can reconnect without losing your session.")

    retry = input("Regenerate RDP code and re-enter? [Y/n]: ").lower() in ('', 'y', 'yes')
    if not retry:
        return False

    new_rdp = input("Enter new 12-digit RDP code: ").strip()
    if not new_rdp or len(new_rdp.replace(" ", "")) != 12:
        print("❌ Invalid RDP code. Must be 12 digits.")
        return handle_rdp_reconnect(session)

    session["rdp_code"] = new_rdp
    try:
        res = requests.post(f"{SERVER_URL}/update-rdp-code", json={
            "token": session["token"],
            "rdp_code": new_rdp
        })
        if res.status_code == 200:
            print("✅ New RDP code updated. Technician can reconnect.")
            return True
        else:
            print("❌ Update failed:", res.text)
            return False
    except Exception as e:
        print("❌ Connection error:", str(e))
        return False

def main():
    print("🤖 Starting AI Tech Repair Agent...")

    # Load or create session
    session = load_or_request_session()

    # Try to connect
    connected = send_handshake(session)
    if not connected:
        # Offer reconnect loop
        while True:
            action = input("\n🔄 Retry connection, reconnect RDP, or quit? [R/t/q]: ").lower()
            if action == 'q':
                print("👋 Exiting agent.")
                return
            elif action == 't':
                if handle_rdp_reconnect(session):
                    # Try handshake again
                    if send_handshake(session):
                        break
            else:
                if send_handshake(session):
                    break
            time.sleep(3)

    # Wait for plan
    poll_for_plan()

    # Final message
    print("\n" + "✅" * 30)
    print("   All tasks completed. You may close this window.")
    print("   Thank you for using AI Tech Repairer!")
    print("✅" * 30)

if __name__ == "__main__":
    main()