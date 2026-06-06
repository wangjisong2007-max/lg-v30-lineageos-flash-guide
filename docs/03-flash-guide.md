# LG V30 刷 LineageOS 完整步骤

## 前提条件

- Bootloader 已解锁
- 原系统已 root (Magisk) 或已有 custom recovery
- USB 调试已开启
- 已安装 ADB/Fastboot (platform-tools)

## 第一阶段：准备工作

### 1. 下载必要文件

```bash
# 下载 platform-tools
# https://developer.android.com/tools/releases/platform-tools

# 下载 LineageOS (选择 joan 最新 nightly)
# https://mirrorbits.lineageos.org/full/joan/
# 需要两个文件:
#   - lineage-XX.X-YYYYMMDD-nightly-joan-signed.zip  (ROM)
#   - recovery.img  (同版本 Recovery)
```

### 2. 检查设备状态

```bash
adb devices -l
# 输出: LGH932xxxxxxx  device

adb shell getprop ro.build.version.release
# 输出: 8.0.0

adb shell getprop ro.boot.flash.locked
# 输出: 0  (表示 bootloader 已解锁)

adb shell "su -c 'id'"
# 输出: uid=0(root)  (确认有 root 权限)
```

## 第二阶段：刷 Recovery

### 3. 推送 Recovery 镜像

```bash
# 推送到手机临时目录 (双斜杠避免 Windows 路径问题)
adb push ./recovery.img //data/local/tmp/recovery.img
```

### 4. 写入 Recovery 分区

```bash
adb shell "su -c 'dd if=/data/local/tmp/recovery.img of=/dev/block/bootdevice/by-name/recovery bs=4096'"
# 输出: 34107392 bytes transferred
```

## 第三阶段：刷 ROM

### 5. 重启到 Recovery

```bash
adb reboot recovery
```

### 6. ★ 先做 Factory Reset（关键步骤！）

在 Recovery 菜单中操作（音量键移动，电源键确认）：

```
Factory reset → Format data/factory reset → 确认
```

> ⚠️ **这一步绝对不能跳过！** 从 Android 8 升级到 15，data 分区格式不兼容。
> 跳过此步骤会导致无限重启 (bootloop)。

### 7. 进入 ADB Sideload 模式

```
返回主菜单 → Apply update → Apply from ADB
```

屏幕底部显示 "Now send the package..." 即准备就绪。

### 8. 推送 ROM

```bash
adb sideload lineage-22.2-YYYYMMDD-nightly-joan-signed.zip
# 约 1GB，传输进度 0% → 100%
# 成功: Total xfer: 1.00x
```

### 9. 重启

```
Reboot system now
```

首次开机需要 **5-10 分钟**，请耐心等待。

## 第四阶段：安装 Google 服务（可选）

### 方法 A：刷 GApps 包（传统方式）

```bash
# 1. 下载 MindTheGapps (Android 15 / ARM64)
#    https://github.com/MindTheGapps/15.0.0-arm64/releases

# 2. 重启到 Recovery
adb reboot recovery

# 3. Sideload
adb sideload MindTheGapps-15.0.0-arm64.zip

# 4. 重启
```

### 方法 B：用 Aurora Store（推荐，无需刷包）

1. 安装 [F-Droid](https://f-droid.org/F-Droid.apk)
2. 在 F-Droid 中搜索安装 **Aurora Store**
3. Aurora Store 可以匿名下载所有 Play 商店应用
4. 优点：不需要刷 484MB 的 GApps 包，不依赖 Google 框架

## 完整的命令序列总结

```bash
# === 在原系统中 ===
adb devices -l                                    # 确认连接
adb push recovery.img //data/local/tmp/           # 推送 recovery
adb shell su -c 'dd if=/data/local/tmp/recovery.img of=/dev/block/bootdevice/by-name/recovery bs=4096'  # 写入
adb reboot recovery                               # 重启到 recovery

# === 在 Recovery 中（手机操作）===
# Factory reset → Format data/factory reset        # ★ 必须先做！
# Apply update → Apply from ADB                    # 进入 sideload

# === 在 PC 端 ===
adb sideload lineage-*.zip                        # 推送 ROM
# 等待完成...

# === 在 Recovery 中 ===
# Reboot system now                                # 重启进系统
```
