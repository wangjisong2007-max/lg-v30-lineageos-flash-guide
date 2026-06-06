"""
Directly associate WinUSB driver with the LG LAF interface via registry.
This bypasses the need for signed INF files.
"""
import ctypes
from ctypes import wintypes
import subprocess
import sys
import os

assert ctypes.windll.shell32.IsUserAnAdmin(), "Must run as admin!"

MI_02_PATH = r'SYSTEM\CurrentControlSet\Enum\USB\VID_1004&PID_633A&MI_02\7&1AD748E0&0&0002'

print("=== Registry WinUSB Association ===")

# Open the device's registry key
advapi32 = ctypes.windll.advapi32
kernel32 = ctypes.windll.kernel32

HKEY_LOCAL_MACHINE = 0x80000002
KEY_READ = 0x20019
KEY_WRITE = 0x20006
KEY_ALL_ACCESS = 0xF003F

# First read current settings
key = wintypes.HKEY()
result = advapi32.RegOpenKeyExW(HKEY_LOCAL_MACHINE, MI_02_PATH, 0, KEY_READ | KEY_WRITE, ctypes.byref(key))
if result != 0:
    print(f"Failed to open registry key: {result}")
    # Try to enumerate subkeys of the USB VID_1004&PID_633A&MI_02 path
    parent_path = r'SYSTEM\CurrentControlSet\Enum\USB\VID_1004&PID_633A&MI_02'
    parent_key = wintypes.HKEY()
    result = advapi32.RegOpenKeyExW(HKEY_LOCAL_MACHINE, parent_path, 0, KEY_READ, ctypes.byref(parent_key))
    if result == 0:
        idx = 0
        while True:
            name_buf = ctypes.create_unicode_buffer(256)
            name_len = wintypes.DWORD(256)
            ret = advapi32.RegEnumKeyExW(parent_key, idx, name_buf, ctypes.byref(name_len),
                                         None, None, None, None)
            if ret != 0:
                break
            print(f"  Subkey: {name_buf.value}")
            idx += 1
        advapi32.RegCloseKey(parent_key)
    sys.exit(1)

print(f"Opened: {MI_02_PATH}")

# Read current values
def read_value(key, name):
    try:
        name_w = name if isinstance(name, str) else name
        data_type = wintypes.DWORD()
        # First query size
        size = wintypes.DWORD()
        advapi32.RegQueryValueExW(key, name_w, None, ctypes.byref(data_type), None, ctypes.byref(size))
        buf = ctypes.create_string_buffer(size.value)
        advapi32.RegQueryValueExW(key, name_w, None, ctypes.byref(data_type), buf, ctypes.byref(size))
        if data_type.value == 1:  # REG_SZ
            return buf.value.decode('utf-16-le', errors='replace').rstrip('\x00')
        elif data_type.value == 7:  # REG_MULTI_SZ
            raw = buf.raw[:size.value]
            return [s for s in raw.decode('utf-16-le').split('\x00') if s]
        else:
            return buf.raw[:size.value].hex()
    except Exception as e:
        return f"Error: {e}"

print("\nCurrent registry values:")
for val_name in ['HardwareID', 'CompatibleIDs', 'Service', 'ClassGUID', 'Driver']:
    val = read_value(key, val_name)
    print(f"  {val_name}: {val}")

# Write WinUSB configuration
print("\nWriting WinUSB configuration...")

def set_value(key, name, value, reg_type=1):
    """reg_type: 1=REG_SZ, 7=REG_MULTI_SZ"""
    if isinstance(value, str):
        data = (value + '\x00').encode('utf-16-le')
    elif isinstance(value, list):
        data = ('\x00'.join(value) + '\x00\x00').encode('utf-16-le')
        reg_type = 7
    else:
        data = value

    result = advapi32.RegSetValueExW(
        key, name, 0, reg_type,
        data, len(data)
    )
    if result == 0:
        print(f"  Set {name} OK")
    else:
        print(f"  Set {name} failed: {result}")

# Set Service to WinUSB
set_value(key, 'Service', 'WinUSB')

# Add USB\MS_COMP_WINUSB to CompatibleIDs if not present
compat_ids = read_value(key, 'CompatibleIDs')
if isinstance(compat_ids, list):
    if 'USB\\MS_COMP_WINUSB' not in compat_ids:
        compat_ids.insert(0, 'USB\\MS_COMP_WINUSB')
        set_value(key, 'CompatibleIDs', compat_ids)
    else:
        print("  CompatibleIDs already contains MS_COMP_WINUSB")

