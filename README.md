# LG V30 (H932) 刷 LineageOS 22.2 完整指南

LG V30 T-Mobile (H932) 从 Android 8.0 升级到 LineageOS 22.2 (Android 15) 的完整操作记录、问题排查与解决方案。

## 设备信息

| 项目 | 详情 |
|------|------|
| 设备 | LG V30 H932 (T-Mobile) |
| 代号 | joan |
| 处理器 | Snapdragon 835 (MSM8998) |
| 原系统 | Android 8.0.0 (LG UX) |
| 目标系统 | LineageOS 22.2 (Android 15) |
| Bootloader | 已解锁 |

## 刷机概要

1. 在原系统中通过 `dd` 刷入 Lineage Recovery
2. 进入 Recovery 后 **先做 Factory Reset**
3. ADB sideload 刷入 ROM
4. 重启完成

> ⚠️ **常见错误**: 刷 ROM 前未做 Factory Reset 会导致 bootloop！

## 文档结构

```
├── README.md              ← 本文件
├── docs/
│   ├── 01-device-info.md      ← 设备详细参数、USB 识别码
│   ├── 02-resources.md        ← 所有下载文件、工具、脚本清单
│   ├── 03-flash-guide.md      ← 完整刷机步骤（从零到完成）
│   ├── 04-troubleshooting.md  ← 问题排查与解决方案（5 大问题）
│   └── 05-adb-commands.md     ← ADB/Fastboot 常用命令速查
└── scripts/
    └── (Python 脚本，用于 LAF/USB 通信)
```

## 关键教训

### 1. Factory Reset 必须先做
从 Android 8 跨版本升级到 15，data 分区格式不兼容，必须 wipe。

### 2. Windows 驱动签名是巨大障碍
在 Download Mode 下与 LG 设备通信需要 WinUSB 驱动，而 Windows 强制要求驱动签名。即使用管理员权限，也无法通过 PnPUtil/nefcon/程序化安装未签名的 INF。

- **解决方案**: 用 [Zadig](https://zadig.akeo.ie/) (libwdi) 安装驱动，或手动按键进 Recovery。

### 3. 无线调试是最佳备选
当 USB 驱动不可用时，Android 11+ 的无线调试功能可以完全替代 USB 连接。

## 涉及的开源项目

| 项目 | 用途 | 许可 |
|------|------|------|
| [LineageOS](https://lineageos.org/) | Android 开源系统 | Apache 2.0 / GPL |
| [lglaf](https://github.com/Lekensteyn/lglaf) | LG LAF 协议通信 | MIT |
| [libusb](https://libusb.info/) | USB 设备访问库 | LGPL 2.1 |
| [Zadig/libwdi](https://zadig.akeo.ie/) | USB 驱动安装工具 | LGPL 3.0 |
| [nefcon](https://github.com/nefarius/nefcon) | Windows 设备管理器 CLI | MIT |
| [F-Droid](https://f-droid.org/) | 开源应用商店 | GPL 3.0 |
| [Aurora Store](https://gitlab.com/AuroraOSS/AuroraStore) | 匿名 Play 商店 | GPL 3.0 |
| [MindTheGapps](https://github.com/MindTheGapps) | Google 服务框架 | Apache 2.0 / 专有 |
| [Karing](https://karing.app/) | Clash 兼容代理 | GPL 3.0 |

## 免责声明

本文档仅用于教育和设备恢复目的。刷机操作有风险，请确保了解每一步的含义。作者不对因使用本文档导致的设备损坏、数据丢失承担责任。

## License

本文档采用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 许可。
