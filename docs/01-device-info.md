# LG V30 H932 设备信息

## 硬件参数

| 项目 | 详情 |
|------|------|
| 型号 | LG V30 H932 (T-Mobile 美版) |
| 机型代号 | joan (LineageOS 代号) |
| 处理器 | Qualcomm Snapdragon 835 (MSM8998) |
| CPU 架构 | ARM64 (arm64-v8a) |
| 存储 | 64GB UFS 2.0 |
| 内存 | 4GB LPDDR4X |
| 屏幕 | 6.0" 2880×1440 P-OLED |
| 电池 | 3300mAh 不可拆卸 |

## 系统信息

| 项目 | 详情 |
|------|------|
| 原系统 | Android 8.0.0 (LG UX) |
| Bootloader | 已解锁 |
| Root | Magisk (原系统) |
| 刷后系统 | LineageOS 22.2 (Android 15) |
| Recovery | Lineage Recovery 22.2 |
| ROM 编译日期 | 2026-05-31 |

## USB 模式识别

LG V30 在不同模式下使用不同的 USB PID：

| 模式 | VID/PID | 接口说明 |
|------|---------|----------|
| Download Mode (LAF) | `1004:633A` | COM3 (串口) + MI_02 (LAF 协议) |
| Recovery / ADB | `1004:61F9` | ADB Interface |
| 正常系统 MTP | `1004:633E` | MTP + ADB |

### Download Mode 的 USB 接口详解

```
Interface 0 (MI_00): CDC ACM  → usbser.sys → COM3
Interface 1 (MI_01): CDC Data
Interface 2 (MI_02): Vendor-specific (class=0xff) → LAF 协议通信
```

- MI_02 是 LAF (LG Advanced Flash) 协议的通信接口
- 需要 WinUSB 或 libusb 驱动才能从 PC 端访问
- Windows 默认的 usbccgp.sys 会阻止直接访问

## 按键组合

| 目标 | 操作 |
|------|------|
| Download Mode | 关机状态：按住 Vol Up + 插 USB 线 |
| Recovery | 开机时：Power + Vol Down，Logo 亮时松 Power 再按回 |
| 强制重启 | 按住 Power + Vol Down 约 10 秒 |
| Fastboot | 需要从 Download Mode 通过 LAF 命令切换 |
