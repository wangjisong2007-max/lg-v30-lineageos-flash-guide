# 资源清单

## 必要文件

| 文件 | 大小 | 来源 |
|------|------|------|
| `platform-tools` (ADB/Fastboot) | ~9MB | [Android SDK](https://developer.android.com/tools/releases/platform-tools) |
| `lineage-*-nightly-joan-signed.zip` | ~1GB | [LineageOS 下载](https://mirrorbits.lineageos.org/full/joan/) |
| `recovery.img` | ~34MB | 同上 |
| `MindTheGapps-*-arm64.zip` | ~484MB | [MindTheGapps Releases](https://github.com/MindTheGapps/15.0.0-arm64/releases) |

## USB 通信工具

| 工具 | 许可 | 来源 |
|------|------|------|
| [lglaf.py](https://github.com/Lekensteyn/lglaf) | MIT | LG LAF 协议 Python 实现 |
| [libusb-1.0.dll](https://libusb.info/) | LGPL 2.1 | USB 设备访问 |
| [Zadig](https://zadig.akeo.ie/) | LGPL 3.0 | WinUSB 驱动安装 |
| [nefcon](https://github.com/nefarius/nefcon) | MIT | DevCon 替代品 |
| [PyUSB](https://github.com/pyusb/pyusb) | BSD | Python USB 封装 |
| [pySerial](https://github.com/pyserial/pyserial) | BSD | Python 串口通信 |

## 驱动文件

| 文件 | 用途 |
|------|------|
| `LG_USB_Driver` | LG 官方 USB 驱动 (串口) |
| `google-usb-driver` | Google ADB 接口驱动 (需添加 LG PID) |

## 自行编写的辅助脚本

位于工作目录 `scripts/` 下：

| 脚本 | 功能 |
|------|------|
| `registry_winusb.py` | 通过注册表修改安装 WinUSB 驱动 |
| `reset_usb.py` | USB 设备重枚举 (CM_Reenumerate_DevNode) |
| `winusb_open.py` | WinUSB API 直接通信尝试 |
| `fix_and_reboot.py` | 综合恢复脚本 (多策略) |
| `restore_driver.py` | 恢复原始驱动设置 |
| `reboot_recovery.py` | LAF reboot recovery 命令 |
| `cycle_port.py` | USB 端口电源循环 |

## 应用商店与工具

| 应用 | 用途 | 来源 |
|------|------|------|
| [F-Droid](https://f-droid.org/) | 开源应用商店 | GPL 3.0 |
| [Aurora Store](https://gitlab.com/AuroraOSS/AuroraStore) | 匿名 Play 商店 | GPL 3.0 |
| [Karing](https://karing.app/) | Clash 兼容代理 | GPL 3.0 |
| [Material Files](https://github.com/zhanghai/MaterialFiles) | 文件管理器 | GPL 3.0 |
| [Fennec](https://f-droid.org/packages/org.mozilla.fennec_fdroid/) | Firefox 开源版 | MPL 2.0 |
