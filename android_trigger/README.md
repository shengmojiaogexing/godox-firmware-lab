# OpenFlash 全能工作站（Android 一体版 4.4.2 源码）

应用提供固件定制、G1/G2/G3 USB-C OTG 刷写、手机引闪、常亮灯协同、时间轴编程和 AI 修图。

**软件授权**　进入固件工坊时联网验证。生成、导出和开始刷写前会再次检查。暂停新授权期间已验证的设备可以继续使用，更换授权码后需要重新输入。联网失败时保留原有凭据，恢复网络后点「重新检查」。软件授权码与灯内的 KEY、AR 设置用途不同。详见[更新中心](../docs/UPDATE_CENTER.md#固件工坊的授权码)。

- **127 款设备的本地固件生成和 USB-C OTG 刷写（`FlashStudioActivity`）**
  - 内置 81 款闪光灯与 46 款引闪器及接收器的生成规则。原厂文件可从对应官方来源下载或手动导入，通过 SHA-256 校验后缓存。V860II-N G1 与 G3 的文件不能混用。
  - 官网下载覆盖 124 个配置。AD100 Pro II、AD600BM G3、V860II-N G3 需要手动导入。长按 X3 Pro-N 或 iT32R 卡片可切换官网版、导入已登记版本或恢复备份，详见[版本对照](../docs/OpenFlash-官方复核-20261231.md)。
  - 归档读取支持 ZIP、带 PK00 前缀的 ZIP 和已登记的神牛 RAR。RAR 使用 [libarchive-android](https://github.com/zhanghai/libarchive-android) 1.1.6 读取，先检查压缩包，再核对内部固件的 SHA-256。
  - 支持 16-bit 私有密钥（冲突校验 / 随机生成 / 口令派生）、128-bit AR 独立加密密钥（SPECK-64/128 滚动码 + CC2500 频偏；可随机生成、输入强口令，或点 AR 栏 **「文件派生」** 选择包含短口令的 txt，按文件原始字节 SHA-256 前 128 位自动填入，与 Studio / CLI 同一规则）、多组密钥预设持久化；
  - 与桌面版使用同一套生成规则。可导出文件或在应用内检查后刷入。
  - 完整原生 USB-C OTG 刷机台，覆盖 **G1 (`.fri` Atmel XMEGA DFU)**、**G2 (`.dfu` STM32 ST DfuSe + Bootloader 保护)**、**G3 V2.0 & Legacy (`.bin`/`.zip` USB HID IAP + 实时 `0xA0->0xA1` 握手防降级与严格主干防碰撞)**。
- **X3 / X2T / XProII 全系（共 22 款，Type-C USB OTG 直连引闪）** 与 **X3 Pro 全系 BLE 双向直连**。
- **五品牌原生 BLE 常亮灯中控**：神牛 Godox BLE Mesh、智云 Zhiyun ZYBL、斯丹德 Sidande SIS / Nor_Photo、爱图仕 Amaran Telink BLE SIG Mesh、**影器 INKEE 金乌无连接 BLE 广播 (`0x004E`)**，支持 Group A–F 绑定、HYBRID 快门爆闪同步与 16 步时间轴编程。
- **v4.3.3 同步 PR #52 / #56**：移动端 Python 核心已重新同步全卡口主控单组调节（X3 Pro / V100 / iT30Pro，共 16 款）、All-Shoot 单拍/群拍、HSS 快门与低功率修复、Direct EV TTL 扩展以及 iT32 / X3 Pro 显示修复。

> [!TIP]
> **从神牛密钥工坊（`studio`）一站式下载**：启动 `启动神牛密钥工坊.bat` 后，点击页面右上角 **「手机协同 App · X3 固件」** 即可一键下载最新版 APK（或从 [GitHub Releases](https://github.com/shengmojiaogexing/godox-firmware-lab/releases) 获取 `OpenFlashStudio-Android-v4.3.x.apk`）以及 X3 全系双向固件。

---

## 1. 为 X3 生成并刷入双向 USB HID 协同固件

方式一（推荐）：在 **神牛密钥工坊（`studio`）** 勾选你的 X3 型号（`usb_trigger` 默认启用），直接生成「私有密钥 + 抗重放 + 16 组 + Type-C 双向 USB 协同」合体固件，用神牛官方 **G3** 刷入。

方式二（纯原厂加双向 USB 协同）：在 `studio` 顶栏弹窗直接下载对应型号 `*_usb_trigger.bin`，或命令行执行：

```powershell
tools\python\python.exe keypatch\x3_usb_trigger.py --model all
tools\python\python.exe keypatch\verify_x3_usb_trigger.py
```

---

## 2. 编译 APK 与单元测试

本次使用 JDK 21、Android SDK 34、Gradle 8.7 和 Python 3.12。仓库没有 Gradle Wrapper。从仓库根目录运行以下命令。首次构建需下载依赖，缓存齐全后可加 `--offline`。Windows 上如遇中文路径问题，把源码目录按原有相对位置复制到英文路径后构建。

```powershell
$env:PYTHON = (Get-Command python.exe).Source
gradle -p android_trigger testDebugUnitTest assembleDebug
```

## 3. 可选的官网镜像与导出一致性测试

先备好全部设备的已登记原件和两种同名文件的版本备份，目录见[版本对照](../docs/OpenFlash-官方复核-20261231.md)。运行下列命令生成本地测试数据。原件和测试目录都无需提交。

```powershell
python scripts/verify_official_firmware.py --out work/official-android --check-pages --vectors
gradle -p android_trigger assembleDebug assembleDebugAndroidTest
```

在专用测试模拟器上安装这次生成的调试 APK 和 androidTest APK。模拟器需能运行 arm64-v8a。将 `work/official-android/vectors` 目录复制到应用私有的 `files/vectors` 后，可执行下面的离线测试。默认测试包含归档读取、两版缓存相互恢复、异常文件拒绝、生成和导出比较。加 `-e liveDownloads true` 可让两次版本切换实际从官网下载。测试使用独立的临时缓存，不发送 USB 指令。

```powershell
$app = "io.github.shengmojiaogexing.openflashtrigger"
adb shell am instrument -w "$app.test/$app.FirmwareArchiveRunner"
```

### Release 模式下复测 RAR 解压

在专用模拟器上先按上面的步骤放好测试文件。用同一台构建机的调试证书覆盖安装本地 Release 版，保留应用私有目录和测试数据。主程序与测试程序须使用同一种构建类型。

```powershell
gradle -p android_trigger -PopenflashTestReleaseWithDebugKey=true testReleaseUnitTest assembleRelease assembleReleaseAndroidTest
adb install -r android_trigger/app/build/outputs/apk/release/app-release.apk
adb install -r android_trigger/app/build/outputs/apk/androidTest/release/app-release-androidTest.apk
$app = "io.github.shengmojiaogexing.openflashtrigger"
adb shell am instrument -w -e rarStress true "$app.test/$app.FirmwareArchiveRunner"
```

`rarStress` 让每份 RAR 额外解压三次，并核对输出。测试结束时必须看到 `repeat RAR checks` 大于零和 `errors=0`。上面的构建参数仅用于本地验收，未指定时保留原有签名配置和 Debug 测试入口。
