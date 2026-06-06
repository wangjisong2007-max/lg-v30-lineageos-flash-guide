# 问题排查与解决方案

## 问题 1：Bootloop（忘记 Factory Reset）★ 最常见

### 现象

```
LG Logo → 解锁警告 → 黑屏 → 循环（周期约 5-8 秒）
```

### 原因

刷 ROM (sideload) 前没有先做 Factory Reset。Android 8 的 data 分区与 Android 15 不兼容，系统无法挂载 data 分区。

### 解决方案

#### 方案 A：手动按键进 Recovery（✓ 已验证成功）

1. 按住 **Power + Vol Down** 约 10 秒强制关机
2. 屏幕变黑瞬间，立刻再按住 **Power + Vol Down**
3. **关键时机**：LG Logo 出现瞬间，松开 Power 键（0.5 秒），再立刻按回
4. **Vol Down 全程不松开！**
5. 白屏 Factory data reset → Vol Down 选 Yes → Power 确认（×2 次）
6. 自动进入 Lineage Recovery
7. Factory reset → Format data/factory reset
8. Apply update → Apply from ADB
9. `adb sideload lineage-*.zip`

#### 方案 B：等电池耗尽

让手机在 bootloop 中耗尽电池 → 插充电器 → 冷启动时执行按键组合。

#### 方案 C：LAF 协议远程重启

需要先安装 WinUSB 驱动（见问题 2），然后用 lglaf.py：

```bash
python lglaf.py -c "reboot recovery"
```

---

## 问题 2：无法通过 USB 与 Download Mode 通信

### 现象

手机在 Download Mode (Firmware Update)，电脑通过 COM3 或 USB 无法通信。

### 原因

Windows 驱动架构限制：

| 接口 | Windows 驱动 | 问题 |
|------|-------------|------|
| MI_00 (串口) | usbser.sys → COM3 | 独占锁，管理员也无法打开 |
| MI_02 (LAF) | usbccgp.sys | libusb 无法认领 |

即使用**管理员权限**运行，仍无法：
- 打开被内核驱动独占的 COM 端口
- 认领被 usbccgp.sys 管理的 USB 接口

### 尝试过的方法与结果

| 方法 | 结果 | 错误 |
|------|------|------|
| pySerial 打开 COM3 | ✗ | PermissionError(13) |
| PyUSB + libusb 认领 MI_02 | ✗ | Entity not found |
| CreateFile `\\.\COM3` | ✗ | err=5 ACCESS_DENIED |
| IOCTL_USB_HUB_CYCLE_PORT | ✗ | err=50 不支持 |
| PowerShell Disable-PnpDevice | ✗ | 权限不足 |
| PnPUtil 安装 WinUSB INF | ✗ | 驱动签名验证 (0xE000022F) |
| nefcon 安装 | ✗ | 同上 |
| 注册表修改 Service=WinUSB | △ | 成功修改但设备接口未创建 |
| **Zadig GUI** | ✓ | 自签名绕过限制 |

### 解决方案

**使用 Zadig**（一次性操作）：
1. 运行 [Zadig](https://zadig.akeo.ie/)
2. Options → List All Devices
3. 选择 LG Download Mode (Interface 2)
4. 驱动选择 WinUSB → Replace Driver
5. 安装完成后运行：
   ```bash
   python lglaf.py -c "reboot recovery"
   ```

---

## 问题 3：ADB 不识别手机（Recovery 模式）

### 现象

```bash
adb devices
# (空列表)
```

### 原因

Recovery 模式下的 USB PID 与正常系统不同。Windows 没有对应驱动。

### 解决方案

**使用无线调试**（无需任何 USB 驱动）：

1. 手机：设置 → 开发者选项 → 无线调试 → 开启
2. 进入无线调试 → 使用配对码配对设备
3. 获得 IP、端口、配对码

```bash
# PC 端：
adb pair <IP>:<配对端口> <6位配对码>
# 输出: Successfully paired

# 然后连接 (端口看无线调试主页上的 IP:端口)
adb connect <IP>:<连接端口>
# 输出: connected
```

---

## 问题 4：Google 服务下载太慢

### 现象

MindTheGapps 约 484MB，从 GitHub 下载速度极慢（~50KB/s），需 2-3 小时。

### 解决方案

**不需要 GApps！** 使用 Aurora Store 替代：

1. 进系统后装 [F-Droid](https://f-droid.org/F-Droid.apk)（~6MB）
2. 在 F-Droid 中搜索安装 **Aurora Store**
3. Aurora Store 匿名访问 Play 商店，无需 Google 账号
4. 所有常用 App（Chrome、Gmail、YouTube 等）都能正常下载

---

## 问题 5：安装的 App 桌面没图标

### 现象

通过 ADB 安装的应用在桌面找不到。

### 解决

LineageOS 默认桌面 (Trebuchet) 需要上滑打开应用抽屉。所有已安装应用都在抽屉中。

```bash
# 或通过 ADB 启动
adb shell am start -n <package>/<activity>
```

---

## 附录：Windows 驱动签名错误

**错误码 `0xE000022F`**: "The third-party INF does not contain digital signature information."

所有程序化安装 INF 的方式都会被此阻拦：
- `pnputil /add-driver /install`
- `UpdateDriverForPlugAndPlayDevices`
- `nefcon --inf-default-install`

**绕过方法**:
- [Zadig](https://zadig.akeo.ie/) - 自签名驱动
- `bcdedit /set testsigning on` - 启用测试签名（需重启）
- 设备管理器 GUI - 选用 Microsoft 签名的内置 WinUSB 驱动
