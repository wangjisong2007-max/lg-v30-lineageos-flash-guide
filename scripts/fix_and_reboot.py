"""
Comprehensive LG V30 recovery script.
Strategy:
1. Try to use SetupAPI to temporarily disable the serial driver, freeing the LAF interface
2. Use pyusb/libusb to send LAF reboot-recovery command
3. Fall back to launching Zadig for one-time WinUSB driver install
"""
import ctypes
from ctypes import wintypes
import struct
import sys
import os
import subprocess
import time

# Verify admin
assert ctypes.windll.shell32.IsUserAnAdmin(), "Must run as admin!"
print("=== LG V30 Recovery Tool (Admin Mode) ===")

# Strategy 1: Try to access device via pyusb with libusb
print("\n--- Strategy 1: PyUSB + local libusb ---")
try:
    import usb.core
    import usb.util
    import usb.backend.libusb1

    dll_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libusb-1.0.dll')
    backend = usb.backend.libusb1.get_backend(find_library=lambda x: dll_path)
    dev = usb.core.find(idVendor=0x1004, idProduct=0x633a, backend=backend)

    if dev:
        print("Device found!")
        # Try to claim interface 2 (LAF: class=0xff)
        for cfg in dev:
            for intf in cfg:
                if intf.bInterfaceClass == 0xff:
                    print(f"  Trying to claim LAF interface {intf.bInterfaceNumber}...")
                    try:
                        # Try detach first
                        try:
                            if dev.is_kernel_driver_active(intf.bInterfaceNumber):
                                dev.detach_kernel_driver(intf.bInterfaceNumber)
                                print("    Kernel driver detached")
                        except Exception as e:
                            print(f"    Detach note: {e}")

                        usb.util.claim_interface(dev, intf.bInterfaceNumber)
                        print(f"    CLAIMED interface {intf.bInterfaceNumber}!")

                        # Now send LAF commands
                        ep_in = None
                        ep_out = None
                        for ep in intf:
                            ep_dir = usb.util.endpoint_direction(ep.bEndpointAddress)
                            if ep_dir == usb.util.ENDPOINT_IN:
                                ep_in = ep.bEndpointAddress
                            else:
                                ep_out = ep.bEndpointAddress

                        print(f"    Endpoints: IN=0x{ep_in:02x}, OUT=0x{ep_out:02x}")

                        # Send EXEC reboot recovery
                        def crc16(data):
                            crc = 0xffff
                            for byte in data:
                                crc ^= byte
                                for _ in range(8):
                                    if crc & 1:
                                        crc = (crc >> 1) ^ 0x8408
                                    else:
                                        crc >>= 1
                            return crc ^ 0xffff

                        def invert_dword(dword_bin):
                            dword = struct.unpack("<I", dword_bin)[0]
                            return struct.pack("<I", dword ^ 0xffffffff)

                        def make_request(cmd, args=[], body=b''):
                            if isinstance(cmd, str):
                                cmd = cmd.encode('ascii')
                            header = bytearray(0x20)
                            def set_header(offset, val):
                                if isinstance(val, int):
                                    val = struct.pack('<I', val)
                                header[offset:offset+4] = val
                            set_header(0, cmd)
                            for i, arg in enumerate(args[:4]):
                                set_header(4 * (i + 1), arg)
                            set_header(0x14, len(body))
                            set_header(0x1c, invert_dword(cmd))
                            header += body
                            set_header(0x18, crc16(header))
                            return bytes(header)

                        # HELO
                        hello_req = make_request('HELO', args=[struct.pack('<I', 0x1000001)])
                        dev.write(ep_out, hello_req)
                        print("    Sent HELO")
                        time.sleep(0.1)

                        resp = dev.read(ep_in, 0x4000, timeout=5000)
                        if isinstance(resp, bytes):
                            data = resp
                        else:
                            data = resp.tobytes()
                        print(f"    Response: {data[:32].hex()}")

                        # EXEC reboot recovery
                        cmd_body = b'reboot recovery\x00'
                        exec_req = make_request('EXEC', args=[struct.pack('<I', 1)], body=cmd_body)
                        dev.write(ep_out, exec_req)
                        print("    Sent EXEC reboot recovery")
                        time.sleep(0.2)

                        resp = dev.read(ep_in, 0x4000, timeout=5000)
                        if isinstance(resp, bytes):
                            data = resp
                        else:
                            data = resp.tobytes()
                        print(f"    Response: {data[:64].hex()}")

                        # RSET
                        rset_req = make_request('RSET')
                        dev.write(ep_out, rset_req)
                        print("    Sent RSET (reboot)")

                        usb.util.release_interface(dev, intf.bInterfaceNumber)
                        usb.util.dispose_resources(dev)
                        print("\n*** DONE! Phone should reboot to recovery! ***")
                        sys.exit(0)

                    except Exception as e:
                        print(f"    Failed: {e}")
                        # Continue trying other approaches

