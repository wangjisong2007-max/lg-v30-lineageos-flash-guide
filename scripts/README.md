# 辅助脚本说明

这些 Python 脚本用于在 Download Mode 下通过 LAF 协议与 LG V30 通信。

## 依赖

```bash
pip install pyusb pyserial
```

## 核心脚本

### lglaf.py
来自 [Lekensteyn/lglaf](https://github.com/Lekensteyn/lglaf)，LG LAF 协议实现。
用于与 Download Mode 下的 LG 设备交互。

```bash
# 需要先安装 WinUSB 驱动 (用 Zadig)
python lglaf.py -c "reboot recovery"
```

### reboot_recovery.py
通过 LAF 协议发送 `reboot recovery` 命令。自动请求管理员权限。

### fix_and_reboot.py
综合恢复脚本，尝试多种策略（PyUSB、SetupAPI、直接 COM、Zadig 启动）。

## 驱动相关脚本

### registry_winusb.py
通过直接修改注册表将 MI_02 的驱动设置为 WinUSB。
**注意**: 仅修改注册表不够，设备接口不会自动创建。

### restore_driver.py
恢复原始驱动设置（撤销 registry_winusb.py 的修改）。

### force_winusb.py / install_winusb.py
多种途径尝试安装 WinUSB 驱动（已被 Windows 签名验证阻止）。

### winusb_open.py / winusb_direct.py
通过 Windows WinUSB API 直接通信的尝试。

### reset_usb.py
使用 CM_Reenumerate_DevNode 实现 USB 设备重枚举。

### cycle_port.py
尝试通过 IOCTL_USB_HUB_CYCLE_PORT 重启 USB 端口。

## 前提

所有脚本需要以**管理员权限**运行。但即使有管理员权限，
Windows 驱动签名机制仍会阻止未签名 INF 的安装。
请使用 [Zadig](https://zadig.akeo.ie/) 完成驱动安装。
