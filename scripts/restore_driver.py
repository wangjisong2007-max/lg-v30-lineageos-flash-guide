"""
Restore original driver settings for LG V30 MI_02 interface.
Undo the WinUSB registry changes to get COM3 back.
"""
import ctypes
from ctypes import wintypes
import sys

assert ctypes.windll.shell32.IsUserAnAdmin(), "Must run as admin!"

advapi32 = ctypes.windll.advapi32
HKEY_LOCAL_MACHINE = 0x80000002
KEY_RW = 0x20006

MI_02_PATH = r'SYSTEM\CurrentControlSet\Enum\USB\VID_1004&PID_633A&MI_02\7&1AD748E0&0&0002'

print("=== Restoring Original Driver Settings ===")

key = wintypes.HKEY()
result = advapi32.RegOpenKeyExW(HKEY_LOCAL_MACHINE, MI_02_PATH, 0, KEY_RW, ctypes.byref(key))
if result != 0:
    print(f"Failed to open: {MI_02_PATH} (err={result})")
    sys.exit(1)

# Delete the WinUSB values we added
to_delete = ['Service', 'DeviceInterfaceGUID']
for name in to_delete:
    result = advapi32.RegDeleteValueW(key, name)
    if result == 0:
        print(f"Deleted '{name}'")
    elif result == 2:  # ERROR_FILE_NOT_FOUND
        print(f"'{name}' not found (ok)")
    else:
        print(f"Delete '{name}' error: {result}")

# Restore original CompatibleIDs (remove USB\MS_COMP_WINUSB)
try:
    # Read current CompatibleIDs
    data_type = wintypes.DWORD()
    size = wintypes.DWORD()
    advapi32.RegQueryValueExW(key, 'CompatibleIDs', None, ctypes.byref(data_type), None, ctypes.byref(size))
    buf = ctypes.create_string_buffer(size.value)
    advapi32.RegQueryValueExW(key, 'CompatibleIDs', None, ctypes.byref(data_type), buf, ctypes.byref(size))
    if data_type.value == 7:  # REG_MULTI_SZ
        raw = buf.raw[:size.value]
        ids = [s for s in raw.decode('utf-16-le').split('\x00') if s]
        print(f"Current CompatibleIDs: {ids}")
        # Remove MS_COMP_WINUSB
        new_ids = [x for x in ids if 'MS_COMP_WINUSB' not in x]
        if new_ids != ids:
            data = ('\x00'.join(new_ids) + '\x00\x00').encode('utf-16-le')
            advapi32.RegSetValueExW(key, 'CompatibleIDs', 0, 7, data, len(data))
            print(f"Restored CompatibleIDs to: {new_ids}")
        else:
            print("CompatibleIDs unchanged (no WinUSB entries)")
except Exception as e:
    print(f"CompatibleIDs restore error: {e}")

advapi32.RegCloseKey(key)

# Now trigger device re-enumeration
cfgmgr32 = ctypes.windll.cfgmgr32
devinst = wintypes.DWORD()
result = cfgmgr32.CM_Locate_DevNodeW(ctypes.byref(devinst), r'USB\VID_1004&PID_633A\LGH932XXXXXXX', 0)
if result == 0:
    result = cfgmgr32.CM_Reenumerate_DevNode(devinst, 1)  # CM_REENUMERATE_RETRY_INSTALLATION
    print(f"CM_Reenumerate_DevNode: {result}")
else:
    print(f"CM_Locate_DevNode: {result}")

print("\nDriver settings restored!")
print("Please unplug and replug the USB cable to complete the reset.")
print("COM3 should come back after the device re-enumerates.")