except ImportError as e:
    print(f"PyUSB not available: {e}")
except Exception as e:
    print(f"Error: {e}")

# Strategy 2: Try disabling the serial driver via SetupAPI, then retry
print("\n--- Strategy 2: Disable serial driver via SetupAPI ---")
try:
    # Use SetupAPI to disable the usbser device
    setupapi = ctypes.windll.setupapi

    # CM_Get_Device_ID_List
    # First try to find and disable the serial interface
    # Use devcon-like approach via CM APIs

    # Actually, let's use PnP via PowerShell as a simpler approach
    ps_script = '''
$ErrorActionPreference = "Stop"
# Find the COM port device (MI_00 serial interface)
$serialDev = Get-PnpDevice | Where-Object {
    $_.InstanceId -match 'USB\\\\VID_1004&PID_633A&MI_00' -and $_.Present
}
if ($serialDev) {
    Write-Host "Found serial device: $($serialDev.InstanceId) - Status: $($serialDev.Status)"
    Write-Host "Disabling serial interface..."
    Disable-PnpDevice -InstanceId $serialDev.InstanceId -Confirm:$false
    Write-Host "Serial interface disabled"
}
else {
    Write-Host "Serial device not found (may already be disabled)"
}
'''
    result = subprocess.run(
        ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', ps_script],
        capture_output=True, text=True, timeout=30
    )
    print(result.stdout)
    if result.stderr:
        print("PS errors:", result.stderr[:200])

    # Now retry lglaf.py
    print("\nRetrying lglaf.py after disabling serial driver...")
    result2 = subprocess.run(
        [sys.executable, 'lglaf.py', '--debug', '--skip-hello', '-c', 'reboot recovery'],
        capture_output=True, text=True, timeout=30,
        cwd=os.path.dirname(os.path.abspath(__file__))
    )
    print(result2.stdout)
    if result2.stderr:
        print("lglaf stderr:", result2.stderr[:500])

except Exception as e:
    print(f"SetupAPI error: {e}")

# Strategy 3: Direct COM port approach (admin mode)
print("\n--- Strategy 3: Direct COM port ---")
try:
    # Try to open COM3 with admin rights and exclusive access
    kernel32 = ctypes.windll.kernel32
    GENERIC_RW = 0x80000000 | 0x40000000
    OPEN_EXISTING = 3

    # Try different paths
    paths = [
        r'\\.\COM3',
        r'\\?\COM3',
        r'\Device\LGANDNETDIAG1',
    ]

    for path in paths:
        handle = kernel32.CreateFileW(
            path, GENERIC_RW,
            0,  # exclusive
            None, OPEN_EXISTING,
            0x80,  # FILE_FLAG_OVERLAPPED
            None
        )
        err = kernel32.GetLastError()
        if handle not in (-1, 0xFFFFFFFF):
            print(f"Opened {path}! handle={handle}")
            kernel32.CloseHandle(handle)
        else:
            print(f"Failed {path}: err={err}")

except Exception as e:
    print(f"COM error: {e}")

# Strategy 4: Launch Zadig for WinUSB driver install
print("\n--- Strategy 4: Launching Zadig ---")
print("Zadig will install WinUSB driver for the LG LAF interface.")
print("After WinUSB is installed, lglaf.py will work via USB.")
zadig_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zadig.exe')
if os.path.exists(zadig_path):
    print(f"Launching: {zadig_path}")
    subprocess.Popen([zadig_path], shell=True)
    print("In Zadig: Options -> List All Devices")
    print("Select: LG G2/G3 Download Mode (Interface 2)")
    print("Driver: WinUSB -> Replace Driver")
else:
    print("zadig.exe not found!")

print("\n=== ALL STRATEGIES ATTEMPTED ===")
print("If phone is still in Download Mode, try manual recovery key combo:")
print("1. Hold Power + Vol Down for ~10s until screen goes black")
print("2. Immediately hold Power + Vol Down again")
print("3. When LG logo appears: release Power briefly, then press Power again")
print("4. Keep Vol Down held the entire time!")
print("5. Select Yes twice -> boots into Lineage Recovery")
print("6. In recovery: Factory Reset -> Apply Update -> Apply from ADB")
print("7. On PC: adb sideload lineage-22.2-20260531-nightly-joan-signed.zip")