# Set DeviceInterfaceGUID
set_value(key, 'DeviceInterfaceGUID', '{D78C43E2-0B7C-4EC7-9A2E-7F7D3E2B4F12}')

advapi32.RegCloseKey(key)

# Now rescan for hardware changes
print("\nRescanning for hardware changes...")
# Use CM_Reenumerate_DevNode or just trigger a device rescan

# Try to use devcon-style rescan via PnP
result = subprocess.run([
    'powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command',
    """
Write-Host 'Rescanning devices...'
$dev = Get-PnpDevice -InstanceId 'USB\\VID_1004&PID_633A&MI_02\\7&1AD748E0&0&0002' -ErrorAction SilentlyContinue
if ($dev) {
    Write-Host "Current status: $($dev.Status)"
    # Try to disable and re-enable to trigger driver reload
    Write-Host 'Disabling device...'
    Disable-PnpDevice -InstanceId $dev.InstanceId -Confirm:$false -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    Write-Host 'Re-enabling device...'
    Enable-PnpDevice -InstanceId $dev.InstanceId -Confirm:$false -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3

    $dev2 = Get-PnpDevice -InstanceId 'USB\\VID_1004&PID_633A&MI_02\\7&1AD748E0&0&0002' -ErrorAction SilentlyContinue
    Write-Host "New status: $($dev2.Status)"
    Write-Host "New driver: $((Get-PnpDeviceProperty -InstanceId $dev2.InstanceId -KeyName 'DEVPKEY_Device_Service').Data)"
}
"""
], capture_output=True, text=True, timeout=30)
print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr[:500])

# Now try lglaf.py
print("\n=== Trying lglaf.py after registry modification ===")
import usb.core
import usb.util
import usb.backend.libusb1

dll_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libusb-1.0.dll')
backend = usb.backend.libusb1.get_backend(find_library=lambda x: dll_path)
dev = usb.core.find(idVendor=0x1004, idProduct=0x633a, backend=backend)

if dev:
    print("Device found via pyusb!")
    for cfg in dev:
        for intf in cfg:
            if intf.bInterfaceClass == 0xff:
                print(f"  Trying interface {intf.bInterfaceNumber}...")
                try:
                    if dev.is_kernel_driver_active(intf.bInterfaceNumber):
                        dev.detach_kernel_driver(intf.bInterfaceNumber)
                        print("    Detached kernel driver")
                except Exception as e:
                    print(f"    Detach: {e}")
                try:
                    usb.util.claim_interface(dev, intf.bInterfaceNumber)
                    print(f"    CLAIMED!")

                    # We can now send LAF commands!
                    ep_in = None
                    ep_out = None
                    for ep in intf:
                        ep_dir = usb.util.endpoint_direction(ep.bEndpointAddress)
                        if ep_dir == usb.util.ENDPOINT_IN:
                            ep_in = ep.bEndpointAddress
                        else:
                            ep_out = ep.bEndpointAddress
                    print(f"    Endpoints: IN=0x{ep_in:02x} OUT=0x{ep_out:02x}")

                    # Send EXEC reboot recovery
                    import struct, time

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
                    time.sleep(0.2)

                    try:
                        resp = dev.read(ep_in, 0x4000, timeout=3000)
                        if hasattr(resp, 'tobytes'):
                            data = resp.tobytes()
                        else:
                            data = resp
                        print(f"    HELO Response: {data[:32].hex()}")

                        # EXEC reboot recovery
                        cmd_body = b'reboot recovery\x00'
                        exec_req = make_request('EXEC', args=[struct.pack('<I', 1)], body=cmd_body)
                        dev.write(ep_out, exec_req)
                        print("    Sent EXEC reboot recovery")
                        time.sleep(0.3)

                        resp = dev.read(ep_in, 0x4000, timeout=3000)
                        if hasattr(resp, 'tobytes'):
                            data = resp.tobytes()
                        else:
                            data = resp
                        print(f"    EXEC Response: {data[:64].hex()}")

                        # RSET - reboot
                        rset_req = make_request('RSET')
                        dev.write(ep_out, rset_req)
                        print("    Sent RSET (reboot)")

                        print("\n*** PHONE SHOULD REBOOT NOW! ***")
                        usb.util.release_interface(dev, intf.bInterfaceNumber)
                        usb.util.dispose_resources(dev)
                        sys.exit(0)

                    except Exception as e:
                        print(f"    Communication error: {e}")
                        usb.util.release_interface(dev, intf.bInterfaceNumber)

                except Exception as e:
                    print(f"    Claim failed: {e}")
else:
    print("Device not found!")
