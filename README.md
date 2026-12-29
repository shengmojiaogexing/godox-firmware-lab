<div align="center">

# Godox Firmware Lab · 神牛固件研究工坊（V9.1.2-r7）

**📸 神牛闪光灯 / 引闪器 / 接收器 · 开源固件研究、功能增强与 G1–G3 统一刷机工坊**

**127 个机型及硬件版本** · 私有配对与抗重放 · 16 分组 · 精准线性 TTL · HSS 高速同步 · All-Shoot 群拍 · Type-C 手机引闪

[![GPL-3.0-or-later · V9.1.2-r7 · 127 个设备条目](docs/images/review-20261229/project.svg)](#models)
[![Python 3.10+ · Windows / Linux / macOS](docs/images/review-20261229/python.svg)](#start)

[📘 易读版](QUICKSTART.md)　·　[📱 设备清单](docs/设备清单.md)　·　[🖼️ 界面预览](#preview)　·　[💬 交流群](#group)　·　[🐛 问题反馈](https://github.com/shengmojiaogexing/godox-firmware-lab/issues)

</div>

> [!IMPORTANT]
> **📌 两个仓库怎么选？源码长期开放，安装包定期开放。**
>
> 🧪 **[主项目 · godox-firmware-lab](https://github.com/shengmojiaogexing/godox-firmware-lab)**：这里长期维护研究资料、源码、测试与构建脚本。不提供预编译程序、驱动安装包或开箱即用的运行环境。下载源码后请自行准备开发环境并构建。
>
> 📥 **[安装包 · OpenFlash-Releases](https://github.com/shengmojiaogexing/OpenFlash-Releases)**：Windows 安装版 / 便携版 EXE、Android APK、版本说明和 SHA-256 只在子仓发布。**非开放期可能看到 404**，请以 [QQ 群公告](#group) 为准。源码仓不随安装包开关调整可见性。

---

> 📘 **第一次用工坊？** 先看 **[QUICKSTART.md · 五分钟上手](QUICKSTART.md)**。只想查型号，直接打开 [127 款设备功能清单](docs/设备清单.md)，不用接线，也不用刷机。

> [!CAUTION]
> **刷写有风险，请先读完 [DISCLAIMER.md](DISCLAIMER.md)。** 本项目是非官方、非商业的个人互操作研究，与 Godox 无隶属或授权关系。仅限本人合法拥有的设备，**不提供、不分发厂商固件**。
>
> **🔴 AD600BM / V860II-N 请特别注意**：同名机器有 G1 老主板与 G3 新主板。官方工具认成 **G1** 的用 `.fri`，认成 **G3** 的用 `.bin`。型号、卡口、主板代次有一项无法确认就停止，别把两个版本挨个试。
>
> **⚠️ `1/4096`、`1/8192` 和 `1.3/1` 属于实验档**，不是日常拍摄建议。第三方固件可能导致设备损坏、失去保修或拍摄损失。刷写前务必备份同版本原厂文件。

---

<a id="quickstart-30"></a>

> [!TIP]
> **🧠 30 秒上手（不想看长文？只看这里）**
>
> **已经装好了？** 打开 OpenFlash Studio →「固件定制」→ 搜索完整型号。例如 `X3 Pro S`，中间的 **Pro** 和末尾的 **S** 一个都不能少。
>
> **想自己打包？** 从 [构建步骤](#start) 开始。**只想装好就用？** 直接看 [安装包子仓](https://github.com/shengmojiaogexing/OpenFlash-Releases)，源码 ZIP 不是安装包。
>
> **只想做文件？** 选机型 → 配置固件 → 核对生成结果，到这里就可以停。**更新工坊不会改变灯里的固件，生成文件也不会自动写入设备。**

---

## 📖 目录

| 📸 拍摄与使用 | 🛠️ 源码与研究 | 💬 社区与维护 |
| --- | --- | --- |
| [十大核心亮点](#features) | [快速开始与使用动线](#start) | [软件授权与交流群](#group) |
| [界面预览](#preview) | [OpenFlash / LumaFlash 并行版](#editions) | [常见问题](#faq) |
| [设备支持矩阵 · 127 项](#models) | [项目结构与研究资料](#project) | [问题反馈与贡献](#contribute) |
| [机内图标与界面标识](docs/历史手册.md#icons) | [命令行与测试](#tests) | [许可与致谢](#credits) · [更新日志](#changes) |

---

<a id="features"></a>

## 🌟 十大核心亮点

**一套灯能做什么，取决于手里的具体机型。** 下表列的是各系列具备的能力，是否支持、会不会占用原来的菜单项，请按卡口查看 [设备功能与原始功能影响清单](docs/设备清单.md)。

| 功能 | 拍摄时怎么用？ | 先确认什么？ |
| --- | --- | --- |
| 📱 **手机 Type-C 直连引闪** | 用支持 OTG 的手机连接 X3、X2T 或 XPro II，调节灯组和功率。 | [Android 主应用](android_trigger/README.md)、数据线及对应引闪器版本。 |
| 🎛️ **A–F / 0–9 分组** | 给主灯、轮廓灯和背景灯分组，不用逐台走过去调。 | 主控和接收端都要支持所选组别。 |
| 💡 **功率范围自选** | 大光圈、近距离补光时，按机型选择更低的功率。 | 界面档位不等于实测亮度；极限档不要当作常规工作档。 |
| 🔑 **KEY 私有配对** | 同场多位摄影师共用频道时，减少陌生引闪器误触。 | 灯和引闪器使用同一套配对设置；这不是软件授权码。 |
| 🛡️ **AR 抗重放** | 在兼容设备上开启额外的无线保护。 | 两端的模式与配对参数必须一致，旧设备混用时先查兼容说明。 |
| 🎯 **Direct EV TTL** | 在支持的灯和主控间使用精准线性协议。 | 混用原厂灯时先选标准原版协议，见 [机内菜单](#ttl-menus)。 |
| ⚡ **HSS 高速同步** | 先用普通同步速度试拍，再确认高速同步表现。 | 相机的快门模式、灯和引闪器都要支持 HSS。 |
| 📷 **All-Shoot 群拍与单组调节** | 多人轮流拍摄时，让各自的主控重发灯组设置。 | 群拍不是相机连拍，入口见 [SHOOT.md](docs/SHOOT.md)。 |
| 🔦 **常亮灯协同** | 在「协同中控」查看支持的常亮灯和造型灯控制方式。 | 蓝牙、桥接器与机内直控是不同路径，按设备实测记录判断。 |
| 🔌 **G1 / G2 / G3 统一刷机台** | 从同一个入口核对设备、文件和任务进度。 | 能识别协议不等于能自动判定卡口或主板；仍要核对实物。 |

---

<a id="preview"></a>

## 🖼️ 界面预览

<div align="center">
  <img alt="OpenFlash Studio · 固件定制与已选设备" src="docs/images/review-20261229/desktop.png" width="880">
  <br>
  <sub>Aurora 极光版 · 左侧三列查机型，右侧核对已选设备。上图选中的是 X3 Pro S；未准备原厂文件也可以先看设备库。</sub>
</div>

<br>

| 📱 窄屏两列选机型 | 🎛️ 配对密钥与功能配置 | 🔐 G1–G3 刷机台授权 |
| :---: | :---: | :---: |
| <img alt="390 像素宽度下的网页布局" src="docs/images/review-20261229/mobile.png" width="156"> | <img alt="配置固件与核对选项" src="docs/images/review-20261229/settings.png" width="300"> | <img alt="关闭新授权时的软件授权提示" src="docs/images/review-20261229/access.png" width="300"> |

> 截图来自本轮 Windows 便携版。窄屏图为浏览器响应式布局，不是 Android 原生界面；授权图演示关闭新授权时的提示。

---

<a id="models"></a>

## 📱 设备支持矩阵（81 款闪光灯 + 38 款引闪器 + 8 款接收器）

**怎么查自己的设备？** 电脑按 `Ctrl + F`，Mac 按 `Command + F`，输入完整型号。`X2T-S Z01` 和 `X2T-S` 不要混用；`iT32` 普通版、王者荣耀版和圆头 `iT32R` 按灯身版本区分，不按 X5 热靴卡口猜。

> **统计口径**：设备库按型号、卡口或硬件修订分别登记，共 **127 个条目**。收录不代表所有组合都已真机验证，支持范围以具体机型的说明为准。

### 🔦 闪光灯完整清单（81 款）

| 类别 | 系列 | 具体型号与卡口 | 数量 | 说明 |
|---|---|---|:---:|---|
| **热靴机顶闪** | **V100 系列** | `V100 C`、`V100 N`、`V100 S`、`V100 F`、`V100 O` | 5 | 融合 **T.hiery** RC9 五卡口增强基线（`T.hiery 开发`）· 全卡口主控单组调节（`tx_gr_scroll`，默认关闭）+ All-Shoot |
| **热靴机顶闪** | **V480 系列** | `V480 C`、`V480 N`、`V480 S`、`V480 F`、`V480 O` | 5 | V480-S 含 Sony MI 6 层原版协议与 5300K/5600K 色温开关 |
| **热靴机顶闪** | **V1 Pro 系列** | `V1Pro-C`、`V1Pro-N`、`V1Pro-S`、`V1Pro-F`、`V1Pro-O` | 5 | — |
| **热靴机顶闪** | **V1 系列** | `V1C`、`V1N`、`V1S`、`V1F`、`V1O`、`V1P` | 6 | — |
| **热靴机顶闪** | **V1mid / Lux Master** | `V1mid N`、`V1mid S`、`V1mid F`、`Lux Master` | 4 | N 为 V1.01，S / F 为 V1.00。三个卡口不互刷。 |
| **热靴机顶闪** | **iT30Pro / iT32 / iT32R** | `iT30Pro C/N/S/F/O/L`（6 款）、`iT32`（普通版）、`iT32 王者荣耀版`、`iT32R`（圆头版） | 9 | `iT32` 与 `iT32R` 融合 **T.hiery** 最新基线（`T.hiery 开发`）· iT30Pro 全卡口主控单组调节（`tx_gr_scroll`，默认关闭）+ All-Shoot |
| **热靴机顶闪** | **V860III 系列** | `V860III-C`、`V860III-N`、`V860III-S`、`V860III-F`、`V860III-O` | 5 | — |
| **热靴机顶闪** | **V860II 系列** | `V860IIC`、`V860IIN`（G1）、`V860II-N`（G3 新板）、`V860IIS`、`V860IIF`、`V860IIO` | 6 | 注意区分 V860II-N G1（`.fri`）与 G3（`.bin`） 主板 |
| **热靴机顶闪** | **TT685 系列** | `TT685C`、`TT685N`、`TT685S`、`TT685F`、`TT685O` | 5 | 一代 G1 `.fri` |
| **热靴机顶闪** | **TT350 系列** | `TT350C`、`TT350N`、`TT350S`、`TT350F`、`TT350O`、`TT350P` | 6 | C/N/S/F/O 为 `.dfu`，P 为 `.bin` |
| **热靴机顶闪** | **V350 系列** | `V350C`、`V350N`、`V350S`、`V350F`、`V350O` | 5 | `.dfu` |
| **外拍 / 影室灯** | **AD100 系列** | `AD100 Pro`、`AD100Pro II` | 2 | AD100Pro II 由 **Eiranya** 贡献 |
| **外拍 / 影室灯** | **AD200 系列** | `AD200`（一代 `.dfu`）、`AD200 Pro`、`AD200 Pro (VerA)`、`AD200 Pro II` | 4 | AD200 Pro II 底层架构由 **Priestess** 逆向 |
| **外拍 / 影室灯** | **AD300 / AD400 系列** | `AD300 Pro`、`AD300Pro II`、`AD400 Pro`、`AD400Pro II` | 4 | — |
| **外拍 / 影室灯** | **AD600 系列** | `AD600/AD600B`（G1）、`AD600M/AD600BM`（G1）、`AD600BM (G3 新板)`、`AD600Pro`（`.dfu`）、`AD600Pro II`、`AD600BM II` | 6 | 注意区分 AD600BM G1（`.fri`）与 G3（`.bin`） 主板 |
| **外拍 / 影室灯** | **AD360II / 大功率影室灯** | `AD360II-C`、`AD360II-N`、`AD1200 Pro`、`P2400` | 4 | — |

### 📡 无线引闪器与接收器完整清单（46 款）

| 类别 | 系列 | 具体型号与卡口 | 数量 | 说明 |
|---|---|---|:---:|---|
| **无线引闪器** | **X3 系列** | `X3-C`、`X3-N`、`X3-S`、`X3-F`、`X3-O`、`X3-L` | 6 | Type-C 手机引闪 + 8 槽预设 + `1/8192–1.3/1` + 精准线性 TTL + All-Shoot |
| **无线引闪器** | **X3 Pro 系列** | `X3 Pro-C`、`X3 Pro-N`、`X3 Pro S`、`X3 Pro-F`、`X3 Pro-O` | 5 | 五品牌常亮灯联控 + 8 槽预设 + `1/8192–1.3/1` + 精准线性 TTL + 全卡口单组调节（`group_controls`，默认关闭）+ All-Shoot |
| **无线引闪器** | **XProII 系列** | `XProII-C`、`XProII-N`、`XProII-S`、`XProII-F`、`XProII-O`、`XProII-L` | 6 | Type-C 手机引闪 + 5 槽预设 + `1/8192–1.3/1` + 精准线性 TTL + All-Shoot |
| **无线引闪器** | **XPro 一代** | `XPro-C`、`XPro-N`、`XPro-S`、`XPro-F`、`XPro-O`、`XPro-P` | 6 | C/N/S/F/O 为 `.dfu`，P 为 `.bin` |
| **无线引闪器** | **X2T 系列** | `X2T-C Z02`、`X2T-C Z01`、`X2T-C`、`X2T-N Z01`、`X2T-N`、`X2T-S Z01`、`X2T-S`、`X2T-F`、`X2T-O`、`X2T-P` | 10 | 全系 Type-C 手机引闪 + 5 槽预设 + `1/8192–1.3/1` + 精准线性 TTL + All-Shoot |
| **无线引闪器** | **X1T 系列** | `X1T-C`、`X1T-N`、`X1T-S`（G1 `.fri`）、`X1T-F`、`X1T-O`（G2 `.dfu`） | 5 | All-Shoot 单拍/群拍（C/S/O 为 C.Fn-08，N/F 为 C.Fn-09） |
| **无线接收器** | **X1R / XR 系列** | `X1R-C/N/S`（G3 `.bin` 3 款）、`X1R-C/N/S`（G1 `.fri` 3 款）、`XR`、`XRS` | 8 | — |

👉 **[查看全部 127 个条目的新增功能、机内入口与原始功能影响](docs/设备清单.md)**　·　[同款两版怎么分？](docs/AI-UPDATE.md)

<a id="ttl-menus"></a>

<details>
<summary><b>🎯 哪些机型能在机内切换 TTL 发射 / 接收？</b></summary>

- **X3 / X3 Pro**：生成时启用「TTL 发射」，X3 Pro 还需开启触屏入口。
- **V100**：发射和接收可分别选择。**iT30 Pro** 的接收菜单依赖「主控 Gr 滑动选组」，切换发射协议还需启用「TTL 发射」。
- **V480、V1mid、X2T、XPro II**：请在生成选项中核对协议。混用原厂灯时优先确认标准协议兼容性。

详见 [菜单与使用条件](docs/历史手册.md#ttl-menus) 和 [群拍、单组与高速同步](docs/SHOOT.md)。

</details>

---

<a id="start"></a>

## 🚀 快速开始与使用动线

### 1. 自行构建（开发者）

**主仓不放成品安装包。** 准备 Python 3.12 和独立虚拟环境，在仓库根目录安装 [依赖](requirements.txt)。选择你需要的平台即可：

| 目标 | 构建工具与步骤 | 本地输出 |
| --- | --- | --- |
| 🖥️ **Windows 便携版** | 在 Windows 环境安装 PyInstaller、Pillow，运行 `python scripts/build_flasher_exe.py` | `dist/OpenFlashStudio.exe` |
| 📦 **Windows 安装版** | 先生成便携版，再用 Inno Setup 6 编译 `installer/OpenFlashStudio.iss` | `dist/` 下的 Setup EXE |
| 📱 **Android 主应用** | 使用 JDK 17 / 21、Gradle 8.7、Android SDK 34 与 Python 3.12；执行 `gradle -p android_trigger :app:assembleDebug` | `android_trigger/app/build/outputs/apk/debug/`，仅调试 |
| 🍎 **macOS** | 在 Mac 安装 PyInstaller，运行同一桌面打包脚本，见 [macOS 指南](docs/MACOS.md) | 本机生成的 `.app`，可按环境打包 `.dmg` |

需要调试源码时，准备好 Python 环境后运行：

```bash
python studio/server.py --port 18780 --open
```

打开 `http://127.0.0.1:18780/`。端口占用时换成 `--port 18781`，按 `Ctrl+C` 停止。网页文件不启动 Python 服务，**不要直接双击 `index.html` 当安装包使用**。本地构建物、运行环境、授权记录和驱动安装组件均不提交到主仓。

### 2. 选择机型 → 配置固件 → 生成结果

1. **选机型**：在「固件定制」按系列筛选，或点击「识别原厂固件」核对文件。文件识别不能代替实物核对。经常用同一套灯，可以保存为「常用组合」。
2. **配参数**：在已选清单逐一核对机型与版本，确认配对设置、功率和功能选项。软件提示授权时见 [QQ群说明](#group)。
3. **看结果**：核对生成记录与目标型号，把导出文件和原厂备份分开保存。校验失败就停下，不要改名强刷。

<a id="before-flashing"></a>

### 3. 刷机前检查与两种使用方式

| 我想…… | 操作 | 是否需要连接设备 |
| --- | --- | :---: |
| **先准备文件** | 在「固件定制」核对并生成，保存文件和记录即可。 | 否 |
| **写入自己的设备** | 先确认原厂工具能识别设备，核对型号、卡口、主板和备份，再按 [快速入门](QUICKSTART.md) 操作。 | 是，一次只接一台 |

> [!WARNING]
> **G1 用 `.fri`、G2 用 `.dfu`，G3 通常用 `.bin`。** 写入中不要拔线、断电或重启；出现黑屏或异常发热应停止使用、安全断电并联系维修。G1 连接问题见 [驱动说明](flasher/drivers/README.md)。

<a id="editions"></a>

### 4. OpenFlash / LumaFlash 并行版怎么选？

**默认使用 OpenFlash。** 在 Python 源码工坊里，勾选支持的机型后，直接在右侧「已选」清单选版本；窄屏点「查看」。同一批可以按机型分别选择，**没有全局「固件引擎」切换栏**。

| 系列 | 版本与署名 |
| --- | --- |
| **iT30 Pro、X3 Pro、V100、V860III** | 按 [并行机型表](parallel/targets.py) 的具体卡口选择；V100 保留 **T.hiery 开发**署名。 |
| **AD200 一代、AD200 Pro II** | 可分别选择 OpenFlash 或 LumaFlash。 |
| **AD200 Pro、AD200 Pro A（VerA）** | **固定使用 OpenFlash**，两款都不是 Pro II。 |

> Windows 独立包和 Android 应用本轮使用 OpenFlash。**需要并行版时请从带 Python 的源码工坊运行。**

---

<a id="project"></a>

## 🗂️ 项目结构与研究资料

| 目录 | 入口 |
| --- | --- |
| `studio/` | [本机服务与界面](studio/README.md) · [API](studio/API.md) |
| `keypatch/`、`devices/`、`research/` | [命令行与机型模块](keypatch/README.md) · [研究总览](docs/逆向总览.md) · [接入设备](docs/新增设备指南.md) |
| `flasher/`、`ble_bridge/` | [桌面入口](flasher/desktop_launcher.py) · [刷机引擎](flasher/engine.py) · [灯光联动](ble_bridge/gateway.py) |
| `parallel/` | [并行适配范围](parallel/targets.py) · [上游来源和许可](parallel/lumaflash/NOTICE) |
| `android_trigger/`、`android_flasher/` | [Android 主应用](android_trigger/README.md) · [独立刷写工具](android_flasher/README.md)，二者不是同一个 APK。 |
| `openflash_server/`、`openflash_update.py` | [更新中心说明](docs/UPDATE_CENTER.md) · [授权回归测试](openflash_server/test_access.py) |
| `scripts/`、`installer/` | [桌面打包脚本](scripts/build_flasher_exe.py) · [Windows 安装脚本](installer/OpenFlashStudio.iss) · [Android 同步脚本](scripts/sync_android_python.py) |

<a id="tests"></a>

## 🧪 命令行与测试

在独立 Python 环境中安装 [测试依赖](requirements.txt)，从仓库根目录分别运行：

```bash
python -m pip install -r requirements.txt
python -m unittest openflash_server.test_access openflash_server.test_release_store studio.tests.test_update_cli
python -m unittest studio.tests.test_api
python -m unittest flasher.tests.test_flasher
node studio/tests/probe_usb_reliability.mjs
```

完整检查见 [CI](.github/workflows/ci.yml)。部分测试依赖本地合法取得的原厂样本或特定系统权限。模拟通过不代表真机验证通过。提交改动时请说明复现条件、验证结果和未测范围，不要提交原厂文件、构建产物、授权记录、配对预设或签名材料。

---

<a id="faq"></a>

## ❓ 常见问题

<details>
<summary><b>为什么工坊有这个型号，却显示「原版固件未就绪」？</b></summary>

设备库记录的是机型和功能，仓库不附送厂商固件。请核对设备版本和文件来源，使用合法取得的匹配原件。以 [设备清单](docs/设备清单.md) 标明的原厂版本及校验结果为准。

</details>

<details>
<summary><b>试闪能亮，按相机快门却不亮，应该反馈什么？</b></summary>

先核对快门模式、频道、ID 和灯组。把普通同步与 HSS 两次试拍的快门速度、模式和结果分别记下来。详见 [原版排错问答](docs/历史手册.md#faq)。

</details>

<details>
<summary><b>只想让 AI 帮我查机型，能不能不动设备？</b></summary>

可以。把 [AI-HELP.md](AI-HELP.md) 和型号交给能操作本机的助手，说明「只查型号，不下载、不刷写」。不要把密码、密钥或配对文件发到聊天里。

</details>

---

<a id="group"></a>

## 💬 交流群与软件授权

**下载和使用分开。** 开放期间下载安装包不需要验证码。生成固件、进入 G1–G3 刷机台前，点「输入授权码」，用群里公布的当轮授权码联网验证。关闭新授权后，已通过当轮验证的客户端仍可联网使用；下次重新开放换码后须再验证。

<div align="center">

**📱 QQ 群号：[546820728](https://qm.qq.com/q/546820728)**

<img alt="Godox固件研究工坊 QQ 交流群二维码" src="docs/images/qq_group_crop.jpg" width="280">

<sub>手机可长按图片识别二维码，或直接搜索群号 <b>546820728</b> 加入</sub>

</div>

> [!IMPORTANT]
> **群授权码不是设备配对密钥。** 群码填在「软件授权」，KEY 用来给自己的灯和引闪器配对，两者不要混填。

<a id="contribute"></a>

## 🤝 问题反馈与贡献

请把 Bug 统一提交到 [GitHub Issues](https://github.com/shengmojiaogexing/godox-firmware-lab/issues)，写清**型号和卡口、主板版本、软件版本、使用场景、复现步骤和实际现象**。附图或视频前请遮住密钥、授权码和个人信息。

> 例如：我用的是 **X3 Pro S + AD200 Pro II**，普通同步时能亮，开 HSS 后按相机快门不亮，但按引闪器试闪键正常。

提交 PR 请注明测试组合、复现方式和仍需真机确认的部分。新机型请附 [接入记录](docs/新增设备指南.md)，不要提交厂商文件或私有配置。

---

## 🤝 社区友情链接 / 免费工具推荐

<table>
  <tr>
    <td align="center" width="120">
      <a href="https://scrm.s9vc.cn" target="_blank" rel="noopener noreferrer">
        <img alt="绘星所-免费二摄工具箱" src="docs/images/sponsor_huixingsuo.jpg" width="92" style="border-radius:10px;">
      </a>
    </td>
    <td>
      <a href="https://scrm.s9vc.cn" target="_blank" rel="noopener noreferrer"><b>绘星所 - 免费二摄工具箱</b></a><br>
      个人主页托管 · 一键生成接单图 · 面向二次元摄影师的免费实用工具箱<br>
      🔗 访问地址：<a href="https://scrm.s9vc.cn" target="_blank" rel="noopener noreferrer">https://scrm.s9vc.cn</a>
    </td>
  </tr>
</table>

---

<a id="credits"></a>

## ⚖️ 许可与致谢

- 本项目原创代码与文档：**[GPL-3.0-or-later](LICENSE)**。厂商固件与第三方组件不在许可范围内，详见 LICENSE 末尾的「许可范围说明」。
- **社区贡献署名**：
  - **Godox AD200 Pro II（`ad200proii_mask`，V1.05 底层同步字代码洞架构）**：由 **Priestess（[@PriestessVFTS](https://github.com/PriestessVFTS)）** 独立逆向、编写补丁模块并完成实机验证（许可：GPL-3.0-or-later，详见 [`devices/ad200proii/README.md`](devices/ad200proii/README.md)）。
  - **Godox iT32 V1.18（`it32-v1.18-x5-gr-test3`）、圆头版 iT32R V1.02（`it32r-v1.02-test5`）& Godox V100 全五卡口 C/N/S/F/O（`v100-rc9-rtc-standby-test1`）**：由 **T.hiery（[@ggssghatsys-beep](https://github.com/ggssghatsys-beep)）**（[`godox-low-power-firmware`](https://github.com/ggssghatsys-beep/godox-low-power-firmware)）开发并融合进 Studio，工坊界面已为 `iT32`、`iT32R` 与 `V100 C/N/S/F/O` 全 7 款机型特化标注 **`T.hiery 开发`** 专属徽章。
  - **Godox AD100 Pro II 完整支持（V1.07 独立 KEY 菜单项 #14、1/1024、1.1/1 满放与主屏徽章）& macOS 原生启动层 / HID 刷写器（根目录的 `.command` 启动器 / `scripts/*.sh` / `tools/macflash` / `docs/MACOS.md`）**：由 **[@Eiranya](https://github.com/Eiranya)**（PR #5 / PR #6）开发并合并进主线。
  - **Godox AD100 Pro II 样本与实机二分反馈**：感谢 Issue #2 社区贡献者提供的原版固件样本与真机排查报告。
  - **LumaFlash 并行版、V1mid S / F 适配参考**：感谢 [VailElla 与 LumaFlash 贡献者](https://github.com/VailElla/LumaFlash)。保留 [上游 NOTICE](parallel/lumaflash/NOTICE) 与 [本轮来源和范围说明](docs/OPENFLASH-20261229.md)。
  - **全卡口主控单组调节、All-Shoot 群拍、HSS / 低功率与 Direct EV 扩展、X3 Pro 显示及 iT32 设置页修复（PR #47 / #52 / #56）**：由 **[@VailElla](https://github.com/VailElla)** 开发并合并进主线；新增 `docs/SHOOT.md` 与 `verify_hss.py` / `verify_direct_ev.py` / `verify_shoot*.py` / `verify_x3pro_display.py` 等离线回放。
- 相关独立项目：[**Godox-S3-Trigger**](https://github.com/YuchanHu/Godox-S3-Trigger) —— ESP32-S3 引闪器固件（GPL-3.0-or-later），本项目的协议结论与抗重放物理层实测与其净室实现互为交叉验证。
- 技术栈：[Unicorn](https://www.unicorn-engine.org/) · [Capstone](https://www.capstone-engine.org/) · [Ghidra](https://ghidra-sre.org/)

> 本项目与Godox官方无关，未获其授权或背书。所有商标归其各自所有者。

**权利人通知与下架通道**：[LEGAL.md](LEGAL.md)。项目提及的品牌与商标归各自权利人所有。

---

<a id="changes"></a>

## 📜 更新日志

### 2026 年 12 月 29 日 · 源码维护记录（安装包另行开放）

- **设备库**：补充 V1mid S / F，区分 X3 Pro N V1.14 两个原厂修订；详见 [本轮维护记录](docs/OPENFLASH-20261229.md)。
- **固件定制**：宽屏三列、窄屏两列；常用组合、原厂文件识别和已选清单放在选机型这一步。
- **使用与发布**：固件生成与刷机台共用当轮软件授权。[主项目](https://github.com/shengmojiaogexing/godox-firmware-lab) 与 [安装包子仓](https://github.com/shengmojiaogexing/OpenFlash-Releases) 分开维护。

👉 [查看原版机内图标、完整问答和历版更新日志](docs/历史手册.md#history)

<div align="center">
<sub>如果这个项目对你有帮助，欢迎点个 ⭐ Star</sub>
</div>
