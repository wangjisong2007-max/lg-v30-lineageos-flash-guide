"""
Force USB device re-enumeration using CM_Request_Device_Eject.
This is equivalent to unplugging/replugging the USB cable.
After re-enumeration, the WinUSB driver we set up via registry should load properly.
"""
import ctypes
from ctypes import wintypes
import subprocess
import sys
import time

assert ctypes.windll.shell32.IsUserAnAdmin(), "Must run as admin!"

cfgmgr32 = ctypes.windll.cfgmgr32
setupapi = ctypes.windll.setupapi
kernel32 = ctypes.windll.kernel32

# Constants
CM_LOCATE_DEVNODE_NORMAL = 0
CM_REENUMERATE_NORMAL = 0
CM_REENUMERATE_RETRY_INSTALLATION = 1

print("=== USB Device Re-enumeration ===")

# First, find the device instance handle for the parent composite device
# The MI_02 is a child of the composite device
# Device instance ID: USB\VID_1004&PID_633A\LGH932XXXXXXX

device_id = r'USB\VID_1004&PID_633A\LGH932XXXXXXX'
print(f"Device: {device_id}")

# Get device instance handle
devinst = wintypes.DWORD()
result = cfgmgr32.CM_Locate_DevNodeW(
    ctypes.byref(devinst),
    device_id,
    CM_LOCATE_DEVNODE_NORMAL
)
print(f"CM_Locate_DevNode: result={result}, devinst={devinst.value}")

if result != 0:
    print(f"Error: {result}")
    # Try with MI_02 child instance
    device_id2 = r'USB\VID_1004&PID_633A&MI_02\7&1AD748E0&0&0002'
    result2 = cfgmgr32.CM_Locate_DevNodeW(
        ctypes.byref(devinst),
        device_id2,
        CM_LOCATE_DEVNODE_NORMAL
    )
    print(f"CM_Locate_DevNode (MI_02): result={result2}, devinst={devinst.value}")

if result == 0 or result2 == 0:
    # Now re-enumerate the device
    print("\nRequesting device re-enumeration...")
    result = cfgmgr32.CM_Reenumerate_DevNode(
        devinst,
        CM_REENUMERATE_RETRY_INSTALLATION
    )
    print(f"CM_Reenumerate_DevNode: result={result}")

    if result == 0:
        print("Re-enumeration requested successfully!")
        print("Waiting for device to reconnect...")
        time.sleep(5)

        # Now try to communicate via pyusb
        print("\nRetrying pyusb with libusb...")
        import usb.core
        import usb.util
        import usb.backend.libusb1
        import os

        dll_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libusb-1.0.dll')
        backend = usb.backend.libusb1.get_backend(find_library=lambda x: dll_path)

        # Try a few times as device may still be initializing
        for attempt in range(5):
            print(f"\nAttempt {attempt + 1}...")
            time.sleep(2)
            try:
                dev = usb.core.find(idVendor=0x1004, idProduct=0x633a, backend=backend)
                if dev:
                    print("Device found!")
                    for cfg in dev:
                        for intf in cfg:
                            if intf.bInterfaceClass == 0xff:
                                print(f"  IF {intf.bInterfaceNumber}: class=0xff")
                                try:
                                    if dev.is_kernel_driver_active(intf.bInterfaceNumber):
                                        dev.detach_kernel_driver(intf.bInterfaceNumber)
                                        print("    Detached kernel driver")
                                except Exception as e:
                                    print(f"    Detach: {e}")
                                try:
                                    usb.util.claim_interface(dev, intf.bInterfaceNumber)
                                    print(f"    CLAIMED!")

                                    # SEND LAF COMMANDS
                                    import struct

                                    ep_in = None
                                    ep_out = None
                                    for ep in intf:
                                        ep_dir = usb.util.endpoint_direction(ep.bEndpointAddress)
                                        if ep_dir == usb.util.ENDPOINT_IN:
                                            ep_in = ep.bEndpointAddress
                                        else:
                                            ep_out = ep.bEndpointAddress

                                    if ep_in and ep_out:
                                        print(f"    Endpoints: IN=0x{ep_in:02x} OUT=0x{ep_out:02x}")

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
                                        time.sleep(0.3)

                                        resp = dev.read(ep_in, 0x4000, timeout=5000)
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

                                        resp = dev.read(ep_in, 0x4000, timeout=5000)
                                        if hasattr(resp, 'tobytes'):
                                            data = resp.tobytes()
                                        else:
                                            data = resp
                                        print(f"    EXEC Response: {data[:64].hex()}")

                                        # RSET
                                        rset_req = make_request('RSET')
                                        dev.write(ep_out, rset_req)
                                        print("    Sent RSET (reboot)")
                                        print("\n*** PHONE SHOULD REBOOT TO RECOVERY! ***")

                                        usb.util.release_interface(dev, intf.bInterfaceNumber)
                                        usb.util.dispose_resources(dev)
                                        sys.exit(0)

                                except Exception as e:
                                    print(f"    Claim failed: {e}")
                else:
                    print("Device not found yet...")
            except Exception as e:
                print(f"Error: {e}")

    else:
        error_meanings = {
            0x00000002: "CR_REMOVE_VETOED - Device removal was vetoed",
            0x0000000D: "CR_ACCESS_DENIED",
            0x0000000E: "CR_CALL_NOT_IMPLEMENTED",
            0x0000000F: "CR_OUT_OF_MEMORY",
            0x00000010: "CR_INVALID_DEVNODE",
        }
        print(f"Re-enumeration failed: {error_meanings.get(result, f'Unknown error {result}')}")

# Alternative: Try CM_Request_Device_Eject
print("\n=== Alternative: CM_Request_Device_Eject ===")
# This requires the device instance handle
# Also try via SetupAPI's SetupDiCallClassInstaller with DIF_REMOVE

# Try yet another approach: restart the USB host controller port
print("\n=== Trying USB port cycle via parent hub ===")
# Find parent hub
result = subprocess.run([
    'powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command',
    r"""
$dev = Get-PnpDevice -InstanceId 'USB\VID_1004&PID_633A\LGH932XXXXXXX' -PresentOnly
if ($dev) {
    $locationPaths = (Get-PnpDeviceProperty -InstanceId $dev.InstanceId -KeyName 'DEVPKEY_Device_LocationPaths').Data
    Write-Host "Location paths: $locationPaths"

    $parentId = (Get-PnpDeviceProperty -InstanceId $dev.InstanceId -KeyName 'DEVPKEY_Device_Parent').Data
    Write-Host "Parent: $parentId"

    $parent = Get-PnpDevice -InstanceId $parentId
    Write-Host "Parent device: $($parent.FriendlyName) - $($parent.InstanceId)"

    # Get grandparent (USB hub)
    $grandparentId = (Get-PnpDeviceProperty -InstanceId $parentId -KeyName 'DEVPKEY_Device_Parent').Data
    Write-Host "Grandparent: $grandparentId"
    $grandparent = Get-PnpDevice -InstanceId $grandparentId
    Write-Host "Grandparent device: $($grandparent.FriendlyName)"

    # Try to restart the parent hub
    Write-Host "Restarting parent device..."
    Disable-PnpDevice -InstanceId $parentId -Confirm:$false -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    Enable-PnpDevice -InstanceId $parentId -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Parent restarted"
}
"""], capture_output=True, text=True, timeout=30)
print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr[:300])

print("\n=== Done ===")
print("If none of the above worked, you need to physically unplug and replug the USB cable.")
print("Or use the manual recovery key combination.")
