<div align="center">

# Godox Firmware Lab · 神牛固件研究工坊（V9.1.2-r12）

### ⭐ 请给主项目 [shengmojiaogexing/godox-firmware-lab](https://github.com/shengmojiaogexing/godox-firmware-lab) 点 Star。

**📸 神牛闪光灯 / 引闪器 / 接收器 · 开源固件研究、功能增强与 G1–G3 统一刷机工坊**

**📱 X3 / X2T / XPro II 共 22 款引闪器 Type-C OTG 手机引闪 · `A–F & 0–9` 16 分组 · 多槽位预设 · Direct EV TTL 精准线性测光 · HSS 高速同步 · All-Shoot 群拍与单组调光**

**🔦 81 款闪光灯 / 38 款引闪器 / 8 款接收器** · KEY 私有配对与 AR 抗重放 · 常亮灯协同中控 · 原厂文件识别 · 免导出直刷 · 离线验证 · Windows / Android 更新中心

[![GPL-3.0-or-later · V9.1.2-r12 · 127 个设备条目](docs/images/review-20261229/project.svg)](#models)
[![Python 3.10+ · Windows / Linux / macOS](docs/images/review-20261229/python.svg)](#start)

[📘 易读版](QUICKSTART.md)　·　[📱 设备清单](docs/设备清单.md)　·　[🖼️ 界面预览](#preview)　·　[💬 交流群](#group)　·　[🐛 问题反馈](https://github.com/shengmojiaogexing/godox-firmware-lab/issues)

</div>

> [!IMPORTANT]
> **📌 两个仓库怎么选？源码长期开放，安装包定期开放。**
>
> 🧪 **[主项目 · godox-firmware-lab](https://github.com/shengmojiaogexing/godox-firmware-lab)**：这里长期维护研究资料、源码、测试与构建脚本。不提供预编译程序、驱动安装包或开箱即用的运行环境。下载源码后请自行准备开发环境并构建。
>
> 📥 **[本轮安装包下载 · OpenFlash-Releases](https://github.com/shengmojiaogexing/OpenFlash-Releases/releases)**：**2026 年 12 月 29 日 — 2027 年 1 月 3 日 23:59（北京时间）**。展开 **Assets**，选择 Windows 安装版 / 便携版 EXE 或 Android APK。下载无需群码，软件授权见 [QQ 群公告](#group)。
>
> **到期后**，仅收起安装包子仓、关闭新授权。已通过本轮授权的客户端仍可联网使用，主仓和应用更新中心不受影响。下轮换码后需要重新验证。非开放期访问子仓可能显示 404。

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

<a id="maintenance"></a>

## 📌 项目维护状态与更新政策

> [!IMPORTANT]
> - **主仓长期提供源码**。这里维护项目实现、开源研究资料、设备说明和测试。主仓的源码 ZIP 不是安装包，下载后请按 [构建说明](#start) 准备环境。
> - **安装包定期开放**。[OpenFlash-Releases](https://github.com/shengmojiaogexing/OpenFlash-Releases) 维护 Windows 安装版、便携版和 Android APK。子仓未开放时可能返回 404，主仓不受影响。
> - **当前测试版**：Windows `9.1.2-r12`、Android `4.4.1`（`versionCode 20`，沿用此前调试证书）。尚未完成真机刷写验收。测试版请勿用于工作设备。
> - **已安装用户**：更新中心单独提供软件更新、签名内容包与公告。固件规则更新要重启工坊才生效；更新本身不会把文件写进灯里。
> - **机型维护**：原厂同版本可能有修订，除版本号还要看卡口、主板、文件大小与摘要。收录、离线验证和实机测试分开记录。
> - **定制固件更新。** 新脚本随源码提供。AI 可以查这台设备上次正常使用的版本，保留配对，按你的要求更改选项。你确认后再写入，开机检查后告诉它结果。[查看步骤和同款两版的处理方法](docs/AI-UPDATE.md)。

---

<a id="feedback"></a>

## 📢 使用、提问与反馈须知（刷机与提问前必读）

> [!WARNING]
> **先查资料，再提问题。** 项目由个人利用业余时间维护，不提供代刷服务。
>
> 1. **不知道选哪款？** 先读 [五分钟入门](QUICKSTART.md)，对照 [设备矩阵](#models) 和 [设备清单](docs/设备清单.md)。能查到机型不等于手里的设备已经完成硬件确认。
> 2. **报错统一走 [GitHub Issues](https://github.com/shengmojiaogexing/godox-firmware-lab/issues)**。写明型号、卡口、主板、软件和内容包版本、触发场景、预期与实际现象。请附脱敏图片或视频，不要附授权码、配对密钥或厂商固件。
> 3. **现场例子**：`X3 Pro S + AD200 Pro II，普通同步正常，开 HSS 后试闪能亮，按相机快门却不亮。` 最好再补上相机型号、快门速度、M / TTL 模式和复现频率。

---

> [!IMPORTANT]
> **知识产权权利人 / Rights Holders**
> 本项目为**个人、非官方、非商业**的互操作研究项目，与Godox**无任何隶属或授权关系**。
> 若您认为本项目侵犯了您的权益，请见 **[LEGAL.md](LEGAL.md)**，或通过 [GitHub Issues](https://github.com/shengmojiaogexing/godox-firmware-lab/issues) / `54169606+shengmojiaogexing@users.noreply.github.com` 联络。
> 我们承诺在 **72 小时内**配合删除或修改，**无需律师函或正式法律文书**。
> If you believe this project infringes your rights, please open a [GitHub Issue](https://github.com/shengmojiaogexing/godox-firmware-lab/issues) or reach out via [LEGAL.md](LEGAL.md) —
> we will remove or modify the content within **72 hours**, no formal legal notice required.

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

## 📖 目录

- [📘 易读版（独立文件 · 5 分钟上手）](QUICKSTART.md) · [🧠 30 秒上手](#quickstart-30)
- [项目维护状态与更新政策](#maintenance) · [使用、提问与反馈须知](#feedback)
- [十大核心亮点](#features) · [这是什么](#about) · [核心功能与优势](#compare)
- [界面预览](#preview) · [工作原理与三层抗重放架构](#principles)
- [设备支持矩阵（127 个条目）](#models) · [闪光灯与引闪器机内图标](#icons)
- [快速开始与使用动线](#start) · [刷机前检查](#before-flashing)
- [安装版、自动更新与 G1 驱动](#updates) · [命令行工作流](#cli)
- [项目结构](#project) · [逆向与研究资料](#research) · [接入新设备](#new-device) · [测试](#tests)
- [常见问题](#faq) · [交流群与授权](#group) · [贡献](#contribute)
- [许可与致谢](#credits) · [法律声明与权利人通知](#legal) · [更新日志](#changes)

---

<a id="features"></a>

## 🌟 十大核心亮点

1. **📱 手机 Type-C OTG 直连引闪专业闪光灯（X3 / X2T / XProII 全系 22 款）**：支持手机通过 **Type-C OTG 数据线直连 X3（6 款）、X2T（10 款）或 XProII（6 款）引闪器**（统一 `VID 0x0483 / PID 0x572B` 片上 USB 2.0 FS HID 协议栈，**亚毫秒级无感低延迟触发**），配合悬浮窗 / 联动手机原生相机快门即可直接引闪全系闪光灯，并实时调节 `A–F / 0–9` 功率、开关造型灯与切换 CH/ID（X3 更支持 EP1 IN 机身旋钮/快门双向反向联动常亮灯）；关机仍 保留官方 G3 固件升级。
2. **🎛️ A–F + 0–9 共 16 分组**：对齐 AD200 Pro II 的分组方式，把主灯、轮廓灯、背景灯分别放进独立组。主控与从灯都要支持所选组号，老机型可操作的组数以 [设备清单](docs/设备清单.md) 为准。
3. **⚡ 全系列扩展 `1/1024 – 1.1/1` 全功率段（主力引闪器与外拍灯支持 `1/8192` 与 `1.3/1` 自选）**：向下支持大光圈近距补光所需的 `1/512`、`1/1024` 超微功率，**X3 / X3 Pro / X2T / XProII 全系 27 款主力引闪器 + AD100 Pro / AD200 Pro / VerA / AD200 Pro II（普通 M 与 M HSS 实验档） / AD200 一代** 更支持自选下探至 **`1/2048`、`1/4096`、`1/8192`**；向上采用 **途径 A（不改动高压电容充电目标电压、绝不跳过 `1/1`）** 提供 `1.1/1` 默认满放档，上述主力机型还支持自选高风险 **`1.3/1` 娱乐超频档**（仅作个人娱乐测试，严禁高频连闪，烧机自负）。
4. **🛡️ KEY 私有配对，减少同场串闪**：原来的频道和无线 ID 继续保留。同一套灯具与引闪器使用相同配对值；与原厂灯混用时先切回标准通信模式。
5. **🔐 AR 抗重放与独立密钥**：兼容机型可在 KEY 基础上启用 AR。支持随机密钥、口令或文件派生。共用机位请提前核对模式与配置，配对文件只留本机。
6. **📷 多机位拍摄与独立预设**：按机位保存分组、功率与通信设置。机内预设和桌面端「常用组合」用途不同：后者只存机型选择，不保存配对秘密。
7. **💡 五品牌常亮灯协同与造型灯联动**：Studio 和手机端提供 Godox、智云、斯丹德、爱图仕 / Amaran、影器 INKEE 相关控制入口。不同型号使用的连接方式、亮度范围、颜色和特效各不相同；支持某品牌不等于所有灯都能由机内蓝牙直接操控。
   - **GC150 实测边界** · [X3 Pro S 免拆直控实验与复现文件](research/x3pro_gc150/README.md)记录了主控回传、iPhone 广播和两轮实灯测试。原装机内蓝牙直接控灯尚未验证成功。
8. **🔌 G1 / G2 / G3 三代合一免导出自动直刷（告别三套官方升级软件）**：自研兼容 G1（`.fri` ATxmega DFU）、G2（`.dfu` ST DfuSe）与 G3（Legacy / V2.0 USB HID）的全协议刷机引擎，支持统一设定密钥、抗重放、`TX_ID` 与**最低/最高功率自选**，加入待刷队列后插线自动识别对应设备并在内存中直接刷写（同代多机严格防误刷拦截，支持一键恢复原版；提供 Windows `.exe` 与 macOS `.app`/`.dmg` 一键打包脚本）。
9. **🎯 Direct EV TTL 与 HSS**：按机型提供精准线性协议、测光修正和高速同步支持。X3、X3 Pro、V100、iT30 Pro 等机型的入口与生成选项有关。混用原厂灯时先核对标准协议；菜单位置和限制见 [TTL 发射与接收](#ttl-menus)。
10. **🚀 主力引闪器全能力大满贯（`1/8192–1.3/1` + 机内多槽位预设 + `A–F & 0–9` 16 分组 + Type-C 手机直连）**：**X3（6 款）、X3 Pro（5 款）、X2T（10 款）、XProII（6 款）** 全部齐平支持 **`1/8192–1.3/1`** 宽功率调节（上下限完全自选）、**机内多槽位掉电原子预设**（X3/X3 Pro 8 槽 P1–P8 快捷入口、X2T 独立 2 KB Flash 页 5 槽 SAVE/LOAD、XProII 原生 5 槽 PRE SETTING 加固防回滚）以及完整的 **`A–F + 0–9` 16 分组**；同时 **X3（6 款）、X2T（10 款）、XProII（6 款）共 22 款引闪器全线支持 Type-C OTG 线直连手机引闪与实时调参**（零外接硬件、片上全速 USB HID 协议栈、零文件长度变化；注：一代 `.dfu` XPro 与 AVR X1T 受 64 KB/14 KB 芯片 Flash 物理空间限制，保留 `1/1024–1.1/1` + 16 组 + 精准线性 TTL）。**PR #52 新增**：**98 个主控**支持机内 **All-Shoot 单拍（ONE）/ 群拍（ALL）** 切换，**X3 Pro / V100 / iT30Pro 共 16 款**支持全卡口主控单组调节（默认关闭），并修复 HSS 快门/低功率与 X3 Pro 显示问题；详见 [`docs/SHOOT.md`](docs/SHOOT.md)。

---

<a id="about"></a>

## 🎯 这是什么

灯和引闪器分工不同。引闪器接收相机快门信号，向分组内的灯发出指令；有些机顶灯也能当主控。多人共用一个摄影棚时，即使每套设备都能正常试闪，仍可能遇到相同频道、相同无线 ID 下的串闪，或者老灯看不懂新主控的指令。

**工坊解决的是这三件事**：先把机型、卡口、原件与生成规则对应起来；再让同一套设备使用相同的配对与调光协议；最后把「制作文件」和「向设备写入」分开，便于核对、保留记录和恢复。

| 状态 | 适合什么时候用 | 搭配要求 |
| --- | --- | --- |
| `KEY OFF` | 与未修改的原厂灯混用 | 选择兼容的原版指令，核对 CH、ID 与组别。 |
| `KEY ON` | 自己的一套灯具独立配对 | 主控和从灯使用同一套配对设置。 |
| `AR` | 支持该模式的设备需要额外保护 | 主控与从灯均须支持，保持密钥与模式一致。 |

软件的 **QQ 群授权码**只用来验证工坊使用权限，既不是无线 ID，也不是上表里的 KEY。

---

<a id="compare"></a>

## ✨ 核心功能与优势

| 维度 | 核心能力 | 相比原版 / 旧版改版的优势 |
|---|---|---|
| 📱 **127 个设备条目** | 81 款闪光灯 + 38 款引闪器 + 8 款接收器，包含主板与卡口修订 | 新增 V1mid S / F，X3 Pro N 同版两种原件分开核对。 |
| 📲 **手机 Type-C 直连引闪** | **X3（6 款）+ X2T（10 款）+ XProII（6 款）共 22 款**内置统一 Type-C USB 2.0 FS HID 引擎（`0x0483:0x572B`），手机 OTG 直连悬浮窗/系统相机即可亚毫秒引闪 | 无需外接桥接盒，开机插线即可实时引闪、调 `A–F/0–9` 功率、控造型灯与切 CH/ID，关机 保留官方 G3 刷机 |
| 🎯 **精准线性 TTL（Direct EV TTL）** | 覆盖 98 个发射端与 83 个接收端（60 款灯兼收发），32-bit 饱和防下溢/上溢 + `0xE0..0xE5` 线性协议（`8 units/EV`）；机顶灯主控/接收端同时支持修复版 `0xB9` | 根治负 FEC `+3 EV` 爆闪、高 ISO 归零与 HSS 越界等测光缺陷；已改机灯用线性帧、未改机灯切回「标准原版协议」或机顶灯 `0xB9` 兼容取电，支持 `1/1–1/8192` 线性 TCM |
| 🎬 **All-Shoot 群拍 + 全卡口主控单组调节** | **原统计的 98 个主控**支持机内单拍（ONE）/ 群拍（ALL）切换；X3 Pro / V100 / iT30Pro 共 **16 款**支持主控单组调节（默认关闭），新增 **53 个**机内菜单入口 | 两位摄影师共用一套灯时可各自保留 A–F/0–9 组参数，切回本机重新下发；入口、分组范围与复测见 [`docs/SHOOT.md`](docs/SHOOT.md) |
| 🔄 **双端更新与公告** | Windows 安装版与 Android 主应用分别检查核心版本，内容包单独验签 | 源码仓长期开放，预编译包由子仓定期提供。已安装用户在应用内查看更新。 |
| 📖 **使用说明自动更新** | EXE 顶栏新增「使用说明」入口（`/readme`）：打开即自动从更新中心拉取 GitHub `main` 最新 `README.md` 并渲染，带目录、来源 commit/更新时间、刷新与离线内置回退 | 文档更新无需重装 EXE；README 中的相对图片/链接自动改写为 GitHub 地址；详见 [`docs/UPDATE_CENTER.md`](docs/UPDATE_CENTER.md) |
| 🔌 **G1 驱动一键安装（V860II 兼容）** | 刷机台新增 G1 驱动面板：V860II 等 `03EB:2FED` 设备可一键安装随包 libusb-win32 驱动（UAC，可离线预装）；2FEA 等其它 G1 型号内置 Zadig 兜底；扫描支持 libusb0 符号链接/WinUSB 接口兜底 | 解决 V860II G1 刷机需手动用 Zadig/官方工具装驱动、驱动不识别的问题；驱动来源与许可见 [`flasher/drivers/README.md`](flasher/drivers/README.md) |
| 🖥️ **既往菜单和显示修复（2026-12-20）** | XPro II 的 S/F 菜单跳转、六卡口背光 / KEY 标题、X2T / XPro / XPro II 的 STEP 完整功率、V480 / V1 mid 设置返回、iT32R KEY 开关、AD1200 Pro / AD600BM II / Pro II 状态栏、V1 / V1 Pro / V860 III 的 1/1024 补偿符号 | 原有步长、选项编号和保存值保留；更新内容包并重启后重新生成并刷入；详见本次更新日志 |
| 📱 **XPro / X1T 安卓生成修复** | 安卓可用已下载的 DFU 为 XPro C/N/S/F/O 与 X1T F/O 生成；不再重复从源码目录找文件 | 修复“已有文件仍提示缺少”；安卓默认生成从 118/125 恢复到 125/125（当时机型范围），7 个版本 54 组样本一致，损坏输入仍被拒绝（PR #61） |
| 🤖 **AI 和本机自动操作** | 安装工坊、查本机记录、沿用配对、更新规则、制作并校验压缩包 | 经你同意后预检、写入、检查和恢复。[给 AI 的短说明](AI-HELP.md) · [详细步骤](docs/AI-UPDATE.md) |
| **KEY 配对菜单** | 不同设备提供的选项不同。部分型号复用已有设置。 | iT32R 的「引闪 KEY」只有开和关。请查[各机型的菜单和限制](docs/设备清单.md)。 |
| 🧩 **机内 KEY 菜单** | 视设备空间使用独立新增槽位或复用原有入口 | 先查看各机型的功能影响，尤其是复用原有菜单的机型。 |
| 🛡️ **AR 抗重放** | 兼容机型支持滚动计数和消息校验 | 两端应配置一致；具体支持能力取决于硬件和固件版本。 |
| 🎛️ **16 分组全系互通** | 全系支持 `A–F` + `0–9` 共 16 分组 | 统一对齐 AD200 Pro II 线协议（`0..9=0x00..0x09`、`A..F=0x0A..0x0F`、`ALL=0x50`），多灯复杂布光彻底打通 |
| ⚡ **1/1024 .. 1/1 .. 1.1/1（可选 1/8192 & 1.3/1）** | 支持 `1/512`、`1/1024` 超微功率（10 款主力实验支持至 `1/8192`），以及 `1.1/1` 满放档与可选高风险 `1.3/1` 娱乐超频档；M 高速同步沿用所选的功率范围 | 采用**途径 A（不改动高压电容目标电压）**，严格单调阶梯绝不跳过 `1/1`，彩屏/触屏动态缩字防溢屏；`1.3/1` 明确标注娱乐自负；低功率实验档在硬件下限附近可能无差别或不稳定 |
| ⏱️ **HSS 快门与低功率修复（PR #52）** | X3 Pro / AD200 Pro II 的 Direct EV + HSS 保留 B3 同步标志并发送完整 `D5 19` 快门；B6 仅在协议要求时预装快速触发；M HSS 的显示回写、拨轮、拖动、接收与计时器查表修正 | 修复 HSS 下只发 `D5`、灯端等待完整快门指令的问题；M HSS 沿用所选功率范围（AD200 Pro II 默认可选 1/1024、实验可选 1/8192；iT30 Pro 手动调节可拖过 1/16）；档位仅表示控制指令，未经实灯测光标定 |
| 🚫 **独立关闭光控（NO-OPT）** | 热靴机顶闪专属 C.Fn `NO-OPT / 关闭光控` 开关 | 模式切换一键跳过/隐藏 S1/S2 光敏与光学主从，防止现场他人闪光误触发 |
| 🔤 **术语与版本现代化** | 全系点阵/彩屏 `MASTER → TX`、`SLAVE → RX`，统一显示版本号 `V9.1.2`（段码 `9.1`） | 界面直观现代，刷入后开机/菜单一眼确认改版状态 |
| 💡 **智云 / Godox / 斯丹德 / 爱图仕 Amaran / 影器 INKEE 五品牌常亮灯联控 + 闪光模式** | X3 Pro / Studio / Android 统控五品牌常亮灯（含 **Amaran Pano 60c** Telink BLE SIG Mesh 2300–10000K / G-M / HSI & `amaran.db` 密钥一键导入，以及 **INKEE 金乌 GC30–GC150 / GCA / CC700** 无连接 BLE 广播）与 HYBRID 闪光同步；AD Pro II / V100 等支持造型灯闪光模式 | 一台 X3 Pro 或电脑/手机同时控闪光灯与**智云 / Godox / 斯丹德 / 爱图仕 Amaran / 影器 INKEE** 常亮灯，开启闪光模式后空闲自动压至 0% 不晃眼省电、快门瞬间恢复目标亮度同步曝光 |
| 🖥️ **Aurora 极光版四工作区一体化中控** | 集成 **「固件定制」「G1-G3 刷机」「协同中控」「设备清单」** 四大工作区，支持统一配置最低/最高功率、USB 自动侦测与免导出内存连刷；提供独立打包的 `OpenFlashStudio.exe` / macOS `.app` | 告别安装官方 G1/G2/G3 三套升级软件及手动导出文件，127 款设备秒级响应，跨代协议防误刷拦截 + 同代多机确认防变砖 |
| 🔬 **离线验证** | 文件摘要、格式、静态断言；满足条件时运行 Unicorn 或 AVR 模拟回放 | 可发现文件和选项不匹配，不能代替闪光、温升、USB 写入或真实测光测试。 |

### 与Godox 官方固件核心差异对比

| 功能维度 | 官方原版固件 | 本项目 V9.1.2 增强固件 |
|---|---|---|
| **无线隔离与防串闪** | 仅 `ID 00–99`（全球共用 100 个公开同步字），漫展/多机位易串闪 | 独立 `KEY` 菜单支持自定义 16 位私有密钥（`KEY ^ ID` 双维隔离）+ 频偏 + 硬件白化，一键切 `OFF` 随时兼容原版 |
| **防录制重放爆闪** | 4B 静态明文无加密，易被低成本 ESP32-S3 / SDR 录制重放 | 独立 `AR` 开关：`12B SPECK-64/128` 滚动码 + 32-bit MAC + 封堵 `0x1A` 盲闪，空口 `640–768µs` 硬反制 ESP32-S3 抓包重放 |
| **最低 / 最高功率与机内预设** | 多数仅 `1/128` 或 `1/256` 起步，最高 `1/1`；X3 / X2T 无机内分组预设 | 刷机自选最低（原版 / `1/512` / `1/1024` / 主力引闪器与外拍灯实验 `1/8192`）与最高（`1/1` / `1.1/1` / `1.3/1`）；X3 / X3 Pro / X2T / XProII 全面支持多槽位掉电预设 |
| **多灯分组协议** | 不同代际组数不统一 | 支持的机型可用 A–F 与 0–9；混用时以两端都支持的组为准。 |
| **TTL 测光与无线协议** | 原版多卡口存在负 FEC 下溢爆闪、8-bit 回绕黑片、高 ISO 归零及阶梯非线性误差 | **98 个发射端 / 83 个接收端**升级 **Direct EV TTL（`0xE0..0xE5`；机顶灯主控/接收端另兼容修复版 `0xB9`）**，32-bit 饱和防爆闪/黑片；引闪器精准模式需配套灯端固件，未改机灯切回标准原版协议即可；支持 All-Shoot 单拍/群拍与 HSS 功率修复 |
| **手机直连专业闪光灯** | 无原生 USB 直连触发方案 | **X3 / X2T / XProII 全系 22 款**内置 Type-C USB HID 亚毫秒触发（X3 Pro 等亦支持 BLE），手机原相机/悬浮窗直闪全系闪光灯 |
| **跨品牌常亮灯与造型灯** | 仅单品牌基础控制，造型灯无同步闪光 | X3 Pro 统控**Godox / 智云 / 斯丹德 / 爱图仕 Amaran / 影器 INKEE** 五品牌常亮灯 + 16 步编程；支持常亮灯/造型灯 **HYBRID 闪光同步模式**（空闲 0%，快门瞬亮） |
| **机顶闪防光敏误触 & UI** | 切换模式需反复经过 S1/S2 光控；老款称 `MASTER/SLAVE` | 热靴闪专属独立 **屏蔽光控（NO-OPT）**；全系术语统一现代化为 `TX / RX`，版本显示 `V9.1.2` |
| **刷机升级方式** | 需按代际分别安装官方 G1 / G2 / G3 三套软件并手动选包 | 自研 **G1 / G2 / G3 三代合一免导出直刷台**，统一配好密钥与功率后插线自动识别连刷，支持一键恢复原版 |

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

<details>
<summary><b>🖼️ 展开查看经典界面：G1–G3 免导出刷机台与常亮灯协同中控</b></summary>

<div align="center">
  <img alt="历史界面 · G1-G3 统一刷机台" src="docs/images/studio_flasher.png" width="880">
  <br>
  <sub>旧版刷机台 · 设备识别、文件校验、待刷清单与任务进度。新版进入前会先验证软件授权。</sub>
  <br><br>
  <img alt="历史界面 · 常亮灯与手机协同" src="docs/images/studio_synergy.png" width="880">
  <br>
  <sub>旧版协同中控 · 不同品牌的连接路径和能力不同，按当前应用和实测设备为准。</sub>
</div>

</details>

---

<a id="principles"></a>

## ⚙️ 工作原理与三层抗重放架构

### 1. 原位补丁与离线验证管线

```text
┌─────────────┐      ┌──────────────┐      ┌──────────────┐      ┌─────────────┐
│  原版固件    │ ───▶ │  keypatch    │ ───▶ │  Unicorn     │ ───▶ │  打补丁固件  │
│  .bin/.dfu  │      │  原位代码洞   │      │  2.1.4 仿真  │      │  等长可直刷  │
│  /.fri      │      │  + 容器重签   │      │  + 叶BL审计   │      │  V9.1.2     │
└─────────────┘      └──────────────┘      └──────────────┘      └─────────────┘
                            │                      │                     │
                     独立 KEY/AR 菜单       执行真实 ARM/AVR        官方 G3 / DFU
                     16组 + 功率 + 抗重放    校验每项功能 PASS       工具直接刷写
```

每台设备在 `keypatch/devices/<id>.py` 中实现统一接口：
- `apply(data, key, options=...) -> (patched, patch_log)` —— 原位打补丁，**不改变文件长度**，自动处理 G3 V2.0 容器 MD5、ST DfuSe CRC32 与 G1 `.fri` Intel HEX 封装；
- `verify(patched, key, options=...) -> [(ok, msg), ...]` —— 静态字节 + Unicorn 机器码逐项断言。

### 2. 三层抗重放与兼容模式

| 层次 | 在工坊里确认什么 | 为什么影响拍摄 |
| --- | --- | --- |
| 配对隔离 | 频道、无线 ID、KEY 开关、配对预设 | 普通配对和私有配对不是同一模式。 |
| 无线参数 | 发射端与接收端所属系列、可用模式 | 部分早期 G1 接收器空间有限，不能把新版能力视为所有老机的共同能力。 |
| 帧校验与计数 | AR 开关、配对值、主控机位 | 模式不一致时，接收端可能拒绝指令。请先用兼容组合验证。 |

**离线验证看什么？** 首先确认原始文件是否为已登记修订，再检查补丁、输出容器和校验字段。具备模拟条件时还会运行相应回放。离线通过不代表真实相机的热靴时序、闪光能量、灯管温升或 USB 连接已通过实测。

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
| **外拍 / 影室灯** | **AD100 系列** | `AD100 Pro`、`AD100Pro II` | 2 | AD100 Pro II 由 **Eiranya** 贡献。第 14 项 KEY 支持掉电保存；**AR 目前与 ON 相同，尚未启用抗重放**。 |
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

<details>
<summary><b>🧩 展开查看设备家族、架构、文件格式、KEY 入口和增强能力</b></summary>

> 下表按硬件家族和功能归类，部分系列会交叉出现，不能按行相加。总数以顶部机型清单为准。

| 设备家族 | 数量 | 代表机型 | 架构 / 格式 | 机内 KEY 开关（独立槽位） | 核心增强能力 |
|---|:---:|---|---|---|---|
| **X3 / X3 Pro 系列** | 11 | X3-C/S/N/F/O/L、X3 Pro-C/S/N/F/O | Cortex-M4 (`.bin`) | 触屏独立「KEY模式」`OFF / ON / 抗重放`（掉电记忆） | Type-C / BLE 手机引闪 + 8 槽预设 + 精准线性 TTL + 三层 AR + 16 组 + `1/8192..1.3/1` + X3 Pro 五品牌常亮灯编程 + X3 顶栏重排/电量行 + All-Shoot + X3 Pro 全卡口单组调节 |
| **XProII / X2T / XR 系列** | 18 | XProII 全系（6）、X2T 全系（10）、XR/XRS | Cortex-M0/M4 (`.bin` / G3) | C.Fn 末尾独立 `KEY` 项（原版 LIGHT/BEEP 保留） | **X2T×10 & XProII×6 全线支持 Type-C OTG 手机直连引闪（USB HID）** + 5 槽预设 + 精准线性 TTL + 三层 AR + 16 组 + `1/8192..1.3/1` + All-Shoot + V9.1.2 |
| **AD100 / AD200 / AD300 Pro** | 3 | AD100 Pro、AD200 Pro、AD300 Pro | Cortex-M0 (`.bin`) | C.Fn 独立 `KEY` / `F9`（即时生效，掉电保存） | 三层 AR + 16 组 + 1/1024..1.1/1（AD100/200 可选 1/8192 & 1.3/1）+ TX/RX |
| **AD100 Pro II** | 1 | AD100ProII | Cortex-M4 (`.bin` / G3) | 独立新增第 14 项 `KEY`，保留 `Delay / 延时` | 三态掉电保存，主屏 KEY / AR 徽标；**AR 与 ON 的配对行为相同，尚未启用抗重放**。最低功率可选 1/256、1/512、1/1024，1.1/1 独立开关。 |
| **AD200/300/400/600 ProII & iT 系列** | 14 | AD200ProII³、AD300/400/600ProII、AD600BMII、iT30Pro 全系、iT32⁴、iT32R⁴ | Cortex-M4 (`.bin` / G3) | 主菜单末尾独立 `KEY` 项（iT32R 复用 Trigger Dist） | 三层 AR + 16 组 + 1/1024..1.1/1（AD200ProII 普通 M 与 M HSS 可选 1/8192 实验档，最高可选 1.3/1；iT30Pro 支持全卡口单组调节）+ All-Shoot + 造型灯闪光模式 + 动态缩字 |
| **V100 / V480 / LuxMaster / V1mid** | 14 | V100 全系、V480 全系、V1mid N/S/F、LuxMaster | Cortex-M4 (`.bin` / G3) | 独立菜单 `KEY` + 独立 `关闭光控` 开关 | 三层 AR + 16 组 + 1/1024..1.1/1 + NO-OPT + 造型灯闪光模式 |
| **V1 / V1Pro / V860III 系列** | 16 | V1 全系、V1Pro 全系、V860III 全系 | Cortex-M0 (`.bin`) | C.Fn 末尾独立 `KEY` + 独立 `NO-OPT`（原版 LIGHT 保留） | 三层 AR + 16 组 + 1/1024..1.1/1 + NO-OPT + TX/RX |
| **AD400/1200/P2400/AD200A/TT350P/G3 新板** | 7 | AD200 Pro VerA、AD400 Pro、AD1200 Pro、P2400、TT350P、**AD600BM (G3)**、**V860II-N (G3)** | Cortex-M0 (`.bin`) | C.Fn 末尾独立 `KEY`（原版 STBY/LIGHT 保留） | 三层 AR（V860II-N G3 支持 Master TX+Slave RX 双端）+ 16 组 + 1/1024..1.1/1（AD200A 可选 1/8192 & 1.3/1）+ TX/RX；**AD600BM (G3) / V860II-N (G3) 均未扩展 1.1/1。AD600BM G3 保持原版 M 档，V860II-N G3 在 main 可扩展至 1/1024（含 HSS）** |
| **ST DfuSe 系列** | 19 | AD200(v1)、AD600Pro、TT350×5、V350×5、XPro×5、X1T-F/O | Cortex-M0 (`.dfu`) | C.Fn 末尾独立 `KEY` + 机顶闪独立 `oP` 关光控 | 三层 AR + 16 组（X1T 为 A–F+ALL）+ 1/1024..1.1/1（AD200 v1 可选 1/8192 & 1.3/1）+ DFU CRC32 |
| **G1 老芯片 AVR 系列** | 20 | AD600/M、AD360II、V860II×5、TT685×5、X1T×3、X1R×3 | ATxmega (`.fri`) | C.Fn 独立 `KEY` 项（原版项完整保留） | SPECK/物理层 AR + 16 组 + 1/1024..1.1/1 + Intel HEX/MD5 |

<sub>¹ `X2TC_Z02_V1.01.bin`、`iT30Pro S V1.07` 等自带 **G3 V2.0 容器**的机型，工具会在容器内原位修改 payload 并自动重算 MD5，直接输出可刷写容器，无需二次勾选容器选项。`V100S V1.06` 使用 G3 裸镜像。</sub>
<br>
<sub>² 请注意区分 **`x2ts`（X2T-S Z01 / CM4，58,628 B）** 与 **`x2ts_v1`（X2T-S 标准版 / 非 Z01 · CM0，62,576 B）**。文件大小只能帮助核对文件。硬件版本未知时，请先看[同款两版的说明](docs/AI-UPDATE.md)。</sub>
<br>
<sub>³ `AD200ProII_V1.05.bin` 底层同步字代码洞架构（`ad200proii_mask`）由社区作者 **Priestess（[@PriestessVFTS](https://github.com/PriestessVFTS)）** 独立逆向与验证，V9.1.2 在保留原作者架构与署名的基础上升级为独立菜单 KEY 项与全功能增强，详见 [`devices/ad200proii/README.md`](devices/ad200proii/README.md)。</sub>
<br>
<sub>⁴ `iT32 V1.18`（X5 联动与 TTL 刷新版 `it32-v1.18-x5-gr-test3`）、圆头版 **`iT32R V1.02`**（`it32r-v1.02-test5`）以及 **`V100 C/N/S/F/O` 全五卡口 RC9 休眠计时修正增强基线**（`v100-rc9-rtc-standby-test1`）均由社区开发者 **T.hiery（[@ggssghatsys-beep](https://github.com/ggssghatsys-beep)）**（[`godox-low-power-firmware`](https://github.com/ggssghatsys-beep/godox-low-power-firmware)）开发并融合进 Studio，工坊界面已为这 7 款机型特化标注 **`T.hiery 开发`** 徽章。</sub>

> **All-Shoot 群拍与全卡口主控单组调节（PR #52）**：**原统计的 98 个主控**均可在机内切换单拍（ONE）/ 群拍（ALL），**X3 Pro / V100 / iT30Pro 共 16 款**支持主控单组调节（默认关闭，生成时开启 `group_controls=true` 或 `tx_gr_scroll=true`）。各系列机内入口、分组范围、X5 磁吸同步与复测步骤见 [`docs/SHOOT.md`](docs/SHOOT.md)。

> **原版固件不随仓库分发。** 你可在 Studio 界面点击 **「拉取官方固件」** 自动从Godox官网下载并校验 SHA-256，或手动放入 `devices/<设备>/firmware/` 目录 / 网页拖拽上传。

</details>

---

<a id="icons"></a>

## 🧭 闪光灯与引闪器机内图标与界面标识含义

- **常用词**：**M 是手动调光**（自己选亮度，例如 1/32 比 1/16 更暗）；**TTL 是自动调光**（相机根据测光结果调节亮度；使用精准线性 TTL 时，引闪器和接收的灯都要支持，只支持手动调光的灯仍用 M 档）；**HSS 是高速同步**（当快门速度比普通闪光同步速度更快时用它配合快门，相机当前的快门模式也要允许闪光）；**ONE 是单拍，ALL 是群拍**（两个人轮流用同一套灯时各自选群拍，每次拍照前当前引闪器会重新发出自己的亮度设置，群拍不会让相机自动连拍）；**KEY 是配对开关**（使用私有配对时灯和引闪器要用同一把密钥，ON 开、OFF 关，支持 AR 的设备还能阻止旧的引闪信号被重复使用）。
- **iT32R** 的「引闪 KEY」控制私有配对。旧版的 0-30m 对应 KEY ON，1-80m 对应 KEY OFF。这里不能调节距离。
- **G1 / G2 / G3** 是设备的升级方式，不是型号。G1 用 `.fri`，G2 用 `.dfu`，G3 用 `.bin`（或 HID）。同一型号可能有两代主板，先看官方工具识别成哪一种，不要混刷。
- **r10 / 4.4.1（20）** 是 Windows / Android 软件版本，不是机内显示的固件号。核对已写入的内容时，还要查生成记录、原厂版本和选项。
- **iT30Pro、iT32、iT32 王者荣耀版** 的新增菜单跟随系统语言。中文显示「KEY模式」和「隐藏光控」，英文显示 `KEY` 和 `Hide Opt`。开启「隐藏光控」会关闭 S1/S2 并隐藏光控入口。
- **V100、V480、V1 mid N** 的中文菜单显示「抗重放」「关闭光控」和「开／关」。英文菜单保留 `Anti-Replay`、`No Optical` 和 `ON/OFF`。顶栏继续使用 `KEY`、`AR`、`ATK`。
- **X3 六个卡口、X3 Pro 五个卡口** 首次初始化或恢复出厂设置时默认中文。开机时若读到有效的语言设置，仍沿用用户选择。载入 P1–P8 拍摄预设时保留当前语言和屏幕亮度。
- G3 刷写前建议拍照记录频道、ID、分组、功率等设置。当前工具不提供跨刷机自动备份和恢复功能。

| 机内图标 / 标识 | 含义 | 说明 |
|---|---|---|
| **`KEY`**（金色 / 翠绿徽章或 `[KEY]`） | **私有同步字已激活** | 使用自定义 16 位密钥 `KEY ^ ID` 通信，隔离陌生原版引闪器误触；切回 `OFF` 立即兼容未刷机原版设备 |
| **`AR`**（青色徽章或 `[AR]`） | **三层抗重放已开启** | 启用 12B `SPECK-64/128` 滚动码 + 32-bit MAC + 硬件白化 + 密钥频偏，同一信号第二次出现立即丢弃 |
| **`ATK`**（鲜红告警徽章或 `[ATK]`） | **重放攻击拦截告警** | 接收端检测到非法重放信号并已成功拦截（未误闪）；全彩触屏机点击徽章即可消警，单色机切换界面自动清除 |
| **`STD`** / 白色 **`CH`** | **原版标准通信状态** | 当前关闭私有密钥（`KEY OFF`），使用Godox原版公开同步字 |
| **`TX`** / **`RX`** | **发射主控 / 接收从属** | 现代无线术语，分别替代老款原版的 `MASTER`（主控）与 `SLAVE`（从属） |
| **喇叭 / 灯泡 / 锁**（X3 下拉栏） | **蜂鸣音 / 造型灯 / 锁屏** | 原版下拉快捷控制开关（保留原有功能） |
| **`⚡H` / `HSS`** | **高速同步** | 突破相机闪光同步速度限制（最高 1/8000s，需引闪器与灯具均开启） |
| **`S1` / `S2`** | **光敏引闪模式** | `S1` 见光即闪（适配手动主灯）；`S2` 忽略 TTL 预闪后同步引闪 |
| **`NO-OPT` / `oP` / `关闭光控` / `隐藏光控`** | **屏蔽光敏误触开关** | 开启后跳过或隐藏 `S1/S2` 与光学主从模式，避免漫展/棚拍现场被他人闪光误触发 |
| **`TTL 发射` / `TTL TX`** | **标准原版 / 精准线性协议** | main 中 X3、X3 Pro、V100、iT30 Pro 支持，详见[启用条件](#ttl-menus) |
| **`TTL 接收` / `TTL RX`** | **自动 / 仅标准** | V100、iT30 Pro 可单独选择接收方式，不改变发射协议 |
| **`FL` / `Flash`**（造型灯状态） | **造型灯闪光同步** | 造型灯/常亮灯空闲压暗至 0% 省电不晃眼，按快门瞬间点亮同步曝光，拍完归零 |
| **`1/512` ~ `1/8192`** | **扩展超微功率档** | 大光圈近距补光微输出档位（`1/2048–1/8192` 属高风险实验档，见顶部风险提示） |
| **`1.1/1` / `1.3/1`** | **扩展满放档** | 可能增加灯管及功率器件热负荷，不建议日常使用。 |
| **`A–F` + `0–9`**（含 `A-D / E-1 / 2-5 / 6-9`） | **16 分组通道** | 全系对齐 AD200 Pro II 线协议的 16 独立分组（`ALL` 为全组联动） |
| **`V9.1.2`**（段码屏 `9.1`） | **改版固件版本** | 开机或版本信息页显示，用于一眼区分原版固件与本项目增强固件 |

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

- **让 AI 帮你安装并打开工坊**：把[给 AI 的操作说明](AI-HELP.md)整份发给能运行命令的 AI（它读不了链接时，复制里面的文字即可），或在项目根目录运行 `python3 scripts/ai_studio.py deploy`（Windows 用 `py -3 scripts/ai_studio.py deploy`）；首次启动会在项目的 `work/ai-studio/venv` 准备独立环境，请访问命令实际返回的本机网址并保留终端。若要更新设备，请使用带有 `update` 命令的最新项目源码。详见[定制更新和恢复](docs/AI-UPDATE.md)。
  - **可以打字或说话。** 例如「帮我安装工坊，检查网址能不能用。」或「帮我更新 X3 Pro S，保留配对，先告诉我写哪台。我确认后再写入。」
  - AI 会先准备文件，再检查连接。写入完成后，请检查屏幕、背光、按键和实际引闪。可以请人协助。告诉 AI 哪些正常、哪些有问题，它会记下结果。只想拿文件时就说「只做文件，不刷机」。
  - **安全提醒**：如果 AI 提示缺少配置，只告诉它本机文件在哪里；**不要发送密码、密钥、配对文件或私人照片**。如果它让你跳过校验、试别的型号，先停下并核对[刷机前的检查](#before-flashing)。

<a id="before-flashing"></a>

### 3. 刷机前检查与两种推荐刷机方式

**已经刷进设备的固件不会自己变。** 想让灯或引闪器的菜单发生变化，需要用更新后的工坊**重新生成对应固件**，再写入设备；以前导出的文件也不会自动更新。**更新工坊不会改动灯和引闪器**，正在刷机时请等刷写结束再更新或重启。只想查型号或准备文件，不用接线，也不用刷机。

**动手前先检查（有一项没确认就先不要刷机）：**

1. 确认设备属于你。先阅读[刷机风险说明](DISCLAIMER.md)。
2. 确认官方升级工具能识别这台设备。
3. 保存一份与设备版本相同的官方固件，供出错时恢复。
4. 记下频道、无线 ID、组别、亮度和原来的配对设置；不要把配对密钥发给别人。
5. 核对型号、卡口和硬件版本（见上文[设备支持矩阵](#models)与[设备清单](docs/设备清单.md)）。比如 X2T-S 标准版和 X2T-S Z01 需要不同的文件。

**同款两版怎么区分？** 先查这台设备过去正常工作的原厂版本和生成记录。AD200 Pro 一代、部分 X2T 仅凭标签可能无法区分主板。请看 [同款两版与恢复](docs/AI-UPDATE.md)，仍不确定时停止操作。

**特别注意 AD600BM 和 V860II-N**：同一个型号有两代主板。官方工具识别为 G1 时，用 G1 的 `.fri` 文件；识别为 G3 时，用 G3 的 `.bin` 文件。无法确定就停下，不要挨个试。

**USB 连接与中断排查**　设备未识别时，先确认已进入升级模式并连接固件升级口。仅在尚未开始刷写时尝试翻转 USB-C 插头或更换数据线。刷写中若页面暂时失去连接，请保持接线，等待工坊重新查询原任务。刷写失败或取消后，工坊会暂停自动连刷。日志中的已确认字节数用于定位故障，不能据此断点续刷。**刷写时不要拔线、断电或重启。**

- **方式 A · 免导出直刷**：先在「G1-G3 刷机」核对当轮软件授权和驱动状态，再查看待刷清单。一次只连接一台。G1、G2 和较早的 G3 无法仅凭协议确定卡口时，必须人工核对。不要在型号不明时启用自动队列。
- **方式 B · 制作固件和写入设备是两步（定制导出离线刷写，兼容官方工具）**：下面以 Windows 电脑为例；只想准备文件，完成第一步就可以停下。

  **第一步，在电脑上制作文件（先不连接设备）**

  1. 打开工坊里的「固件定制」。
  2. 在「选择机型」中搜索完整型号，或按系列筛选要联动的灯与引闪器。
  3. 只勾选与手中设备完全一致的那一项。标有「官网可自动拉取」时选择「拉取官方固件」。AD600BM G3、V860II-N G3 和 AD100 Pro II 没有预置下载源，需自行提供[对应的原厂文件](docs/设备清单.md)并通过校验。
  4. 选择「配置固件」。
  5. 如果已经配好一套灯，沿用之前的「私有密钥」和配对设置。第一次使用时，请让一起工作的灯和引闪器使用同一把密钥。
  6. 核对要使用的功能。不确定时不要开启实验档。
  7. 确认软件授权后选「生成固件」，核对验证结果。这一步只制作文件。
  8. 保存生成的单个文件或 `all.zip`，把它和备份的官方文件分开放。

  没有生成文件或者校验失败，就停在这里。不要下载相似型号的文件来代替。

  **第二步，把文件写入一台设备**

  1. 打开「G1-G3 刷机」。这是工坊中写入文件的页面。
  2. 确认「仅 V2.0 硬件直认自动开刷」没有勾选。
  3. 选择「本地文件」。
  4. 选择「点击或拖入」区域，打开刚才保存的单个文件。可以直接选择文件，无需拖动。
  5. 按设备说明进入升级模式。
  6. 用能传输数据的 USB 线连接设备的升级口。一次只接一台。
  7. 对照手中的设备，再次核对型号、卡口、硬件版本和文件。若只显示 G1、G2 或 G3，这些代号无法单独确定型号。
  8. 确认各项相符后，选择「核对并刷入」开头的按钮，按页面提示完成确认。
  9. 等到提示「刷写完成」，再按设备说明断开连接；如果中途失去连接，先保持接线，等工坊重新查询进度。看到「刷写失败」时，记下完整提示，不要按已写入的字节数自行续刷。

  需要恢复时，请查[恢复步骤和各型号注意事项](keypatch/README.md)；使用手机请查[安卓使用说明](android_trigger/README.md)；使用 Mac 请查 [macOS 使用说明](docs/MACOS.md)。

> [!IMPORTANT]
> 灯与引闪器必须刷入**同一把密钥**的固件；若开启 **`AR`（抗重放）**，参与联动的引闪器与闪光灯需同时切换至 `AR` 档。使用私有配对时，灯和引闪器要用同一把密钥。详细刷机步骤与救砖方法见 [`keypatch/README.md`](keypatch/README.md)。
>
> **V860II 等 G1 设备还要先装驱动**：打开「G1-G3 刷机」，先看页面上方的 **G1 驱动**提示。V860II 全系（`03EB:2FED`）点「一键安装 G1 驱动」，按提示允许管理员权限；其它 G1 型号点「打开 Zadig」，给设备选 WinUSB。装好后让 V860II 进入 G1 升级模式、用数据线连接，点「立即扫描」，再把对应的 `V860IIC/N/S/F/O` 加入待刷清单，核对型号后刷入（G1 设备不会自己报告型号，必须手动选对；分不清就停）。
>
> **📱 Android 用户**：手机主应用与独立刷写工具是两个工程。安装文件见 [独立发布仓](https://github.com/shengmojiaogexing/OpenFlash-Releases)，自行构建见 [Android 主应用](android_trigger/README.md)。

### 4. All-Shoot 群拍、全卡口单组调节与 HSS / 低功率

- **All-Shoot 单拍/群拍**：**98 个主控**均可在机内切换 `ONE`（单拍）/ `ALL`（群拍）；各系列的机内入口（设置页、C.Fn、SHT 快捷等）与分组范围见 [`docs/SHOOT.md`](docs/SHOOT.md)。两位摄影师共用一套灯时，群拍会在每次拍摄准备阶段重发本机组参数；关闭组、独立测光与 APP 控制仍保留。
- **X3 Pro / V100 / iT30Pro 主控单组调节**：扩展到全卡口共 **16 款**，生成选项默认关闭：
  - X3 Pro 五卡口：`--opt group_controls=true`（C 版设备 ID 为 `x3pro`，其余为 `x3pros / x3pron / x3prof / x3proo`）；
  - V100 五卡口：`--opt tx_gr_scroll=true`（`v100c / v100n / v100s / v100f / v100o`）；
  - iT30Pro 六卡口：`--opt tx_gr_scroll=true`（`it30proc / it30pron / it30pros / it30prof / it30proo / it30prol`）。
- **HSS 快门与低功率**：X3 Pro / AD200 Pro II 的 Direct EV + HSS 使用完整 `D5 19` 快门并保留 B3 同步标志；B6 仅在协议要求时预装快速触发；M HSS 沿用所选功率范围。低功率扩展属于实验档，未经实灯测光标定，相邻档位在硬件下限附近可能无差别或不稳定。

<a id="updates"></a>

### 5. 安装版、自动更新、更新中心与 G1 驱动（r12）

**只升级软件不用接灯。** 已开始刷写时，先等任务结束，再安装更新或重启应用。若提示本轮为测试版，请先备份配置并在非工作环境中验证。

| 你看到的更新 | 它会改动什么 | 什么时候生效 |
| --- | --- | --- |
| Windows 核心 `9.1.2-r12` | 本机服务、界面、固件定制与刷机台授权、离线图文帮助 | 确认安装并重新打开应用后。 |
| Android `4.4.1`（20） | 原生界面、授权检查、USB 与固件处理逻辑 | 由系统安装器确认后生效；本次沿用调试证书。 |
| 固件内容包 | 支持机型、选项和生成规则，不含原厂固件 | 下载、验签并重启应用后。 |
| 设备固件 | 灯或引闪器内部的程序 | 只有另行确认并成功写入才会改变。 |

1. **Windows**：打开「更新」，先看公告和目标版本。如果有核心更新，安装后再检查内容包；内容包安装后按提示重启。便携版与安装版是两个入口，不要混淆数据目录。
2. **Android**：启动时检查公告。升级 APK 前核对包名、来源和版本号。签名不匹配就停止，不要为覆盖安装贸然卸载旧版。收到内容包重启提示后，完全退出应用再打开。
3. **G1 驱动**：检查 USB 升级模式与硬件标识，不要给无关设备替换驱动。源码不含驱动安装程序，详见 [来源与许可](flasher/drivers/README.md)。
4. **使用说明**：顶栏「使用说明」会从更新中心读取主仓 README；不可用时显示随 Windows 应用内置的图文版本。版本、权限和管理动作见 [更新中心说明](docs/UPDATE_CENTER.md)。

> **源码更新、服务器公告、GitHub 下载窗口、软件授权是独立操作。** 手动发布时，推送主仓不会自动换码或打开安装包仓。

---

<a id="cli"></a>

## 🛠️ 命令行工作流

> [!CAUTION]
> 以下示例用于开发环境，示例配对值不能作为自己的私有配置。实验功率选项仅用来核对生成逻辑，切勿据此直接试刷或连续触发。

不依赖浏览器界面时可直接使用 CLI：

```bash
python keypatch/keypatch.py list                                                      # 列出全系 127 款设备与固件就绪状态
python keypatch/keypatch.py info --device x3c                                         # 查看单台设备详情与可选开关
python keypatch/keypatch.py keygen                                                    # 随机生成合法 16 位密钥
python keypatch/keypatch.py keygen --passphrase "我的专属口令"                          # 由口令确定性派生密钥
python keypatch/keypatch.py patch --device x3c --key 0xD798 --verify                  # 单台生成并执行 Unicorn 验证
python keypatch/keypatch.py patch --device x3c --key 0xD798 --ar-secret <32位HEX或强口令> --verify  # 启用独立 128-bit 高熵 AR 密钥（防离线穷举）
python keypatch/keypatch.py patch --device ad200 --key 0xD798 --opt unlock_8192=true --verify   # 实验 1/8192 超低功率
python keypatch/keypatch.py patch --device ad200 --key 0xD798 --opt overdrive_level=1.3 --verify # 娱乐 1.3/1（烧机自负）
python keypatch/keypatch.py patch --device x3pro --key 0xD798 --opt group_controls=true --verify # X3 Pro 全卡口单组调节（默认关闭；C 版 ID 为 x3pro）
python keypatch/keypatch.py patch --device v100n --key 0xD798 --opt tx_gr_scroll=true --verify  # V100 主控 Gr 选组与单组调节（默认关闭）
python keypatch/keypatch.py patch --device it30prol --key 0xD798 --opt tx_gr_scroll=true --verify # iT30Pro 主控 Gr 九宫格/预设/单组遥控（默认关闭）
python keypatch/keypatch.py patch-all --key 0xD798 --verify                           # 全系批量生成同一把密钥
python keypatch/antireplay.py                                                         # 独立运行 SPECK-64/128 + Thumb-1 防重放内核自检
python keypatch/selftest.py --key 0xD798 --test-options --strict                      # 全系 127 款+ 多选项变体严格总自检
```

产物默认输出到 `keypatch/out/`（已 gitignore）。设备模块开发接口见 [`keypatch/INTERFACE.md`](keypatch/INTERFACE.md)。

本机自动操作可配合 [AI-HELP.md](AI-HELP.md)。下列命令按需选择。Windows 把 `python3` 换成 `py -3`。

```bash
python3 scripts/ai_studio.py deploy                  # 准备独立环境 + 启动工坊 + 检查服务，返回 port/url
python3 scripts/ai_studio.py setup                   # 只安装 / 修复运行环境
python3 scripts/ai_studio.py status 18780            # 检查指定端口
python3 scripts/ai_studio.py find "X2T-S"            # 查型号；有歧义时返回 needs_confirmation
python3 scripts/ai_studio.py import-file "AD200 Pro II" "input/灯.bin"  # 核对并导入本机固件
python3 scripts/ai_studio.py fetch x3pros            # 拉取可下载的官方文件（fetchable 时）
python3 scripts/ai_studio.py build "X3 Pro S" "本机配置.json"  # 沿用已有配对生成并校验 zip
python3 scripts/ai_studio.py new-pair x3pros ad200proii_mask  # 新建一套配对并生成
python3 scripts/ai_studio.py history                 # 查本机任务和工坊记录
python3 scripts/ai_studio.py update "X3 Pro S" --profile "本机配置.json" --latest
python3 scripts/ai_studio.py update "AD200 Pro" --trial --profile "本机配置.json" --latest
```

`update` 只准备文件。用返回的任务号运行 `python3 scripts/ai_studio.py flash 任务号` 预检。你同意写入后，按返回的 `next` 继续。传输结束后开机检查，再记录结果。查看[完整步骤、同款试版和恢复](docs/AI-UPDATE.md)。

---

<a id="project"></a>

## 🗂️ 项目结构

```text
godox-firmware-lab/
├── README.md · QUICKSTART.md # 主文档与五分钟入门
├── parallel/                 # LumaFlash 并行适配与独立进程入口（源码工坊）
├── AI-HELP.md                # ★ 给能运行命令的 AI 的短说明（生成文件或更新设备）
├── flasher/                  # ★ 自研 G1 / G2 / G3 全三代统一刷机引擎（零依赖 Win32 / macOS hidapi+pyusb）
│   ├── proto_g1.py · proto_g2.py · proto_g3.py  # G1 ATxmega DFU / G2 ST DfuSe / G3 HID IAP 协议栈
│   ├── usb_transport.py      #   Win32 原生 HID/STTub30/libusb0/WinUSB 与 macOS/Linux 传输层
│   ├── auto_match.py         #   统一配置（功率/特性）跨机型映射与防误刷硬件自动匹配引擎
│   ├── g1_driver.py          #   G1 驱动检测与一键安装（libusb-win32 2FED + Zadig 兜底）
│   ├── drivers/              # 驱动来源、许可和构建说明；不提供预编译驱动
│   ├── desktop_launcher.py   #   独立单文件桌面应用入口（Windows .exe / macOS .app）
│   └── tests/test_flasher.py #   三代虚拟 Bootloader 硬件仿真与 HTTP 接口测试套件
├── scripts/build_flasher_exe.py  # 跨平台一键打包脚本（Windows .exe / macOS .app + .dmg）
├── scripts/control_build.py      # 全卡口主控单组补丁构建助手（压缩共享参考代码）
├── scripts/sync_android_python.py  # 同步最新 keypatch/flasher/更新客户端到 Android Chaquopy 目录
├── scripts/ai_studio.py          # 本机自动操作：安装启动 / 查型号 / 核对文件 / 定制更新
├── scripts/ai_update.py          # USB 预检、写入、开机反馈和恢复
├── openflash_update.py           # 桌面/Android 共用更新客户端（manifest/签名验证/内容包安装/Core 下载）
├── openflash_server/             # 服务器更新中心（FastAPI）：角色/公告/内容包/Core/GitHub 同步
│   ├── app.py · store.py · github_sync.py · admin.html
│   ├── test_github_sync.py       #   手动版本保留 / 同步回归（PR #60）
│   └── deploy/                   # systemd unit/timer 与 Nginx 反代模板
├── installer/OpenFlashStudio.iss # Windows Inno Setup 按用户安装版脚本
├── studio/                   # ★ Aurora 极光版四工作区一体化中控（纯标准库后端 + 零构建前端）
│   ├── server.py             #   本地 HTTP API（含 stat 缓存 + 结构化功能影响聚合）
│   ├── fw_fetcher.py         #   官方固件自动拉取与 SHA-256 校验器
│   ├── static/               #   极简前端（含 readme.html / markdown/ 自动 README 页与 127 款功能清单）
│   └── tests/                #   API、模拟器与 test_ai_studio.py 本机自动操作回归
├── keypatch/                 # 原位补丁与验证引擎（127 款设备 + 9 大架构家族）
│   ├── antireplay.py         #   三层防重放核心（SPECK-64/128 + Thumb-1 88B 生成器）
│   ├── ext_8192.py           #   1/8192 实验超低功率 & 1.3/1 娱乐超频共享扩展引擎
│   ├── keypatch.py           #   CLI 入口（list / info / keygen / patch / verify）
│   ├── families/             #   9 大硬件家族共享引擎 + HSS / Direct EV / All-Shoot / 单组调节子模块
│   ├── devices/              #   127 个设备补丁规格与验证模块
│   ├── container.py · dfuse.py · fri.py  # G3 V2.0 / ST DfuSe / G1 .fri 容器编解码
│   ├── x3pro_led_prog.py     #   X3 Pro 全 5 版常亮灯编程 + 闪光同步四合一引擎
│   ├── verify_hss.py · verify_direct_ev.py · verify_touch_power.py · verify_shoot*.py  # HSS / Direct EV / 群拍 / 单组回放
│   ├── verify_x3pro_display.py · verify_it32_ui.py  # X3 Pro / iT32 真实固件 UI 回放
│   ├── verify_panel_ui.py · verify_dfuse_input.py  # 菜单/STEP/触控 与 XPro/X1T DFU 输入回归（PR #59/#61）
│   └── selftest.py           #   127 款机型 + 多选项变体严格回归自检
├── ble_bridge/               # X3 Pro 五品牌 BLE 常亮灯协议网关与 ESP32 协处理器代码
├── android_trigger/          # Kotlin / Chaquopy 主应用工程（自行打包）
├── android_flasher/          # 独立刷写器工程，与主应用区分
├── devices/                  # 各机型逆向档案、协议文档与独立模拟器资料
├── docs/                     # 总览、127 款设备清单、All-Shoot/HSS（SHOOT.md）、更新中心（UPDATE_CENTER.md）、新增设备指南、截图
├── tools/                    # 便携运行时安装脚本（大体积二进制已 gitignore）
└── .github/workflows/        # CI：语法检查、设备注册、HSS/Direct EV/群拍/显示回放、API/模拟器与前端回归
```

---

| 目录 | 入口 |
| --- | --- |
| `studio/` | [本机服务与界面](studio/README.md) · [API](studio/API.md) |
| `keypatch/`、`devices/`、`research/` | [命令行与机型模块](keypatch/README.md) · [研究总览](docs/逆向总览.md) · [接入设备](docs/新增设备指南.md) |
| `flasher/`、`ble_bridge/` | [桌面入口](flasher/desktop_launcher.py) · [刷机引擎](flasher/engine.py) · [灯光联动](ble_bridge/gateway.py) |
| `parallel/` | [并行适配范围](parallel/targets.py) · [上游来源和许可](parallel/lumaflash/NOTICE) |
| `android_trigger/`、`android_flasher/` | [Android 主应用](android_trigger/README.md) · [独立刷写工具](android_flasher/README.md)，二者不是同一个 APK。 |
| `openflash_server/`、`openflash_update.py` | [更新中心说明](docs/UPDATE_CENTER.md) · [授权回归测试](openflash_server/test_access.py) |
| `scripts/`、`installer/` | [桌面打包脚本](scripts/build_flasher_exe.py) · [Windows 安装脚本](installer/OpenFlashStudio.iss) · [Android 同步脚本](scripts/sync_android_python.py) |

<a id="research"></a>

## 🧪 逆向与研究资料

| 文档 | 内容 |
|---|---|
| [`docs/设备清单.md`](docs/设备清单.md) | **全系 127 款设备**新增功能、作用、原始功能影响与机内开关总表（自动同步） |
| [`docs/SHOOT.md`](docs/SHOOT.md) | 群拍 All-Shoot、HSS 快门与低功率、Direct EV TTL 两端、98 个主控菜单入口与离线复测 |
| [`docs/UPDATE_CENTER.md`](docs/UPDATE_CENTER.md) | 更新中心架构、管理员/更新者、内容包签名格式、GitHub 自动同步、安装版与客户端自更新、部署与风险边界 |
| [`docs/X3Pro频道扫描.md`](docs/X3Pro频道扫描.md) | X3 Pro 频道扫描 RSSI 截尾均值采样顺序修复说明与验证方法 |
| [`docs/逆向总览.md`](docs/逆向总览.md) | X3-C 固件逆向总报告：机型判定、启动链、显示/射频、模拟器 |
| [`docs/新增设备指南.md`](docs/新增设备指南.md) | 接入新设备的完整步骤、代码洞规范与叶函数 `BL` 防踩坑清单 |
| [`keypatch/INTERFACE.md`](keypatch/INTERFACE.md) | 设备模块标准接口与 `options` 协议规范 |
| [`AI-HELP.md`](AI-HELP.md) | 给能运行命令的 AI 的短说明，可直接复制给它。 |
| [`docs/AI-UPDATE.md`](docs/AI-UPDATE.md) | 定制固件更新、保留配对、同款试版、开机确认和恢复。 |
| [`flasher/drivers/README.md`](flasher/drivers/README.md) | G1 驱动来源、许可与 V860II 2FED / 2FEA 驱动安装说明 |

---

<a id="new-device"></a>

## 🧩 接入新设备

整体流程只有 5 步，脚手架与 9 大共享家族引擎已就绪：

1. 从官方渠道获取原版固件，记录 SHA-256 与容器格式（`.bin` / G3 / `.dfu` / `.fri`）
2. 复制 `devices/_template/` → `devices/<新设备>/`，放入原版固件（仅本地，勿提交）
3. 逆向定位同步字写入函数、C.Fn/菜单持久化区、功率表与 CC2500 收发入口（注意严禁在 `bx lr` 叶函数内直接插 `BL`）
4. 在 `keypatch/devices/<id>.py` 复用对应 `families/` 引擎或实现 `apply()` / `verify()`
5. 在 `keypatch/devices/__init__.py` 注册设备 ID —— Studio 定制页与「功能与影响清单」会自动识别并展示

完整步骤、检查清单与常见坑见 **[`docs/新增设备指南.md`](docs/新增设备指南.md)**。

---

<a id="tests"></a>

## 🧪 测试

> **设备库条目、已备原件、模拟通过和真机验证是四件事。** CI 不携带原厂镜像，缺样本的回放会明确跳过。

```bash
# 1. 三层防重放内核独立自检（NSA SPECK-64/128 + Thumb-1 Unicorn）
python keypatch/antireplay.py

# 2. 127 个注册条目；缺少本机原厂镜像时不能视作全部回放通过
python keypatch/selftest.py --key 0xD798 --test-options --strict

# 3. X3 Pro 全 5 版四合一常亮灯引擎 + keypatch 零冲突叠加验证（173/173）
python keypatch/verify_x3pro_led_prog.py

# 4. Studio 本地 API 与模拟器后端回归
python studio/tests/test_api.py -v
python studio/tests/test_sim_api.py -v

# 5. 五品牌 BLE 常亮灯网关与 ESP32 C99 交叉验证（17/17）
python ble_bridge/tests/test_e2e.py -v

# 6. G1 / G2 / G3 统一刷机协议仿真、自动匹配与防误刷回归（45/45）
python flasher/tests/test_flasher.py -v

# 7. V100 五卡口 M 档滑动回归。有原版镜像时还会对比修复前后的完整事件回调。
python keypatch/verify_v100_slider.py -v

# 8. PR #52 新增回放：HSS 快门、Direct EV TTL、触屏功率、群拍与单组、X3 Pro 显示、iT32 设置页
python keypatch/verify_hss.py -v
python keypatch/verify_direct_ev.py -v
python keypatch/verify_touch_power.py -v
python keypatch/verify_shoot.py -v
python keypatch/verify_shoot_trigger.py -v
python keypatch/verify_shoot_x5.py -v
python keypatch/verify_x3pro_display.py -v
python keypatch/verify_it32_ui.py -v
#    以上回放在缺少对应原版镜像时会自动跳过真实固件用例；放入本地镜像后可覆盖像素、触摸、射频与接收端分支。

# 9. 前端语法、最低功率文案、AR 文件派生与刷机台可靠性探针（需 Node.js）
node --check studio/static/app.js
node --check studio/static/openflash-update.js
node studio/tests/probe_min_power_ui.mjs
node studio/tests/probe_ar_file.mjs
node studio/tests/probe_usb_reliability.mjs

# 10. 检查更新中心的公开版本，需要联网（可加 --install-content 验证内容包）
python openflash_update.py --platform windows --core 9.1.2-r12 --check
python openflash_update.py --platform android --core 4.4.1 --check

# 11. 检查菜单、功率和触控，以及 DFU 文件读取
python keypatch/verify_panel_ui.py -v
python keypatch/verify_dfuse_input.py -v

# 12. 检查更新中心保留手动版本的逻辑，使用临时目录（Linux 或 macOS）
python openflash_server/test_github_sync.py -v

# 13. 检查本机部署、设备查找、配对配置和导出保护
python studio/tests/test_ai_studio.py -v
python studio/tests/test_ai_update.py -v
```

CI 会在推送到主分支或提交 PR 时自动执行语法检查、设备注册、抗重放内核自检、HSS / Direct EV / 群拍 / X3 Pro 显示 / iT32 回放、刷机与安全（防 CSRF / DNS Rebinding）回归、Studio API / 模拟器测试、Node 前端探针与前端冒烟测试（见 [`.github/workflows/ci.yml`](.github/workflows/ci.yml)）；更新中心公开接口在部署后由 `openflash_update.py --check` / manifest 校验覆盖。

严格自检需要在本地准备对应版本的文件，包含 AD100 Pro II 的 V1.07。缺少文件时，部分模拟测试会跳过相关用例；带设备文件的完整回放需要在本地运行，请核对测试结尾的通过和跳过数量。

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

<details>
<summary><b>🔎 同样写着 X3 Pro N V1.14，为什么「TTL 发射」的默认值不一样？</b></summary>

早期原件为 1,939,048 字节，较新修订为 1,938,720 字节。两份原件的热靴程序不同。新版必须保留原厂热靴，不能启用早期版本专用增强。尚未准备文件时，工坊按新修订的保守默认值显示。文件大小仅帮助识别，仍须通过完整摘要校验。

</details>

<details>
<summary><b>📥 主仓正常打开，为什么安装包仓库显示 404？</b></summary>

主仓长期提供源码和资料。子仓只在开放期提供安装文件，未开放时可能显示 404。已装客户端的更新中心独立工作。下载文件不需要群码，软件验证才需要；不要把群码填进配对设置。

</details>

<details>
<summary><b>按试闪键能亮，按相机快门却不亮怎么办？</b></summary>

试闪键和相机快门走的步骤不同，试闪成功还需要用相机快门复查。请按下面顺序排查：

1. 先确认相机当前的快门模式允许闪光。
2. 核对灯和引闪器的频道、无线 ID、组别和配对设置。
3. 用普通同步速度按一次相机快门，记录灯有没有亮。
4. 打开高速同步（HSS），选择相机支持闪光的较快速度，再按一次快门。
5. 如果只有第二次不亮，请在 [issue #54](https://github.com/shengmojiaogexing/godox-firmware-lab/issues/54) 中写出两个速度、设备版本、M 或 TTL 档和两次结果。

X3 Pro 和 AD200 Pro II 已修复高速同步时快门指令不完整的问题；如果两端仍用旧版，请用更新后的工坊按原来的配对设置为各自型号重新生成并刷入。手动高速同步沿用所选功率范围，低功率实验档未经实灯测光标定，硬件下限附近相邻档位可能无差别或不稳定，详见 [`docs/SHOOT.md`](docs/SHOOT.md)。

</details>

<details>
<summary><b>为什么亮度调不到更低？</b></summary>

在工坊中查看引闪器和灯各自的最低功率设置，两端都要支持你想选的档位。例如 1/256 比 1/128 更暗。AD200 Pro II 开启手动高速同步后，刷新画面应保留你选的值；iT30 Pro 的亮度条也应能拖到已经开启的最低档，松手后不应跳回 1/16。

实验档的数字是控制指令，实际亮度可能不变，也可能不稳定，不要把这些数字当作测光结果。详见 [`docs/SHOOT.md`](docs/SHOOT.md)。

</details>

<details>
<summary><b>提示「检查失败」「型号或文件不匹配」或刷机后异常怎么办？</b></summary>

- **提示「检查失败」**：先确认能上网，再选择「重试」。
- **提示型号或文件不匹配**：停止操作，重新核对设备和文件，**不要改文件名来尝试刷入**，也不要下载相似型号的文件代替。
- **更新后菜单还是老样子**：先检查是否只更新了工坊。设备还需要用新规则制作的固件，以前导出的文件不会自动更新。
- **刷完后黑屏、按键无反应或异常发热**：停止使用，不要反复开机。请让熟悉这台设备的成人按说明安全断电，联系维修人员。

</details>

<details>
<summary><b>更新了工坊或内容包，菜单和功率显示怎么还是老样子？</b></summary>

**只更新工坊或内容包不会改变设备里已经刷好的固件**，以前导出的文件也不会自动更新。12 月 20 日的菜单、STEP、触控和安卓生成修复已随内容包 `2026.12.19-876b70e` 发布：先在软件里安装内容包并重启，再用新规则**重新生成对应固件并刷入设备**。刷入后还不生效时，请核对型号、卡口和硬件版本。

</details>

<details>
<summary><b>安卓生成 XPro / X1T 时提示缺少文件，但手机上明明有 DFU？</b></summary>

PR #61 已修复：XPro C/N/S/F/O 与 X1T F/O 现在直接使用已校验的 DFU 文件，不再去源码目录重复找文件。把安卓 App 的内容包更新到最新并完全退出重开，再用原来的设置重新生成一次即可。损坏或版本不符的文件仍会被拒绝，不要把文件名改掉绕过。

</details>

<details>
<summary><b>提示启动异常、重启失败，或 V860II 的 G1 驱动怎么装？</b></summary>

启动异常和重启失败属于旧版 r6 的已知问题。请按当轮公告选择匹配的安装包或自行构建。V860II 等 G1 设备还要核对 USB 驱动，见 [驱动来源与许可](flasher/drivers/README.md)。

</details>

<details>
<summary><b>更新中心为什么没有把手动发布的内容包覆盖回上游版本？</b></summary>

自动同步逻辑保留手动选定的版本，详见 [更新中心说明](docs/UPDATE_CENTER.md)。本轮内容包由维护者手动发布；**主仓推送和安装包开放、授权换码互不等同**。

</details>

<details>
<summary><b>V100 在主控 Gr 页面滑动 M 档功率时死机</b></summary>

V100C、S、F、O 使用旧版 RC9 增强固件时，主控 Gr 页的 M 档滑条在 0.3 EV 步进下可能触发死机。例如从 1/1 调暗一格到 1/2 + 0.7 EV 时，旧代码会跳进一条 32 位指令的后半段。更新前可先切换到 0.1 EV 步进。V100N 的主控跳转原本正确。

请用更新后的工坊从对应卡口的原版文件重新生成固件，沿用原有配对参数。五个卡口的机顶和从灯滑条也会遵守设定的最低功率。机内版本仍显示 V9.1.2，可在生成记录中查找 `V100 RC9` 滑动修复项。离线回放已覆盖双向拖动、跨档和下限，实机表现待复测。

</details>

<details>
<summary><b>All-Shoot 群拍怎么开？哪些设备支持？</b></summary>

**98 个主控**都支持机内切换单拍（ONE / 单拍）与群拍（ALL），包括 X3 / X3 Pro、X2T / XPro / XProII、X1T、TT350 / V350、TT685 / V860II / AD360II、V860III / V1 / V1Pro、V480 / V1mid N、V100、iT30Pro、iT32 / iT32R 与 G3 新板等。各系列的机内入口不同（X3 / X3 Pro 在设置里的拍摄模式；X2T / XPro / XProII 在 C.Fn 的 SHOOT；X1T 为 C.Fn-08/09；机顶闪多为 C.Fn 的 SHT/SHOOT；V100 为 All-Shoot 开关；iT30Pro 为 SHT 或 Gr 页的「拍摄模式」；iT32 / iT32R 在主控快捷菜单），完整对照表见 [`docs/SHOOT.md`](docs/SHOOT.md)。

群拍时每次拍摄准备阶段会重发当前主控的组参数，两台主控可各自保留不同的 A–F / 0–9 组设置；关闭组、独立测光与 APP 控制仍保留。它不会启动相机连拍，也不保证两台主控同时发射时绝不冲突。iT30Pro 开启单触点后会退出群拍；需要群拍/TTL/HSS 时请先关闭单触点。iT32 系列与 X5 合体时通过磁吸数据包同步拍摄模式选择，两端都需使用含此功能的固件。

</details>

<details>
<summary><b>X3 Pro / V100 / iT30Pro 的主控单组调节怎么开启？</b></summary>

单组调节在 PR #52 中从 S 版扩展到全卡口，共 **16 款**，三个系列的选项**默认关闭**：

- **X3 Pro 五卡口**：生成时加 `--opt group_controls=true`（C 版设备 ID 是 `x3pro`，其余为 `x3pros / x3pron / x3prof / x3proo`）；
- **V100 五卡口**：加 `--opt tx_gr_scroll=true`（`v100c / v100n / v100s / v100f / v100o`）；
- **iT30Pro 六卡口**：加 `--opt tx_gr_scroll=true`（`it30proc / it30pron / it30pros / it30prof / it30proo / it30prol`）。

在 Studio「设备增强选项」中也可以直接勾选对应开关。不同卡口的触摸/拨轮入口、可调焦距/造型灯亮度与色温、保存与恢复行为按机型实现，详见 [`docs/SHOOT.md`](docs/SHOOT.md) 与各机型 README。

</details>

<details>
<summary><b>X3 Pro / AD200 Pro II 在 HSS 下超过 1/128 的功率不显示或不生效？</b></summary>

PR #52 修正了两处相关问题：X3 Pro S / AD200 Pro II 在 Direct EV + HSS 下 BA 准备阶段只发 `D5`、灯端等待完整快门指令的问题（现保留 B3 同步标志并发完整 `D5 19`，B6 仅在协议要求时预装快速触发）；以及 M 高速同步沿用所选功率范围、显示回写、拨轮、拖动、重绘、接收与计时器查表的修正（AD200 Pro II 的 HSS 显示不再写回 1/128）。

请用最新 main 重新生成 **X3 Pro** 与 **AD200 Pro II** 两端固件，确认同一 CH/ID/组与 KEY 后再测。低功率扩展属于实验档，未经实灯测光标定，硬件下限附近相邻档位可能无差别或不稳定。若仍复现，请在 issue #54 附上两端固件版本、相机型号与操作视频继续定位。

</details>

<details>
<summary><b>iT32 设置页 KEY / OPT 是白块、中文标题不显示？</b></summary>

这是 PR #56 修复的问题：iT32 / iT32WZ 的 KEY、OPT 磁贴此前调用到固定返回白色的颜色转换函数，且 16 B 大字形记录被按 8 B 记录生成，导致白块与中文标题缺失（状态栏配色也受影响）。现已改用相邻原生磁贴的 RGB565 转换入口，并按 `LV_FONT_FMT_TXT_LARGE` 生成 512 B 回退字库；iT30Pro 保持 448 B 紧凑格式，iT32R 使用不同设置控件路径、不受影响。

用最新代码重新生成并刷入 iT32 / iT32WZ 即可；新增的 `python keypatch/verify_it32_ui.py -v` 在本地有固件镜像时会执行真实设置页、触摸与 LCD 渲染回放。

</details>

<details>
<summary><b>X3 Pro 最低功率滚轮 1.1/1、1.3/1 字距/进度条错位？</b></summary>

PR #52 对 X3 Pro 五个卡口的列表/组卡最低功率滚轮做了修正：斜杠与四位分母分开、`1.1/1` / `1.3/1` 的列表进度条与字距对齐、单组分数/加量/负数统一，并约束四组显示条边界。只调整显示，组参数与无线功率编码保持原值。请用最新代码重新生成 X3 Pro 五卡口固件；`python keypatch/verify_x3pro_display.py -v` 会在有本地镜像时渲染真实列表、组卡与低功率滚轮。

</details>

<details>
<summary id="ttl-menus"><b>哪些设备能在机内切换 TTL 协议？</b></summary>

以下按 main（PR #67）说明。旧版菜单可能仍叫「TTL协议」。请核对生成固件时的选项和内容包版本。

- **X3 / X3 Pro** 生成时开启「TTL 发射」，X3 Pro 还需开启触摸屏入口。机内选择的发射协议关机后保留。
- **V100** 在设置中分别选择「TTL 发射」和「TTL 接收」，无需开启 Gr 选组。
- **iT30 Pro** 生成时开启「主控 Gr 滑动选组」可设置「TTL 接收」，同时开启「TTL 发射」才能在机内切换发射协议。
- **V480、V1mid、X2T、XPro II** 没有机内切换入口。需要变更协议时，在工坊核对「精准线性协议与测光修正」选项并重新生成。

混用原厂灯时，选择「标准原版协议」，使用普通无线模式（KEY OFF、关闭抗重放）。所有接收灯都支持线性指令时才选「精准线性协议」。接收端的「自动」兼收标准和线性指令，「仅标准」只收标准指令。

</details>

<details>
<summary><b>X3 Pro N 控制 AD200 Pro II 造型灯色温没反应？</b></summary>

AD200 Pro II V1.05 原版两路无线处理会忽略 X3 Pro 发出的 `A9 <组> D8 <百K>` 调温指令；本版灯端已补上 D8 接收并映射到 2800–6000 K。X3 Pro 全 5 卡口（C/S/N/F/O）的造型灯拨轮都会发送该指令，本轮仅 S 版滑条做了跟手性优化并完成实机配对验证，N/C/F/O 为离线链路验证、待实机复测。请同时更新 **AD200 Pro II** 与 **X3 Pro** 到 V9.1.2-r5（或最新 main）构建，确保同一 CH/ID/组与 KEY，造型灯设为 FREE 固定亮度，再依次试 2800 / 4200 / 6000 K。若仍无效，请附 X3 Pro 与灯端固件版本、灯头型号（H200 II / H200J II 等）与操作视频。

</details>

<details>
<summary><b>V860II-N (G3) / AD600BM (G3) 如何判断是否支持 1/1024 或 1.1/1？M 档为什么只能到 1/2？</b></summary>

V860II-N (G3) 旧增强版把 `0x08005130` 的 `r1=8` 改成 9，这个寄存器同时被 M 档功率码使用，导致功率码从 6 跳到 9、跳过原有的 8，表现为 M 档在 1/2 以下卡住；同时 KEY 行画在多页共用出口，造成 C.Fn 首页 APO / 第二页 LIGHT 文字重叠。本版已改为仅在 C.Fn 首项回绕时跳转、KEY 行只在第三页绘制，M 档逐档恢复原版序列。

当前 main 的 V860II-N (G3) 默认开启「扩展 M 至 1/1024（含高速同步）」(`unlock_1024`)。低于 1/128 时以负补偿显示，1/128 −3 EV 对应 1/1024。关闭扩展后最低为 1/128。实际出光仍需测光确认。

AD600BM (G3) 保持原版 M 档功率序列。两款都没有 1.1/1 扩展档。请核对生成记录中的内容包版本、选项和原厂文件（分别为 V860II-N G3 V2.0、AD600BM G3 V1.3），仅凭顶栏 V9.1.2 无法区分。

</details>

<details>
<summary><b>不想输入长口令？如何用 txt 文件派生 128-bit AR 密钥？</b></summary>

把口令（如 `123456`）按原样写入一个 txt 文件，然后：

- **Studio**：在「AR 独立加密密钥」右侧点 **「从文件派生」**，选择该 txt，自动填入 32 位 HEX AR 密钥；
- **Android**：在 AR 密钥栏点 **「文件派生」**，选择该 txt，自动填入并显示安全摘要；
- **CLI**：`python keypatch/keypatch.py ar-from-file pass.txt` 查看派生结果，或 `patch/patch-all --ar-secret-file pass.txt` 直接生成固件（`verify` 也支持 `--ar-secret-file` 保持一致）。

规则统一为：**SHA-256(文件原始字节) 取前 128 位 → 32 位大写 HEX**。同一份文件在 Studio / Android / CLI 得到同一个 AR 密钥；同一套引闪器与闪光灯使用同一文件即可互通。注意按磁盘**原始字节**计算：不要把 CRLF 改成 LF、增删换行或添加 BOM，否则派生结果会变化；文件请离线妥善保管，不要公开发布。

</details>

<details>
<summary><b>X3 + Sony 机身精准线性 TTL 在 HSS 快门 &gt; 1/320 不引闪？</b></summary>

本版修复了 X3-S 精准线性 TTL 在 Sony `sync=0x08` 回退握手时漏判 HSS 的问题（与 X3 Pro-S 同源逻辑）：M 档 + HSS 现在会正确置 HSS 标志并预装热靴高速同步触发。临时验证可先把 X3 切到「标准原版协议」。升级后若仍不引闪，请提供机身/灯型/固件版本、灯组为 TTL 还是 M、KEY 与抗重放是否关闭，以及 HSS 图标状态。

</details>

<details>
<summary><b>提示「原版固件未就绪」</b></summary>

在 Studio 步骤 01 直接点击 **「拉取官方固件」** 自动下载并校验 SHA-256，或手动将原版固件放入 `devices/<id>/firmware/` 目录 / 网页拖拽上传。

</details>

<details>
<summary><b>上传报 SHA-256 不匹配 / X2T-S 区分</b></summary>

请核对官网下载的固件版本是否与设备卡片要求一致。特别注意 `X2T-S` 存在两个硬件版本：**`x2ts`（Z01 / CM4，58,628 B）** 与 **`x2ts_v1`（标准版 / 非 Z01 · CM0，62,576 B）**。文件大小只能帮助核对文件，不能确定设备里面的主板。先查这台以前正常使用的记录。没有记录时，看[同款试版说明](docs/AI-UPDATE.md)。

</details>

<details>
<summary><b>刷入后无法引闪 / 开启 AR 抗重放后不同步</b></summary>

1. 确认灯与引闪器刷的是**同一把 16 位密钥**；
2. 确认两端处于相同的 `KEY` 模式：普通防误触两端均开 **`ON`**，抗重放两端均开 **`AR`**；
3. 开启 `AR` 后若某盏灯换电池/丢包超过 `W=4096` 窗口，连续按 2 次测试闪光（KeeLoq 双帧重同步）即可自动恢复；
4. 多台引闪器同时控制同一套开启 `AR` 的灯时，请在 Studio 定制时为各台引闪器分配不同的 `TX_ID`（`0 / 1 / 2 / 3`），避免计数器互相抢占。

</details>

<details>
<summary><b>1.1/1 满放档与 1.3/1 娱乐超频档是否会损伤闪光灯？</b></summary>

技术上两者均采用 **途径 A（不修改主电容高压充电目标电压，仅延长 IGBT 放动脉宽）**，且功率步进严格保留 `1/1`。但**任何延长 IGBT 导通脉宽的操作都会增加 IGBT 与灯管的热负荷，仍存在硬件老化加速、过热保护或烧毁损坏的风险**。尤其是可选的 **`1.3/1` 档仅作个人娱乐测试**，严禁高频连闪，所有硬件损耗与烧机风险均由使用者完全自担，作者概不负责。

</details>

<details>
<summary><b>端口被占用 / 双击启动器没打开浏览器</b></summary>

请确认 Python 环境已准备好，在源码根目录执行 `python studio/server.py --port 18781 --open`，按终端给出的地址访问。独立版请打开 OpenFlash Studio 本身。网页文件不会自行启动服务器。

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

## 🤝 贡献

交流与提问可加入上方的 QQ 群（[546820728](https://qm.qq.com/q/546820728)）；缺陷与功能建议请走 Issue。
提交 Pull Request 前请：

1. 确保 `python keypatch/selftest.py --test-options --strict`、`python studio/tests/test_api.py` 及改动涉及的新增回放（如 `verify_hss.py` / `verify_shoot*.py` / `verify_direct_ev.py` / `verify_x3pro_display.py`）通过
2. 新设备请附带逆向档案、`verify()` 验证项并确认 **0 叶函数 `BL` 缺陷**
3. **不要**提交任何厂商固件（`*.bin` / `*.dfu` / `*.fri`）、升级工具或授权文件
4. 涉及协议结论的改动，请说明复现方式与验证依据

---

<a id="credits"></a>

## ⚖️ 许可与致谢

- 本项目原创代码与文档：**[GPL-3.0-or-later](LICENSE)**。厂商固件与第三方组件不在许可范围内，详见 LICENSE 末尾的「许可范围说明」。
- **社区贡献署名**：
  - **Godox AD200 Pro II（`ad200proii_mask`，V1.05 底层同步字代码洞架构）**：由 **Priestess（[@PriestessVFTS](https://github.com/PriestessVFTS)）** 独立逆向、编写补丁模块并完成实机验证（许可：GPL-3.0-or-later，详见 [`devices/ad200proii/README.md`](devices/ad200proii/README.md)）。
  - **Godox iT32 V1.18（`it32-v1.18-x5-gr-test3`）、圆头版 iT32R V1.02（`it32r-v1.02-test5`）& Godox V100 全五卡口 C/N/S/F/O（`v100-rc9-rtc-standby-test1`）**：由 **T.hiery（[@ggssghatsys-beep](https://github.com/ggssghatsys-beep)）**（[`godox-low-power-firmware`](https://github.com/ggssghatsys-beep/godox-low-power-firmware)）开发并融合进 Studio，工坊界面已为 `iT32`、`iT32R` 与 `V100 C/N/S/F/O` 全 7 款机型特化标注 **`T.hiery 开发`** 专属徽章。
  - **Godox AD100 Pro II V1.07**：感谢 **[@Eiranya](https://github.com/Eiranya)** 贡献第 14 项 KEY 三态菜单、掉电保存和主屏徽标（[PR #5](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/5)），以及最低功率选择和独立的 `1.1/1` 开关（[PR #11](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/11)）。另感谢其贡献 macOS 原生启动层与 HID 刷写器（[PR #6](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/6)）。
  - **Godox AD100 Pro II 样本与实机二分反馈**：感谢 Issue #2 社区贡献者提供的原版固件样本与真机排查报告。
  - **LumaFlash 并行版、V1mid S / F 适配参考**：感谢 [VailElla 与 LumaFlash 贡献者](https://github.com/VailElla/LumaFlash)。保留 [上游 NOTICE](parallel/lumaflash/NOTICE) 与 [本轮来源和范围说明](docs/OPENFLASH-20261229.md)。
  - **全卡口主控单组调节、All-Shoot 群拍、HSS / 低功率与 Direct EV 扩展、X3 Pro 显示及 iT32 设置页修复（PR #47 / #52 / #56）**：由 **[@VailElla](https://github.com/VailElla)** 开发并合并进主线；新增 `docs/SHOOT.md` 与 `verify_hss.py` / `verify_direct_ev.py` / `verify_shoot*.py` / `verify_x3pro_display.py` 等离线回放。
- 相关独立项目：[**Godox-S3-Trigger**](https://github.com/YuchanHu/Godox-S3-Trigger) —— ESP32-S3 引闪器固件（GPL-3.0-or-later），本项目的协议结论与抗重放物理层实测与其净室实现互为交叉验证。
- 技术栈：[Unicorn](https://www.unicorn-engine.org/) · [Capstone](https://www.capstone-engine.org/) · [Ghidra](https://ghidra-sre.org/)

> 本项目与Godox官方无关，未获其授权或背书。所有商标归其各自所有者。

**权利人通知与下架通道**：[LEGAL.md](LEGAL.md)。项目提及的品牌与商标归各自权利人所有。

---

<a id="legal"></a>

## ⚖️ 法律声明 · 权利人通知

本项目为**个人、非商业、非官方**的互操作性研究项目：

- 与Godox及其关联公司**无任何隶属、合作、授权、赞助或背书关系**
- **不收录、不分发**任何厂商固件、升级工具、官方文档或商标资产
- 逆向分析产物为**片段式研究笔记**，无法还原为可运行固件
- 作者的目的是支持用户为**自己拥有的设备**做兼容性与无线安全调整

**若您是权利人并认为本项目侵犯了您的权益：**

| | |
|---|---|
| 📧 **联络通道** | **[GitHub Issues](https://github.com/shengmojiaogexing/godox-firmware-lab/issues)** · `54169606+shengmojiaogexing@users.noreply.github.com` |
| ⏱ **下架承诺** | 收到通知后 **72 小时内**删除或修改 |
| 📄 **所需材料** | 一封说明情况的普通邮件即可，**无需律师函或 DMCA 正式通知** |
| 🤝 **态度** | 愿意以对话方式解决，不争辩、优先配合 |

完整的项目性质说明、内容边界、已采取的合规措施与处理流程，见 **[LEGAL.md](LEGAL.md)**。

---

<a id="changes"></a>

## 📜 更新日志

### 2026 年 12 月 30 日 · Windows 9.1.2-r12 测试版

- **版本号修复**：r11 测试版的程序本体仍上报 `9.1.2-r10`，导致更新中心反复提示升级 r11、安装后仍显示 r10。r12 统一版本号为 `9.1.2-r12`，可正常识别为最新版。
- **G3 Legacy 刷写**：包含 r11 的修复——首个数据块返回重复状态 ACK 时不再误判为序号错误；设备型号、协议命令、传输校验与后续序号检查保持不变。
- **升级**：Windows r7–r11 用户可在更新中心更新到 r12，或直接下载本轮 EXE 覆盖安装。Android 仍为 4.4.1（20），内容包不变，无须重装；本次不需要重刷设备。

### 2026 年 12 月 29 日 · Windows 9.1.2-r10 测试版

- **核心更新下载**：安装包下载等待时间由 30 秒延长到 120 秒，网络中断后自动重试 2 次，失败时清理半截临时文件。修复更新中心提示「核心更新失败: 下载 Core 更新失败: The read operation timed out」的问题。
- **升级**：Windows r8 / r9 用户可在更新中心检查更新；Android 仍为 4.4.1（20），内容包不变，无须重装。本次不需要重刷设备。⭐ Star 请点 [主项目](https://github.com/shengmojiaogexing/godox-firmware-lab)。

### 2026 年 12 月 29 日 · Windows 9.1.2-r9 测试版

- **软件授权**：关闭弹窗或切换页面后，较晚返回的检查结果不再重新弹窗。「重新检查」保留输入，短暂断网后可重新核验已有授权。生成固件和进入刷机台仍需通过验证。
- **AD100 Pro II V1.07**：按实际菜单显示功率选项。第 14 项 KEY 可掉电保存，AR 是预留状态，当前与 ON 相同，未启用抗重放。本次仅修正说明，不需要重刷设备。
- **升级**：Windows r8 用户可在更新中心检查更新。Android 仍为 4.4.1（20），无须重装。感谢支持，⭐ Star 请点 [主项目](https://github.com/shengmojiaogexing/godox-firmware-lab)。

### 2026 年 12 月 29 日 · Windows 9.1.2-r8 / Android 4.4.1（20）测试版

> **更新中心会提示已安装用户升级。** Android 沿用调试签名，非正式发行签名。尚未完成真机刷写验收；请勿在工作设备上试刷。子仓下载窗口以群公告为准。

- **设备库**：补充 V1mid S / F，区分 X3 Pro N V1.14 两个原厂修订；详见 [本轮维护记录](docs/OPENFLASH-20261229.md)。
- **固件定制**：宽屏三列、窄屏两列；常用组合、原厂文件识别和已选清单放在选机型这一步。
- **使用与发布**：固件生成与刷机台共用当轮软件授权。[主项目](https://github.com/shengmojiaogexing/godox-firmware-lab) 与 [安装包子仓](https://github.com/shengmojiaogexing/OpenFlash-Releases) 分开维护。

- **X3 Pro N**：根据 V1.14 原厂修订显示对应的 TTL 选项和说明。无原件时采用新修订默认值，避免误开旧版专用开关。
- **版本说明**：r8 在本机内置新版图文手册，Android 4.4.1 沿用调试签名。历史记录中的下载地址、适配数量及服务器策略仅代表对应版本。

> 📚 以下保留闭源前的历版记录，查当前版本请回到 [维护状态](#maintenance)。

### 2026 年 12 月 20 日 · 用 AI 更新定制固件

- **保留原来的设置。** 电脑上的 AI 可以查工坊生成记录，复用本机配置、配对预设或这台设备上次确认正常的任务。可以只改指定选项。下次同时说出同款名称和成功任务号，就会沿用实测正常的版本，无需再试两版。
- **中文输入。** 从聊天里复制命令时，型号和文件路径两边的中文引号也能识别。只查型号时，AI 可以直接列出候选版本。
- **从准备到开机检查。** 新脚本能更新签名规则、核对基础文件、生成并校验定制固件。经你同意，AI 可以预检 USB、写入、查进度并记录实际使用结果。只要文件仍可单独导出。
- **同款两版。** AD200 Pro 一代及 X2T-S、C、N 的 G3 Legacy 版本可按顺序试。第一版写完并确认功能异常才换另一版。断线不会触发换版。恢复用的是对应基础文件，不包含设备原来的定制设置。

本次更新随[项目源码](https://github.com/shengmojiaogexing/godox-firmware-lab)提供。只更新应用内的内容包不会装上新脚本。测试使用模拟 USB，实际效果请在自己的设备上检查。[给 AI 的短说明](AI-HELP.md) · [详细步骤](docs/AI-UPDATE.md)

### 2026 年 12 月 20 日 · 设备菜单、亮度显示和安卓固件生成（固件内容包）

本轮修复已收录在内容包 `2026.12.19-876b70e` 中（随后续 `main` 自动更新；以软件「更新」显示为准），后续内容包沿用这些修复。Windows 程序仍为 9.1.2-r7，安卓程序仍为 4.4.0。只想查型号或看更新，不用接线，也不用刷机。

- **引闪器菜单。** XPro II 的 S、F 版开启 USB 引闪后，进入菜单时不会再跳错页。六种卡口都调整了背光和 KEY 标题位置。X2T、XPro 和 XPro II 修正 STEP 菜单中的功率数字、间距和小数下限，能显示完整的最低功率（例如支持 1/8192 的 X2T 能看全 8192 这四个数字）。原来的步长和选择保留。[查看界面修复记录](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/59)
- **闪光灯设置。** V480 和 V1 mid 修复了退出设置再进入时可能卡住、从设置返回主控页、重复进入设置的问题。iT32R 的旧选项「0-30m」现在显示 KEY ON，「1-80m」显示 KEY OFF，以前选的值会保留；它们只控制是否使用私有密钥，不改变引闪距离。
- **功率和状态显示。** AD1200 Pro 的第二套硬件配置（部分版本）打开高速同步后，刷新画面会保留所选功率，不再把选好的低功率改回 1/64。AD600BM II 刷新时会跳过尚未创建的图标。AD200、AD300、AD400、AD600 的 Pro II 版和 Lux Master 调整了状态栏和读数位置。V1、V1 Pro 和 V860 III 在 1/1024 档的补偿符号不再和数字挤在一起。
- **安卓固件生成。** 安卓手机现在可以直接用已下载并校验的 DFU 文件为 XPro 的 C、N、S、F、O 版和 X1T 的 F、O 版生成固件，修复“手机已有文件却仍然提示缺少文件”的问题。[查看安卓修复记录](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/61)
- **内容包文字。** 统一卡口名称和提示文字，相同选项生成的固件内容保持一致。[查看文字调整记录](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/62)
- **更新中心。** 同步程序增加了保护：部署新版同步程序后，如果上游没有新提交，定时检查会保留管理员手动选择的版本；上游有新提交时仍会检查并发布。[查看同步修复和部署说明](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/60)
- **使用说明和 AI。** 新增按任务查找的简明步骤、[给 AI 的操作说明](AI-HELP.md)和文字反馈示例，修正工坊内的目录跳转和窄屏排版；源码新增 `scripts/ai_studio.py`，能使用终端的 AI 可以安装并启动工坊、检查网址、查找型号、核对输入文件和生成经过校验的压缩包。当时的版本只制作文件。新版写入步骤见[定制更新和恢复](docs/AI-UPDATE.md)。

本轮用 125 种设备配置和另外 925 组选项做了离线检查。电脑端和安卓端的生成结果都与对应的参考文件一致（安卓默认生成从 118/125 恢复到 125/125，7 个版本 54 组样本一致），11 项设备界面测试通过。以上结果来自程序检查和模拟操作，未逐台验证实际拍摄和亮度。

### v9.1.2-r7（2026-12-20 · 重启启动异常修复 / README 自动拉取页 / G1 驱动一键安装与 V860II 兼容）

- **重启/自更新启动异常修复**：修复应用内「立即重启」或 Core 更新自动重启时，新实例继承 PyInstaller onefile 的 `_PYI_*` / `_MEI` 环境变量、复用旧实例临时目录；旧实例退出清理后新实例因缺少 `base_library.zip` 报「启动异常」并残留 `Failed to remove temporary directory`。启动新实例前清理环境并设置 `PYINSTALLER_RESET_ENVIRONMENT=1`；静默升级 cmd 脚本先清环境再安装/重启；无头模式保留 `--no-open`。**r6 用户请手动安装一次 r7 安装包（数据/内容保留）**，之后重启与自更新正常。
- **README 自动拉取页**：更新中心新增 `GET /openflash/api/v1/readme`（优先 GitHub `main` 最新 raw，回退同步仓库）；EXE 新增 `/readme` 页面与顶栏「使用说明」入口，自动拉取并渲染 Markdown（marked，MIT），带目录、来源/commit/更新时间、刷新、相对图片/链接改写为 GitHub 地址与离线内置回退。
- **G1 驱动一键安装（V860II 等）**：随包内置 libusb-win32 驱动包（`DUF GODOX`，`03EB:2FED`，覆盖 V860II 全系 `.fri` 等 24 款）及 libwdi installer helper；刷机台新增驱动面板，一键安装（UAC，可离线预装）；`03EB:2FEA` 等其它 G1 型号内置 Zadig 2.9 手动 WinUSB 兜底；驱动来源与许可见 [`flasher/drivers/README.md`](flasher/drivers/README.md)。
- **G1 刷机兼容加固**：Windows 扫描在驱动服务名未识别时，额外尝试 libusb0 符号链接（`\\.\libusb0-*`）与 WinUSB 接口直连兜底；驱动状态面板同时展示 PID/当前驱动/建议；修复 V860II G1 刷机前需手动装驱动或驱动已装但识别不到的问题。
- **构建与发布**：Windows 安装版 `OpenFlashStudio-Setup-9.1.2-r7-build2.exe`（大小与 SHA-256 以 Release / `OpenFlashStudio-SHA256SUMS.txt` 为准；内含内置驱动包）；Android 保持 `v4.4.0`（versionCode 19，`32,026,660 B`，SHA-256 `420565B1FBFCED4A85981A1A025178E5BC34FE94DC368B381569E949ABA84AE3`）；便携版继续不对外分发。
- **验证**：r7 安装版静默安装/启动/卸载、`/api/health` = `9.1.2-r7`、连续两次 `/api/update/restart` 正常、无新增启动错误日志；`/readme` 页面与 `/api/readme` 自动拉取更新中心 README 正常；`/api/flasher/drivers` 在冻结 EXE 中识别内置驱动包/已安装驱动/Zadig；G1 本地自更新（检查→下载→cmd 静默安装→新实例重启）链路通过；`flasher` 45 项单测与前端 JS 语法检查通过；APK 未改动（沿用 v4.4.0 构建）。

### v9.1.2-r6（2026-12-20 · 更新中心 / Content Pack / 安装版与客户端自更新）

- **OpenFlash 更新中心**：在 `studio.zero-ai.cloud` 中控台新增「OpenFlash 更新中心」（`/openflash/admin`），支持管理员 / 更新者两种角色、更新公告发布、固件内容包管理（上传/发布/回滚/审计）、Core 安装包发布与回滚；公开接口提供 manifest、公告与签名下载。
- **固件内容包（免重打包更新）**：设备补丁与规则（`keypatch/` 运行模块）作为 RSA-2048 签名的内容包发布；EXE/APK 启动时自动检查、下载、验签并原子安装，下次启动生效；日常固件更新无需重新打包客户端。
- **EXE 安装版与自更新**：新增 Inno Setup 按用户安装版（无需管理员权限，支持开始菜单/桌面快捷方式与卸载），应用内「更新」面板自动检查公告/内容包/Core，并支持下载安装新版核心程序后自动重启。
- **Android v4.4.0**：新增更新公告弹窗、内容包自动检查与安装、APK 新版本下载与系统安装器引导；沿用既有签名以支持覆盖升级。
- **GitHub 自动同步**：服务器定时拉取 `main`，通过 CI 状态检查与本地编译/设备注册校验后自动生成签名内容包、发布并生成更新公告；支持手动触发与版本回滚。
- **安全边界**：内容包签名私钥仅保存在服务器；客户端内置公钥并校验签名、SHA-256 与文件清单；上传与同步均需通过设备注册表校验；低功率实验档等硬件风险提示保持不变。
- **本轮构建**：Windows 仅提供安装版 `OpenFlashStudio-Setup-9.1.2-r6.exe`（18,135,867 B，SHA-256 `45994B8FD3FADDBADC4C8F76517B643AC5A11821A5AFEE0AD7662A1419DF7735`，便携版已从官网/Release 下架）；Android `OpenFlashStudio-Android-v4.4.0.apk`（versionCode=19 / versionName=4.4.0，32,026,660 B，SHA-256 `420565B1FBFCED4A85981A1A025178E5BC34FE94DC368B381569E949ABA84AE3`）。已同步 GitHub Release、官网下载区与 `studio.zero-ai.cloud/openflash` 更新中心。
- **本轮验证**：Inno Setup 静默安装/启动/卸载通过；安装版 EXE `/api/health` 返回 `9.1.2-r6`，`/api/update/check` 成功并自动安装内容包；APK `testDebugUnitTest` + `assembleDebug` 通过、`aapt2` 确认 `versionCode=19 / versionName=4.4.0`；更新中心管理员/更新者权限、公告/内容包/Core 上传发布、内容包与 Core 签名校验、GitHub main 自动同步、公网下载 SHA 校验均通过；低功率/HSS 实机验证边界不变。

### v9.1.2-r5（2026-12-20 · PR #52/#56 全卡口主控、All-Shoot 群拍与 HSS / Direct EV 修复 + EXE/APK 重建）

- **社区协作合入**：合并 [PR #52](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/52)（[@VailElla](https://github.com/VailElla)，含 [PR #56](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/56) / issue #55 的 iT32 设置页修复）：全卡口主控单组调节、All-Shoot 单拍/群拍、HSS 快门与低功率修复、Direct EV TTL 扩展及 X3 Pro 显示修复。
- **全卡口单组与 All-Shoot**：X3 Pro / V100 / iT30Pro 的单组调节由 S 版扩展至全部 16 款（`group_controls` / `tx_gr_scroll`，默认关闭）；98 个主控可在设备上切换单拍（ONE）/ 群拍（ALL），新增 53 个机内菜单入口；群拍在拍摄准备阶段重发本机组参数，保留独立测光、关闭组与 APP 控制。iT32 系列通过磁吸数据包同步 X5 的拍摄模式选择。各系列入口、分组范围与复测步骤见 [`docs/SHOOT.md`](docs/SHOOT.md)。
- **HSS / 低功率 / Direct EV**：修正 X3 Pro S 与 AD200 Pro II 在 Direct EV + HSS 下 BA 准备阶段只发 `D5`、灯端等待完整快门指令的问题（保留 B3 同步标志并使用 `D5 19`；B6 仅在协议要求时预装快速触发）；M 高速同步沿用所选功率范围，修正显示回写、拨轮、拖动、重绘、无线接收与计时器查表；AD200 Pro II 默认可选 1/1024、实验选项可到 1/8192，iT30 Pro 手动调节可拖过 1/16；低功率扩展档位未经实灯测光标定，相邻档位在硬件下限附近可能无差别或不稳定。
- **显示修复**：iT32 / iT32WZ 修正 KEY、OPT 设置磁贴 RGB565 颜色与 16 B 大字形记录（`LV_FONT_FMT_TXT_LARGE`），恢复中文标题与状态栏配色（PR #56，已关闭 issue #55）；X3 Pro 五卡口修正最低功率滚轮 `1.1/1` / `1.3/1` 的字距、进度条与四组显示条边界。
- **验证与边界**：新增 `verify_hss` / `verify_direct_ev` / `verify_touch_power` / `verify_shoot*` / `verify_x3pro_display` 等离线回放并接入 CI；本地就绪镜像严格自检 124 台通过（AD100 Pro II 需自备 V1.07 镜像），PR 作者分叉环境含该镜像时 125 台通过；CI 与本机新增回放均通过。本版仅含源码、测试与文档，未做实机刷写或测光，快门帘覆盖、无线时序与极低功率出光仍需硬件验证。
- **桌面端与 Android 重建**：`OpenFlashStudio.exe`（v9.1.2-r5，16,222,259 B / 15.47 MB，SHA-256 `AD98D75BCB99AB7B65606C8825ECDBCE55331A308C946EDC70A590504547745F`）与 `OpenFlashStudio-Android-v4.3.3.apk`（`versionCode=18 / versionName=4.3.3`，31,993,318 B / 30.51 MB，SHA-256 `96CDD118370EE9668F5CC756037EC4FF1C7B0C8F3A6AC42F2942051D3754AA3F`）已重新打包，包含 PR #52/#56 全部代码与最新设备/选项；已同步更新 GitHub Releases 与官网下载区。
- **构建验证**：EXE 无头启动 `/api/health` 返回 `9.1.2-r5`、125 款设备，`x3pro` 含 `group_controls`、`v100n` 含 `tx_gr_scroll`；APK `testDebugUnitTest` + `assembleDebug` 通过，`aapt2` 确认包名 `io.github.shengmojiaogexing.openflashtrigger`、`versionCode=18 / versionName=4.3.3`，`app.imy` 内含 `shoot_*` / `hss_*` / `compact_direct` 等新增模块。
- **文档同步**：README 更新 Direct EV 覆盖为 98 发射端 / 83 接收端，新增 All-Shoot/全卡口单组与 HSS 特性说明、群拍/单组/HSS/iT32 显示 FAQ、`docs/SHOOT.md` 链接、项目结构与测试命令，并补充社区贡献署名。

### v9.1.2-r4（2026-12-18 · AR 文件派生 + Android 重编）

- **AR 密钥「从文件派生」**：把短口令写入 txt 后，按 **SHA-256(文件原始字节) 前 128 位 → 32 位大写 HEX** 自动派生并填入 AR 密钥。Studio「AR 独立加密密钥」右侧新增 **「从文件派生」** 按钮；Android AR 密钥栏新增 **「文件派生」**；CLI 新增 `python keypatch/keypatch.py ar-from-file <文件>`、`patch/patch-all/verify --ar-secret-file <文件>`。三端同一规则，同一文件得到同一密钥；空文件拒绝，换行/字节变化会改变结果（不做换行规范化）。
- **Android v4.3.2 重新编译**：`OpenFlashStudio-Android-v4.3.2.apk` 重新打包，包含 PR #47 的移动端 Python 更新（125 款设备、V100 生成器独立加载、USB 短写/中断保护等）、AR 文件派生入口及 #27 悬浮快门修复；`versionCode=17 / versionName=4.3.2`。
- **桌面 EXE 重新打包**：`OpenFlashStudio.exe` 同步包含 AR 文件派生（Studio 前端 + Python 核心）与 r3 全部内容。
- **文档与测试**：README / keypatch README / Android README 补充文件派生说明；新增 Node 探针 `studio/tests/probe_ar_file.mjs`（5 项）并接入 CI；`antireplay.py` 与 Android 单元测试增加 `123456` → `8D969EEF6ECAD3C29A3A629280E686CF` 黄金向量。

### v9.1.2-r3（2026-12-18 · 社区协作与工具修订）

- **社区协作合入**：合并 [PR #47](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/47)（[@VailElla](https://github.com/VailElla)：USB 刷写与固件校验、iT30Pro S 四槽预设、V100/V100S 设置与滑动修复、X3 Pro S 单组调节）与 [PR #28](https://github.com/shengmojiaogexing/godox-firmware-lab/pull/28)（[@Eiranya](https://github.com/Eiranya)：X3 全 6 卡口顶栏等间隙重排、设备信息页 `Battery: NN%` 电量行、POSIX 只读固件上传修复）。
- **X3 全系界面增强**：顶栏按相邻 ink 边缘等间隙 8 px 重排（电池图标冻结原位；隐藏图标按可见集合补位，5 图标瞬时态回退原版）；设备信息页新增实时 `Battery: NN%` 行（复用原版 permille 链、整数百分比去抖）；`--opt devinfo_batt=false` 可关闭并逐字节还原。
- **iT30Pro S / V100S 主控 Gr 与单组调节（实验，默认关闭）**：iT30Pro S 新增 P1–P4 四槽布光预设、主控 Gr 滑动选组、拍摄/单触点/常亮灯/TTL 收发菜单与单组遥控；V100S 支持主控 Gr 滑动选组、A–E TTL、状态栏恢复与设置重入死机修复；均支持 0.1 / 0.3 EV 步进与最低功率联动。
- **X3 Pro S 单组同屏调节（实验，默认关闭）**：单组页直接调 ZOOM、造型灯亮度与色温；保留组开关、上下切组与拨轮；`--opt group_controls=true` 开启。
- **造型灯调温与 X3 Pro**：AD200 Pro II 两路无线接收新增 `A9 <组> D8 <百K>` 调温（2800–6000 K），X3 Pro 全 5 卡口拨轮均可发送；X3 Pro S 色温滑条改为按手指位移换算并保留取整余量；修复频道扫描 RSSI 截尾均值受采样顺序影响；X3/X3 Pro 首次初始化/恢复出厂默认中文，载入预设保留当前语言与亮度。
- **V860II-N (G3) / AD600BM (G3) 菜单与旋钮修复（#29）**：KEY 行分别在 V860II-N 第 3 页和 AD600BM 第 4 页独立绘制，消除首页 APO / 第二页 LIGHT 文字重叠；C.Fn 回绕不再改写 M 档共享寄存器，M 档恢复原版逐档序列。当时两款均未扩档。后续 main 的 V860II-N G3 已增加 1/1024 选项。
- **X3-S 精准线性 TTL Sony HSS 修复（#32）**：补上 Sony `sync=0x08` 回退 HSS 判定（`hss_aux` / `aux_70` / `mi_rx9`），M 档 + HSS 正确置 HSS 标志并预装热靴高速同步触发，修复快门 >1/320 不引闪。
- **刷机、USB 与导出加固**：G3 开刷前实时 A0 复检、空型号 ID 拒绝、短写即停、G2 擦除不重发、扫描/刷写互斥；X3 USB 首次下载/缓存与中断保护；G1–G3 型号识别、X2T-S / V100S / V860III-S / iT30Pro S 识别与 X3 Pro 向量表基址；多镜像 ZIP 必须解压选择单文件；G3 V2.0 容器保留内嵌名并校验 MD5，校验失败停止导出。
- **V100 / V480 / V1mid N 与模拟器**：中文菜单显示「抗重放」「关闭光控」；V100S / RC9 滑动与设置重入修复；模拟器按热靴灯无线模式与 TX ID 发送试闪帧；Android 端 V100 生成器独立加载修复。
- **AD200 Pro**：标准版统一脉宽生成并修复 1/8192 按键覆盖与 HSS 返回异常；标准版 / Ver.A 校验密钥与镜像，Pro II 先检查输入长度；AD200 Pro II 普通 M 可选实验下限 1/8192。
- **测试与 CI**：新增 X3 Pro S 单组、iT30Pro S / V100S 界面、V100 滑动、G3 旋钮、AD200 Pro II 调温、X3 USB 可靠性与 Studio 模拟器测试；CI 增加 Node 语法检查、最低功率 / 刷机台探针与模拟器 API 测试；修复 Windows 下 G2 超时单测的时序偶发误报，并让 G1 接受 `dfuDNLOAD-SYNC` 过渡态。
- **复现与版本**：用 `python keypatch/keypatch.py --version` 或 Studio 构建清单查看工具修订号；机内显示沿用 `V9.1.2` 或段码 `9.1`。可用 [按机型自检](keypatch/README.md#二命令行速查) 验证已有原版镜像。

### v9.1.2（2026-12-08 ~ 2026-12-09）

- **全系 124 款机型统一 `V9.1.2`（新增 G3 新主板 AD600BM & V860II-N）**：统一全部 124 款固件与 Studio 版本号显示至 `V9.1.2`，新增 **AD600BM (G3 / V1.3)** 与 **V860II-N (G3 / V2.0)** 两款 STM32F0 G3 主板专用模块（独立 C.Fn `KEY` 项零占用原版、Flash 持久化、出厂复位清零、三层 SPECK-64/128 抗重放，其中 V860II-N G3 支持 Master TX + Slave RX 双端抗重放），升级 X2T 开机启动画面，优化 XPro II 代码洞空间并修复仿真器单测。
- **防砖刷机台底层重写（`OpenFlashStudio.exe`）**：针对识别冲突刷砖问题重写防砖联锁 —— 严格校验设备 ID 阻断子串碰撞、擦除前实时复检拦截降级或换机误刷、硬件上报 ID 永不回退队列兜底、拦截 G2 布局越界与只读 Bootloader 扇区；修复 G2 `STTub30` 的 `IOCTL_GET_CONFIG_DESC` / 字符串语言序 / 超时问题。
- **预设系统跨系列下放与快捷入口**：
  - **X3 Pro（全 5 款）**：下拉快捷菜单新增一键「预设 / Preset」直达入口。
  - **X3（全 6 款）**：移植 8 槽位 A/B 双扇区掉电原子预设（P1..P8 + 下拉快捷胶囊），新增预设页 **12 按钮滚轮编码器焦点组**（支持滚轮旋转切换、原生焦点框与点按确认，Save/Del 重绘后自动重建焦点组）。
  - **X2T（全 10 款）& XPro II（全 6 款）**：完整移植分组预设保存/读取功能（X2T 独立 2 KB Flash 页 5 槽 SAVE/LOAD、XProII 原生 5 槽加固保键防回滚），打通 `1/8192–1.3/1` 宽功率扩展，并新增片上 **Type-C USB 2.0 FS HID 手机直连引闪引擎（`keypatch/trigger_usb_hid.py`）**——横跨 STM32F072（12 款）、STM32G0B1（X2T-C Z02）与 Nations N32G45x（3 款），采用 10 微模块精确多洞装箱保持零文件长度变化，与 X3 手机端 100% 同协议（`VID 0x0483 / PID 0x572B`、`5A A5` 帧 + `0x85 PONG v2`），通过 16 款 × 5 组合共 80 轮 Unicorn 虚拟 USB 主机全链路验证，同步更新 Android App 与 Studio 识别支持。
- **多品牌 BLE 常亮灯协同**：在 Python / Studio / ESP32-C3 协处理器 / Android 全链路新增 **Amaran Pano 60c（Telink SIG Mesh）** 控制，并将 `ble_bridge` 打包进独立 EXE。
- **深度融合 T.hiery（[@ggssghatsys-beep](https://github.com/ggssghatsys-beep)）开发的 iT32、iT32R & V100 全五卡口最新基线**：
  - **iT32 V1.18（`it32-v1.18-x5-gr-test3` · `ff7c4ed`）**：升级至 T.hiery 最新 X5 联动与 TTL 刷新版（X5 联动、TTL 模式定向刷新、E6 补偿从灯数值与橙条同步、快慢拖动微调、主控/X5/从属浅睡节电、USB 充电熄屏保护、P1–P8 预设、造型灯手势待机、下拉「联调」、五卡口群拍、16 组逐组变焦与 `1/1024`），工坊采用 6 段纯 `0xFF` 主 Flash 洞穴零冲突装箱并叠加私有 KEY + 三层抗重放 + 7 份 X5 同步字。
  - **新增圆头版 iT32R V1.02（`it32r-v1.02-test5` · `05b370c`，设备 #125）**：基于 T.hiery 开发的 iT32R Test5 全功能基线，在主 Flash 末尾 180 B 纯 `0xFF` 空洞中无损叠加私有密钥（复用 Trigger Dist 并旁路 PA 衰减保满功率）与 7 份 X5 子固件同步字，支持 Studio 一键拉取与 **`T.hiery 开发`** 徽章。
  - **V100 C / N / S / F / O 全五卡口（`v100-rc9-rtc-standby-test1` · `496027f`）**：通过零版权字节增量模块 `v100_thiery_delta.py` 完整融合 T.hiery 开发的 V100 RC9 基线，实现与 T.hiery `unpack` 桩零冲突串联与独立 EEPROM 槽位持久化。
- **修复 X3 全 6 卡口 ALL 组总功率滑块方向反转 Bug**：根除原版 `calc_all_headroom` 使用有符号 8 位 `sxtb`/`ldrsb` 在 `1.1/1 (0xFE)` 或 `1/4096..1/8192 (>=0x80)` 下产出负余量（`-2`/`-126`），导致 ALL 组滑块向 `-` 滑动功率增加、向 `+` 滑动功率减少的缺陷，改为全无符号计算并钳位 `0..127`。
- **全系 94 款引闪器与闪光灯升级精准线性 TTL（Direct EV TTL · `0xE0..0xE5`）**：覆盖 X3×6、X3 Pro×5、XPro2×6、X2T×10、XPro×6、V100×5、V480×5、V1midN、iT30Pro×6、iT32×2、V1×6、V1Pro×5、V860III×5、TT350×6、V350×5 及 15 款外拍/影室灯，彻底修复负 FEC `+3 EV` 下溢爆闪、8-bit `uxtb` 回绕黑片、Nikon高 ISO 归零与FUJIFILM暗部阶跃等缺陷，机内触屏新增「标准原版协议 / 精准线性协议」掉电持久热切换；并修复 X3-C Page 17 按钮因 RAM 与 `lv_indev_data_t` 冲突导致的无法点击问题（迁至 `0x2005FC00` + 异步 `0xA0`）。
- **X3 全系下拉预设与四页深色设置界面重做**：下拉快捷菜单重排为对称 2×2 `108×108` 大圆钮网格（锁屏 + 预设）；重构 `LED灯` / `KEY模式` / `预设` / `TTL协议` 四个深色设置页视觉与全页滚轮焦点组，并修复退出自定义页回设置网格时的 Case 0 越界隐患。
- **合规治理与历史清洗**：清除历史反编译产物、官方上位机 QML 与预编译 APK，统一清理反编译器符号与商标越界命名，完成 Git 历史残留清洗。
- **社区 PR 正式合入主线**：合并 PR #5（Eiranya，AD100Pro II 完整菜单项 #14 / `1/1024` / `1.1/1` / 顶栏徽章）与 PR #6（Eiranya，macOS 原生启动层 / 脚本 / HID 刷写器）。
- **真机问题集中修复**：
  - **iT30Pro（全 6 款）& iT32 / iT32_WZ**：修复 `lv_obj_add_flag_va` 与 `lv_obj_clear_flag_va` 地址颠倒导致的 16 分组 `A-C`/`A-D` 不可点及隐藏光控反向（附机器码静态守卫）；接入 `lv_obj_is_valid` 并拆分 `cave_sbar_wrap` / `cave_sbar_wrap_tx` 彻底消除切换本地闪光时的悬空指针 UAF 死机；TX 分组卡片升级 24px 全十六进制字库并调用 `lv_obj_align_to` 重新居中，顶栏 `A-C`/`A-D` 升级深青绿圆角胶囊按钮并扩大点击热区；新增 16 组全量无线功率同步（`0x50/0xB1/2`）、`1/1024` IGBT 安全下限钳位（`rsb #0x50`）与下拉菜单胶囊前景 Z 轴置顶修复。
  - **X3 Pro（全 5 款）**：修复 `X3 Pro S` 点击 MENU 关机（补偿 `SetView::setupScreen` `r4+=0x3000` 并对齐 `Encoder_Click` 寄存器）；修复 `SetView_Step::setupScreen` 重新进入步进设置页时的 `1/1024` / `1/8192` 选项持久化回显；修复冷启动默认 `flash_sync_mode` 为 OFF，避免关 A 开 B 闪光时 A 组常亮灯误亮。
  - **X3（全 6 款）**：挂钩热靴单字节 `0xD5` 预触发旁路并全系加入 `PRIMASK` SPI 临界区保护；修复预设界面滚轮编码器按下确认键 `LV_EVENT_CLICKED (7)` 响应，并为 12 枚交互按钮加固 `LV_STATE_FOCUS_KEY` 3px 白色滚轮焦点框与 Case 0 退出钳位校验。
  - **AD200 一代与统一 `1/512` 刷机映射**：为 **AD200 一代（`ad200_v1`）** 新增独立 `unlock_512` 真 `1/512` 档位（本地 M/Multi `0x00..0x48` 28 档、`2.7..1.0` 清晰显示、2.4G RF `0x5A` 同步与原版低脉宽标定）；修复 `flasher/auto_match.py` 与 Studio 前端选择统一 `1/512` 时将无独立 `unlock_512` 机型静默回退至原版最低档（`1/128`/`1/256`）的映射缺陷（原生 `1/512` Pro II/BM II 机型保持不强开 `1/1024`，其余 `unlock_1024` 机型自动包含 `1/512`）。
  - **Panasonic Lumix（M4/3 + L 卡口 S 系列 / `-O`）与FUJIFILM（X / GFX / `-F`）精准线性 TTL 兼容完善**：在 X3-O / X3Pro-O 与 X3-F / X3Pro-F 精准线性 TTL 引擎中补齐机身代算 FEC 防双重补偿（`(sync & 0x0F) != 0x0A` 如 `0x08/0x18` 抑制重复叠加并置 `0xE0 bit3`）、FUJIFILM `sync=0x08` 场景下 FP-HSS 握手识别（`fp_flag=1 && fp_sub=1`），以及 X3Pro 全非Canon卡口 `sync=0x2A` 后帘同步（`0xE0 bit2` + `0xE1=0x2D`）。
  - **Sony MI 热靴（iT30Pro-S / iT32 / iT32_WZ）**：SPI3 TX 发包钳位至 `<= 1/256 (0x50)` 防机身重启，RX 回波保护保留本机 `1/512..1/1024`。
  - **V100 / V480 / V1midN（全 11 款）**：扩展 ALL 组减号禁用阈值与 `0.1EV` 滑块右边界 `0x50 -> 0x64`，并同步修复 `0.3EV` 模式下触控滑块与进度条边界。
  - **V860III-S 等多机连续导出验证**：压缩 Unicorn 外设内存映射（`0x40000000/0x30000` + `0x48000000/0x4000`），彻底修复多台设备同时导出时的 256 MB 虚拟地址 OOM 失败。
- **仓库清理与署名更新**：清理忽略的逆向中间产物与无用截图、加固 CI 覆盖，并统一贡献者署名为 `Priestess (@PriestessVFTS)`。

### v9.1.x 大版本重构与演进（2026-12-05 ~ 2026-12-07）

- **121 -> 122 款全系覆盖与抗重放上线（`04e9892` ~ `1854025`）**：
  - 一次性扩展至 121 款（随后新增 **AD100Pro II V1.07** 达 122 款）Godox引闪器/闪光灯支持，统一引入独立 KEY 设置菜单、16 组扩展、抗扫描/抗重放（SPECK-64/128 滚动码 + 白化 + 频偏）。
  - 升级 **128-bit 独立密钥 + PBKDF2 + 频偏解耦** 抗重放体系；加固接收端防计数器饱和永锁与热重启重放攻击，支持超时双帧重同步；修复跨平台 AR 信道号 `off-by-one` 偏差；Studio 新增 CSRF / DNS Rebinding 防护。
- **G1–G3 统一免导出刷机台 & Aurora 极光版 Studio（`3b503df` ~ `d432a01`）**：
  - Studio 重构为 **Aurora 极光版三工作区一体化中控**（固件工坊 / 无线仿真 / G1–G3 统一刷机台），支持免导出直刷、USB 自动识别队列连刷与紧凑型选项面板。
  - 初步引入 **macOS 原生启动层与 HID 刷写器** 适配。
- **功率上下限完全自选（`919f719` ~ `f72d1a1`）**：
  - 开放自定义最低功率（`1/256` ~ `1/1024` 及实验性 `1/2048` / `1/4096` / `1/8192`）与最高功率（关闭超频 `1/1` / 稳妥 `1.1/1` / 实验性 `1.3/1`）。
  - 新增 **AD200 V1** 实验性 `1/2048 ~ 1/8192`（`-1.0/-2.0/-3.0` LCD 显示）；修复 **AD200A / AD100Pro** `1/8192` 代码洞与 AR 启动区重叠。
- **iT32 / iT30Pro / 多机型专项增强与修复**：
  - 融合 **iT32 V1.18**（PR #3 / #4）`1/1024` 基线、7x X5 子固件同步、八槽预设与 16 组逐组变焦，豁免 6 组周期循环 `0xFE (1.1/1)`。
  - 解锁 **iT30Pro** 全 6 卡口 TX 16 组翻页、触屏功率滑块下探至 `1/1024` 与引闪前全 16 组状态同步。
  - 修复 **AD200 Pro II** 按 MENU 死机重启（BL 中间跳转缺陷）与图标重叠；修复 **X3 Pro** 第 15 项 KEY 点击 / 4 行 `1.1/1` 显示 / 顶栏裁切；修复 **X3** `1/1024 +0.x` 格式显示；解除 **V860III** 主控 HSS `1/128` 钳位至 `1/1024`；修复 **V860II / TT685** `1/1024 +0.3/+0.7` 重叠、RX 功率居中、`0-9` 组数字居中与 `[AR]/[ATK]` 倒字；**AD600** 改用 9px 中号数字字库居中组号，并对 2021 年后 G3-PCB 版 AD600BM/M 增加防砖红色警告。
- **X3 Type-C 手机悬浮引闪 & Android 协同 App（v1.0.1 -> v3.0.0）**：
  - 集成 X3 Type-C USB HID 亚毫秒触发协议与 Android 悬浮引闪 APK；迭代修复 Android 14 USB PendingIntent/FGS 崩溃，新增横竖屏双快门坐标、双阶段闪光同步延迟自动校准，并在 v2.0~v3.0 升级为 100% 原生 Kotlin UI，集成触发器管理与 Dream AI 修图工作流。
- **安全与法律文档补强**：强化非官方声明、`1.3/1` 烧机与高压安全提示及反倒卖声明。

### v1.0.0 初始版本与早期演进（2026-11-07 ~ 2026-11-26）

- **2026-11-07（`2a10c1f`）**：项目初始提交 —— Godox固件研究工坊上线（可视化密钥工坊、基础多设备固件逆向与模拟环境）。
- **2026-11-11 ~ 2026-11-12（`3ad26b9` ~ `97767df`）**：新增 7 台设备支持（覆盖首批 13 台设备），Studio 首页重构为分步向导并加入交互动效、固件卡片缩略与 Nginx HTTPS 部署运维文档。
- **2026-11-18（`dc1d858` ~ `8dffb09`）**：发布 **`v1.0.0`**；许可证由 MIT 变更为 **GPL-3.0-or-later**，重建开源规范 README，新增法律声明与权利人 72 小时响应下架通道（`LEGAL.md`），清理自动反编译产物与临时目录并修正 GitHub Linguist 统计规则。
- **2026-11-25 ~ 2026-11-26（`04cd71f` ~ `6d2c8e5`）**：AD100 补齐 C.Fn KEY 菜单、X3-C 长按开密钥响一声、合并 AD200 Pro II 补丁架构（作者：`Priestess (@PriestessVFTS)`），并在 README 新增 QQ 交流群与二维码。

<div align="center">
<sub>如果这个项目对你有帮助，欢迎点个 ⭐ Star</sub>
</div>
