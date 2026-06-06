"""
Script to send 'reboot recovery' via LAF protocol.
Requests admin elevation automatically.
"""
import ctypes
import sys
import struct
import os

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run_as_admin():
    """Re-run this script with admin privileges"""
    ctypes.windll.shell32.ShellExecuteW(
        None,
        "runas",
        sys.executable,
        " ".join([f'"{a}"' for a in sys.argv]),
        None,
        1  # SW_SHOWNORMAL
    )

if not is_admin():
    print("Requesting admin elevation...")
    run_as_admin()
    sys.exit(0)

print("Admin OK. Opening COM3...")

# Try to open COM3 with admin rights
try:
    f = open(r'\\.\COM3', 'r+b', buffering=0)
    print("COM3 opened!")

    # Send LAF HELO command
    # LAF frame: 4-byte command + 4-byte arg count + args + body
    HELO = b'HELO'
    # Simple HELO: just the command
    pkt = HELO + struct.pack('<I', 0)
    f.write(pkt)
    f.flush()
    print("Sent HELO")

    # Read response
    import time
    time.sleep(0.1)
    resp = f.read(1024)
    print(f"Response: {resp.hex() if resp else 'none'}")

    # Send EXEC command: "EXEC" + 1 arg + length + command string
    cmd = b'reboot recovery\x00'
    EXEC = b'EXEC'
    # 1 argument (the command string)
    pkt = EXEC + struct.pack('<I', 1) + struct.pack('<I', len(cmd)) + cmd
    f.write(pkt)
    f.flush()
    print(f"Sent EXEC: reboot recovery")

    time.sleep(0.2)
    resp = f.read(1024)
    print(f"Response: {resp[:100].hex() if resp else 'none'}")

    # Send RSET (reboot)
    RSET = b'RSET'
    pkt = RSET + struct.pack('<I', 0)
    f.write(pkt)
    f.flush()
    print("Sent RSET")

    f.close()
    print("Done. Phone should reboot to recovery.")

except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
