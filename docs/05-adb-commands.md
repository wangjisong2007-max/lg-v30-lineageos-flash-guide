# ADB / Fastboot 常用命令速查

## 无线调试连接

Android 11+ 的无线调试，无需 USB 驱动：

```bash
# 配对（首次，需要手机上的配对码和端口）
adb pair <IP>:<pairing_port> <6-digit-code>

# 连接（配对后，用主页显示的 IP:端口）
adb connect <IP>:<port>

# 断开
adb disconnect

# 查看已连接设备
adb devices -l
```

## 刷机相关

```bash
# 重启到 recovery
adb reboot recovery

# 重启到 bootloader
adb reboot bootloader

# 重启到系统
adb reboot

# sideload 刷机包
adb sideload <rom.zip>

# 推送文件
adb push <local_file> //data/local/tmp/

# 在 recovery 中手动刷 recovery
adb shell "dd if=/data/local/tmp/recovery.img \
  of=/dev/block/bootdevice/by-name/recovery bs=4096"

# Fastboot 模式
fastboot flash recovery recovery.img   # 刷 recovery
fastboot boot recovery.img             # 临时启动 recovery
fastboot reboot                        # 重启
```

## 应用管理

```bash
# 安装 APK
adb install <app.apk>
adb install -r <app.apk>        # 覆盖安装

# 卸载
adb uninstall <package.name>

# 列出已安装应用
adb shell pm list packages
adb shell pm list packages | grep <keyword>

# 启动应用
adb shell am start -n <package>/<activity>

# 强制停止
adb shell am force-stop <package>
```

## 文件操作

```bash
# 推送文件
adb push <local> /sdcard/

# 拉取文件
adb pull /sdcard/<file>

# 查看文件
adb shell ls -la /sdcard/
```

## 系统信息

```bash
# Android 版本
adb shell getprop ro.build.version.release

# LineageOS 版本
adb shell getprop ro.lineage.version

# CPU 架构
adb shell getprop ro.product.cpu.abi

# 安全补丁日期
adb shell getprop ro.build.version.security_patch

# 分区信息
adb shell ls -la /dev/block/bootdevice/by-name/

# 存储使用
adb shell df -h

# 电池状态
adb shell dumpsys battery

# 屏幕信息
adb shell wm size         # 分辨率
adb shell wm density      # DPI
```

## 调试

```bash
# 实时日志
adb logcat

# 过滤日志
adb logcat -s TAG

# 内核日志
adb shell dmesg

# 截屏
adb shell screencap /sdcard/screen.png
adb pull /sdcard/screen.png

# 录屏
adb shell screenrecord /sdcard/demo.mp4
# Ctrl+C 停止录制
adb pull /sdcard/demo.mp4
```

## ADB 服务管理

```bash
# 重启 ADB 服务
adb kill-server
adb start-server

# 指定设备执行命令（多设备时）
adb -s <serial> <command>
```
