"""Device capabilities used by Studio, the simulator, Android and build tools.

Membership uses registered image ids. A flash can be a transmitter as well as
a receiver. A selectable protocol, a compiled codec and a measurement channel
are three different things. Unknown targets get no inferred capabilities.
"""
from __future__ import annotations

import re


def _ids(names: str) -> frozenset[str]:
    return frozenset(names.split())


X3 = _ids("x3c x3n x3s x3f x3o x3l")
X3_PRO = _ids("x3pro x3pron x3pros x3prof x3proo")
XPRO_II = _ids("xpro2c xpro2n xpro2s xpro2f xpro2o xpro2l")
XPRO = _ids("xproc xpron xpros xprof xproo xprop")
X2T = _ids("x2tc x2ts x2tc_z01 x2tn_z01 x2tc_v1 x2tn x2ts_v1 x2tf x2to x2tp")
X1T = _ids("x1tc x1ts x1tn x1tf x1to")
RELAY = _ids("x1rc x1rn x1rs x1rc_g1 x1rn_g1 x1rs_g1 xr xrs")
G1_RELAY = _ids("x1rc_g1 x1rn_g1 x1rs_g1")
V100 = _ids("v100c v100n v100s v100f v100o")
V480 = _ids("v480c v480s v480n v480f v480o v1midn v1mids v1midf")
IT30 = _ids("it30proc it30pros it30pron it30prof it30proo it30prol")
IT32 = _ids("it32 it32r")
X5 = IT32 | {"it32_wz"}
V1_PRO = _ids("v1proc v1pron v1pros v1prof v1proo")
V860_III = _ids("v860iiic v860iiis v860iiin v860iiif v860iiio")
DOT = V1_PRO | V860_III | _ids("v1c v1s v1n v1f v1o v1p")
AVR = _ids("v860iic v860iin v860iis v860iif v860iio tt685c tt685n tt685s tt685f tt685o ad360iic ad360iin")
COMPACT = _ids("tt350c tt350n tt350s tt350f tt350o tt350p v350c v350n v350s v350f v350o")
PRO_II = _ids("ad200proii_mask ad300proii ad400proii ad600proii")
# Local bicolor modeling heads with verified digital setpoints.
MODELING_CCT = PRO_II | {"ad300"}
STUDIO = PRO_II | _ids("ad100 ad100proii ad200 ad200a ad200_v1 ad300 ad400 ad600pro ad1200 ad600 luxmaster")
MANUAL = _ids("ad600bmii ad600m ad600bm_g3 p2400")
MANUAL_OUTPUTS = {
    "p2400": {
        "channels": ("ChA", "ChB"), "shared_budget_ws": 2400,
        "checks": {
            "A06": "ChA、ChB 本机及无线 1/1024，双路总预算 2400 Ws",
            "A08": "已登记下限 1/1024，未开放 1/8192",
            "A09": "高速低档尚无灯头证据",
            "A10": "上限 1.1/1，普通功率清除该档",
            "B03": "ChA、ChB 使用 16 个组地址，另有 ALL。同组、异组与关组分别离线回放",
        },
    },
}
TRIGGERS = X3 | X3_PRO | XPRO | XPRO_II | X2T | X1T
DUAL = V100 | V480 | IT30 | X5 | DOT | AVR | COMPACT | {"v860iin_g3"}
TX = TRIGGERS | DUAL
RX = STUDIO | DUAL | RELAY
LAMPS = STUDIO | DUAL | MANUAL
ALL = TRIGGERS | RELAY | LAMPS
TOUCH = X3 | X3_PRO | IT30 | X5 | V480 | V100 | {"luxmaster"}
USB_DEFAULT = X3 | XPRO_II | X2T
USB_ARM_DIAL = _ids("x1tf x1to") | XPRO
USB_DIAL = X1T | XPRO
USB_OPTIONAL = USB_DIAL | X3_PRO
USB_TRIGGER = USB_DEFAULT | USB_OPTIONAL
# The module interface and the extended X3 Pro commands are distinct.
BUTTON_MODULE = X2T | XPRO_II
BATTERY_BARS = BUTTON_MODULE | XPRO
BLUETOOTH = X3_PRO | BUTTON_MODULE
NUMERIC_X1T = _ids("x1tc x1tn x1ts")
DOT_SURVEY = XPRO
SHORT_SURVEY = X1T | DOT_SURVEY
CHANNEL_SCAN = X3 | X3_PRO | BUTTON_MODULE | SHORT_SURVEY
NATIVE_512 = PRO_II | X3 | X3_PRO | {"ad600bmii", "p2400"}
OPTICAL_SKIP = (DUAL - _ids("v860iin_g3 v860iif v860iio tt685f tt685o it32r"))
LOW_M = (TX | LAMPS) - {"ad600bm_g3"}
HSS_M = LAMPS - _ids("ad360iic ad360iin ad600 ad600m ad600bm_g3 p2400 it32")
SHOOT = {
    **dict.fromkeys(X3 | X3_PRO, "设置 / 拍摄模式"),
    **dict.fromkeys(XPRO_II | XPRO | X2T, "C.Fn / SHOOT"),
    **dict.fromkeys(_ids("x1tc x1ts x1to"), "C.Fn-08"),
    **dict.fromkeys(_ids("x1tn x1tf"), "C.Fn-09"),
    **dict.fromkeys(AVR, "C.Fn / SHT"),
    **dict.fromkeys(COMPACT, "C.Fn / SH"),
    **dict.fromkeys(DOT, "C.Fn 4 / SHOOT"),
    **dict.fromkeys(V100, "All-Shoot"),
    **dict.fromkeys(V480, "设置 / Shoot"),
    **dict.fromkeys(IT30, "SHT 或 Gr 拍摄模式"),
    **dict.fromkeys(IT32, "快捷 / All-Shoot"),
    "it32_wz": "设置 / SHT", "v860iin_g3": "C.Fn 3 / SHT",
}

# Only confirmed camera inputs. A sync socket or RX group alone never
# adds a shoe. X5 is a linked component of its host, not an extra target.
CENTER_INPUT = {
    **dict.fromkeys(X3 | X3_PRO, "设置 / Legacy Hot Shoe"),
    **dict.fromkeys(XPRO_II, "C.Fn / 单触点"),
    **dict.fromkeys(XPRO | X2T | AVR | {"v860iin_g3"}, "C.Fn / PIN"),
    **dict.fromkeys(X1T, "C.Fn-01"),
    **dict.fromkeys(DOT, "C.Fn / CENTER"),
    **dict.fromkeys(COMPACT, "C.Fn / Ct"),
    **dict.fromkeys(V480 | V100, "设置 / Center pin"),
    **dict.fromkeys(IT30, "PIN 或 Gr 单触点"),
    **dict.fromkeys(X5, "合体设置 / X5 M"),
}
# On X1T the independent application switch overrides the snapshot flag.
APP_SHOOT = TRIGGERS


def shoot_modes(did: str) -> tuple[str,...]:
    if did not in TX:
        return ()
    return ("ONE","ALL","APP") if did in APP_SHOOT else ("ONE","ALL")


# Verified conversion paths, separate from the Studio exposure model.
# XPro stores individual samples but its button converts a whole set.
TCM_HEAD = V100 | V480 | IT30 | X5
TCM_GROUP = V100 | IT30 | X3_PRO | X3 | XPRO_II
TCM_BANK = XPRO
TCM_GR = IT30 | V100
FEC_ECHO = X5


# Current scene storage. A slot count never implies a TTL group count.
SEGMENT_DIAL = COMPACT
MANUAL_DIAL = DOT | SEGMENT_DIAL | {"v860iin_g3"}
MANUAL_BANKS = {
    **{did: "ABCDE" if did.endswith("c") else "ABC" for did in AVR},
    **{did: "ABCD" if did in DOT and did.endswith("c") else "ABC" for did in MANUAL_DIAL},
}
MIXED_BANKS = {did: "ABCDE" if did == "v480c" else "ABCD" for did in V480}
MIXED_BANKS["it32_wz"] = "ABC"  # fourth row on the unshifted shoe
MIXED_BANKS.update(dict.fromkeys(SHORT_SURVEY, "ABCDEF"))
MIXED_BANKS.update(dict.fromkeys(NUMERIC_X1T | DOT_SURVEY, "ABCDEF0123456789"))
SCENE_PAGES = MANUAL_BANKS | MIXED_BANKS
SLOTS = {**dict.fromkeys(X3_PRO | IT32, 8), **dict.fromkeys(XPRO_II, 5),
         **dict.fromkeys(X3 | IT30 | V100 | MIXED_BANKS.keys(), 4),
         **dict.fromkeys(X2T | MANUAL_BANKS.keys(), 3)}
SLOT_DEPS = {**dict.fromkeys(X3, ("preset",)),
             **dict.fromkeys(IT30 | V100, ("tx_gr_scroll",))}
PANEL = {**dict.fromkeys(TOUCH, "amoled_touch"),
         **dict.fromkeys(RELAY, "mini_receiver"),
         **dict.fromkeys(TRIGGERS - TOUCH - X1T, "dot_matrix_trigger"),
         **dict.fromkeys(X1T, "segment_trigger"),
         **dict.fromkeys(COMPACT, "segment_flash"),
         **dict.fromkeys(PRO_II | V1_PRO | _ids("ad1200 ad600bmii p2400"), "color_lcd"),
         "ad100": "oled_128x64", "ad200": "seg_lcd_ad200", "luxmaster": "round_touch"}

# (domain, Chinese name, English name, unit or short display label).
# Keep persisted option ids and family-specific values stable across releases.
OPTIONS = {
    "anti_replay": ("wireless", "抗重放", "Anti-replay", "AR"),
    "tx_id": ("wireless", "机位编号", "Transmitter number", "TX ID"),
    "mode": ("wireless", "按键模式", "Button mode", "KEY"),
    "key_menu14": ("wireless", "配对菜单", "Pairing menu", "KEY"),
    "badge": ("wireless", "配对标记", "Pairing badge", "KEY"),
    "min_power": ("power_min", "最低功率", "Minimum power", "1/n"),
    "unlock_512": ("power_min", "开放 1/512", "Enable 1/512", "1/n"),
    "unlock_1024": ("power_min", "开放 1/1024", "Enable 1/1024", "1/n"),
    "unlock_8192": ("power_min", "实验低功率", "Experimental minimum", "1/n"),
    "overdrive_level": ("power_max", "本机上限", "Local ceiling", "n/1"),
    "overdrive_11": ("power_max", "超频", "Overdrive", "OD"),
    "native_ttl": ("metering", "线性测光", "Linear TTL", "TTL"),
    "id99_ttl": ("metering", "ID=99 线性 TTL", "ID=99 linear TTL", "TTL"),
    "sony_oem_fix": ("metering", "热靴兼容", "Hot shoe compatibility", "TTL"),
    "tx_gr_scroll": ("group", "主控 Gr 选组", "Group selection", "Gr"),
    "group_controls": ("group", "单组同屏调节", "Group controls", "Gr"),
    "preset": ("group", "布光预设", "Lighting presets", "P"),
    "led_flash_mode": ("lighting", "造型灯闪光", "Modeling flash", "FL"),
    "led_mgr": ("lighting", "独立常亮灯管理", "Standalone lights", "LED"),
    "ui_redesign": ("interface", "界面优化", "Display layout", "UI"),
    "touch_ui": ("interface", "触摸屏入口", "Touch controls", "UI"),
    "devinfo_batt": ("interface", "信息页电量", "Battery level", "%"),
    "usb_trigger": ("connection", "USB 引闪", "USB trigger", "USB"),
}

TX_LABEL, RX_LABEL, PROTOCOL_LABEL = "TTL 发射", "TTL 接收", "TTL 协议"
MIXED = ("混用未修改固件的灯时，用普通无线模式（KEY OFF，关闭抗重放），选「原版协议」。"
         "所有接收灯都支持线性指令时，可手动选择「增强协议」。")
RECEIVE = "「增强」接收标准和线性指令。「标准」只接收标准指令。此设置不改变发射协议。"
BUILD_LABEL = "增强协议与测光修正"
BUILD_HELP = "生成固件时选择是否启用增强协议。关闭后使用原版协议。"


# Radio roles come from the registered image families. Runtime selectors are
# narrower: a bridge may forward TTL without exposing a lamp preference.
_TX_SWITCH = X3 | X3_PRO | XPRO | XPRO_II | X2T | DOT | V480 | COMPACT | IT30 | {"it32_wz"}
_RX_SWITCH = COMPACT | {"it32_wz"}
MODELING_REMOTE = X3 | X3_PRO | V480 | IT30 | V100
# These heads arm the local lamp separately from D3 / D6 and forget the
# arm selection on power-off. Changing a remote group never arms the head.
STUDIO_KEY = _ids("ad100 ad100proii ad300 ad200 ad200a ad200_v1 ad400 ad600 ad600m ad600pro ad1200 ad600bm_g3 p2400")
LOCAL_PULSE = DOT | X5 | STUDIO_KEY
# The same target may contain a working transmitter page and have no
# confirmed actuator at the receiving end. Do not infer one from the other.
LAMP_QUIET = AVR | COMPACT | {"v860iin_g3"}
LAMP_STATE_ONLY = IT30 | {"luxmaster"}
# These C.Fn pages send a single addressed request. They do not replace
# the saved camera focal length or add a continuously tracking zoom bank.
MENU_ZOOM = {**MANUAL_BANKS, "it32_wz": "ABC"}
HEAD_ROWS = {**MENU_ZOOM, **dict.fromkeys(IT32, "ABCDE"), **dict.fromkeys(SHORT_SURVEY, "ABCDEF")}
HEAD_EDITOR = BUTTON_MODULE | AVR | MANUAL_DIAL | X5 | SHORT_SURVEY
LAMP_STEPS = HEAD_EDITOR | V480 | IT30 | V100
SHARED_TTL_LABEL = "TTL 收发"
XPRO2_TTL_PATH = "按 MENU，在 C.Fn 中转过 KEY → TTL TX"

# Adapter declarations. A binding describes where a choice is made and
# retained, independently from codec availability and measured exposure.
PREFERENCE_ADAPTERS = (
    (G1_RELAY, "relay_avr", "GR + TEST"),
    (RELAY - G1_RELAY - {"xr", "xrs"}, "relay_boot", "按住 GR + TEST 开机"),
    ({"xr", "xrs"}, "relay_xr", "菜单 / TTL RX"),
    (X3, "x3", f"设置 / {TX_LABEL}"),
    (X3_PRO, "x3pro", "STEP 页 / TTL"),
    (XPRO | X2T, "trigger", "C.Fn / TTL TX"),
    (XPRO_II, "trigger", XPRO2_TTL_PATH),
    (X1T, "x1t", "C.Fn / TTL TX"),
    (IT30, "gr", "设置"),
    (V100, "v100", "设置 / TTL 发射、接收"),
    (V480, "compact", f"设置 / {TX_LABEL}、{RX_LABEL}"),
    (IT32, "dual_column", "双列协议页"),
    ({"it32_wz"}, "wz", "TTL / POWER"),
    (DOT, "speedlite", "C.Fn / TTL TX、TTL RX"),
    (COMPACT, "segment", "C.Fn / tL、rL"),
    (AVR, "avr", "C.Fn"),
    ({"v860iin_g3"}, "g3", "C.Fn"),
    (PRO_II, "pro_ii", "设置第 17 行"),
    ({"luxmaster"}, "round", "设置第 3 页 / AUT、STD"),
    (STUDIO - PRO_II - {"luxmaster"}, "studio", "接收偏好"),
)
PREFERENCE = {did: (adapter, path) for targets, adapter, path in PREFERENCE_ADAPTERS for did in targets}

RESOURCE_USE = (
    ({"ad200a"}, "F8", "replaced", "沿用 F8 标志位，稳定色温不可用"),
    ({"ad200", "ad300"}, "F8", "preserved", "保留稳定色温"),
    ({"x1rc", "x1rn", "x1rs"}, "CH", "replaced", "按住 CH 开机改用配对入口，占用段码自检分支"),
    ({"it32r"}, "trigger_distance", "replaced", "引闪距离存储位用于 KEY，不改变发射功率"),
    (X3 | X3_PRO | IT30 | {"it32"}, "trigger_distance", "preserved", "保留引闪距离"),
    (XPRO | XPRO_II | X2T | DOT | AVR | {"ad400", "ad600pro", "ad600bm_g3", "ad1200"},
     "light", "preserved", "保留背光"),
    (X1T | X2T, "beeper", "preserved", "保留蜂鸣"),
    ({"p2400"}, "Inter", "preserved", "保留回电灭灯，KEY 使用第 21 项"),
    (PRO_II, "mask", "preserved", "保留蒙版"),
)

# A second builder uses the radio ID as its switch. Other options and the
# ordinary ID must survive returning to the independent KEY arrangement.
ID_SWITCH = {"x3pros": ("mode", "id99")}
ID99_TTL = ("id99_ttl", "native_ttl")
MODE_DEPENDENT = ()  # Both X3 Pro S modes use the same KEY and AR controls.
UI_OVERRIDES = {
    **dict.fromkeys(V480 | IT30, ("touch_ui",)),
    **dict.fromkeys(V100, ("touch_ui", "tx_gr_scroll")),
    **dict.fromkeys({"it32", "it32_wz"}, ("touch_ui", "anti_replay")),
}
KEY_MENU_DEPENDENCIES = {"ad100proii": {"badge": "key_menu14", "overdrive_11": "key_menu14", "anti_replay": "key_menu14"}}
LOW_BASE_FIELDS = {
    **dict.fromkeys(("ad100", "ad200_v1"),
                    ("unlock_512", "unlock_1024", "overdrive_11", "ui_redesign", "anti_replay")),
    "ad200": ("unlock_512", "unlock_1024"),
    "ad200a": ("unlock_1024",),
}


ZOOM_STOPS = (0, 24, 28, 35, 50, 70, 80, 105, 135, 200)
ZOOM_INDEXED = (DUAL - {"ad360iic", "ad360iin"}) | {"ad100", "ad100proii", "luxmaster"}


def zoom_target(did: str, mm: int) -> int | None:
    """Return the B2 target byte written by the radio handler, not motor position."""
    if type(mm) is not int or not 0 <= mm <= 255:
        raise ValueError("Invalid zoom byte")
    if did in RELAY:
        if did in {"x1rs", "x1rs_g1", "xrs"}:
            # Hot-shoe zoom codes. Several focal lengths can share a code.
            return next(value for end, value in (
                (20, 38), (24, 42), (28, 46), (35, 55), (50, 62),
                (70, 66), (80, 72), (135, 78), (255, 88),
            ) if mm <= end)
        return mm
    if did not in ZOOM_INDEXED:
        return None
    if did in {"ad100", "ad100proii", "luxmaster"}:
        return sum(mm >= stop for stop in (35, 50, 70, 85))
    index = sum(mm >= stop for stop in ZOOM_STOPS[1:])
    if did in COMPACT | V480:
        return max(1, min(7, index))
    if did in V860_III:
        return max(1, index)
    if did in AVR or did == "v860iin_g3":
        return index
    return max(2, min(7, index))


# BC is in tenths of a stop. These receivers first convert it to a third
# of a stop, even when the internal storage uses six or eight ticks per stop.
RX_THIRDS = AVR | COMPACT | _ids(
    "ad200_v1 ad600 ad600m ad600bm_g3 v860iin_g3 x1rc xr x1rc_g1 x1rn_g1 x1rs_g1"
)
RX_FORWARD_OD = _ids("x1rn x1rs xrs")


def manual_receiver(did: str, normalized: dict) -> tuple[int, bool]:
    """Return the BC ceiling and FE availability of this built receiver.

    The controller's LOW/OD switches never participate in the RX decision.
    A relay accepting FE says nothing about a downstream flash's capabilities.
    """
    if did not in LAMPS | RELAY:
        raise ValueError("No receiver on this device")
    if did == "ad100proii":
        limit = {"256": 80, "512": 90, "1024": 100}[normalized.get("min_power", "1024")]
    elif normalized.get("unlock_8192"):
        limit = 130
    elif normalized.get("unlock_1024") or did in IT32 | V100 | (RELAY - G1_RELAY):
        limit = 100
    elif normalized.get("unlock_512") or did in NATIVE_512:
        limit = 90
    elif did in IT30 | AVR | COMPACT | {"it32_wz", "ad200_v1", "v860iin_g3"}:
        limit = 70
    else:
        limit = 80
    od = bool(normalized.get("overdrive_11")) and normalized.get("overdrive_level") != "off"
    return limit, od or did in RX_FORWARD_OD


def panel_base_options(did: str, options: dict) -> dict:
    """The low-range base needs shared hooks. The panel still records the original choices."""
    if did not in LOW_BASE_FIELDS or not options.get("unlock_8192"):
        return options
    base = {**options, **dict.fromkeys(LOW_BASE_FIELDS[did], True)}
    if did == "ad100" and options.get("overdrive_level") != "1.3":
        base["overdrive_level"] = "1.1"
    return base


# When UI or radio options are absent the default DEVICE.usage text can
# describe a control that was not compiled. These routes remain available.
KEY_ROUTES = {
    **dict.fromkeys(X3, "长按拨轮或 M/C 键约 1.5 秒"),
    **dict.fromkeys(X3_PRO, "长按侧键约 1.5 秒"),
    **dict.fromkeys(IT30 | IT32 | {"it32_wz"}, "设置中的 KEY 磁贴"),
    **dict.fromkeys(V100 | V480, "设置中的无线密钥"),
    **dict.fromkeys(COMPACT, "C.Fn 中的 Cd 项"),
    **dict.fromkeys(G1_RELAY, "同时按 CH 和 GR"),
    **dict.fromkeys(RELAY - G1_RELAY - {"xr", "xrs"}, "按住 CH 开机"),
    **dict.fromkeys({"xr", "xrs"}, "菜单中的 KEY 项"),
    **dict.fromkeys(PRO_II | {"ad600bmii"}, "设置第 16 行 KEY"),
    **dict.fromkeys({"ad200a", "ad200_v1"}, "C.Fn 的 F8 项"),
    **dict.fromkeys({"ad200", "ad300"}, "C.Fn 的 F9 项"),
    "tt350p": "长按 SYNC 进入 C.Fn 的 Ey 项",
    "luxmaster": "设置第 3 页 KEY",
    "x1tc": "C.Fn-11", "x1tn": "C.Fn-12", "x1ts": "C.Fn-12", "x1tf": "C.Fn-13", "x1to": "C.Fn-11",
}
MODE_LINK_ROUTES = {
    **dict.fromkeys(X3, "KEY 页底部 Mode Link"),
    **dict.fromkeys(X3_PRO, "STEP 页 / LINK"),
    **dict.fromkeys(X2T | XPRO_II, "C.Fn / MODE LINK"),
    **dict.fromkeys(XPRO | DOT | AVR | {"v860iin_g3"}, "C.Fn / LINK"),
    **dict.fromkeys(COMPACT | {"x1tf", "x1to"}, "C.Fn / Ln"),
    **dict.fromkeys(NUMERIC_X1T, "Fn 电量监视下一项"),
    **dict.fromkeys(IT30 | V100 | V480, "设置 / Mode Link"),
    **dict.fromkeys(X5, "TTL 页 / TX Link"),
}

ALARM_INDICATORS = (PRO_II | DOT | AVR | V480 | V100 | IT30 |
                    _ids("it32 it32r it32_wz luxmaster ad100 ad600bmii ad600 ad600m"))


def id_switch(did: str, options: dict) -> bool:
    mode = ID_SWITCH.get(did)
    return bool(mode and options.get(mode[0]) == mode[1])


def radio_profile(info: dict, caps: dict, opt: dict) -> dict:
    """Expose only reviewed paths. Usage describes hardware, not live state."""
    if not caps["registered"]:
        return {}
    did = info["id"]
    controls = caps["controls"]
    usage = info.get("usage") or {}
    adapter, path = PREFERENCE.get(did, (None, None))
    legacy = id_switch(did, opt)
    if did in X3_PRO and opt.get("touch_ui", True):
        path = f"设置 / {TX_LABEL}"
    key = controls["A12"]["state"] in ("built_in", "enabled")
    selectable = controls.get("A13", {}).get("state") == "enabled"
    modes = ["ordinary", "paired"] if key else ["ordinary"]
    if selectable:
        modes.append("full")
    entry = usage.get("toggle") if key else None
    indicator = usage.get("indicator") if key else None
    if key and did in X3_PRO and opt.get("touch_ui", True) and not selectable:
        entry = "在独立 KEY Mode 页用触摸或旋钮切换普通无线和配对模式"
    elif key and (opt.get("touch_ui") is False or opt.get("anti_replay") is False):
        entry = KEY_ROUTES.get(did, "C.Fn 中的 KEY 项") + "切换普通无线和配对模式"
        indicator = None
    if opt.get("badge") is False or (opt.get("ui_redesign") is False
                                     and not any(opt.get(k) for k in UI_OVERRIDES.get(did, ()))):
        indicator = None
    roles = (["TX"] if did in TRIGGERS else
             ["ONCAM", "OPT_TX", "OPT_RX", "TX", "RX"] if did in DUAL else
             ["ONCAM", "RX"] if did == "luxmaster" else ["RX"])
    if legacy:
        entry += "。独立 KEY 关闭且无线 ID 99 时兼容旧设备双发，开启 KEY 或抗重放时仅发送配对帧"
    sender = key and "TX" in roles
    link_entry = MODE_LINK_ROUTES[did] if sender else None
    if sender and did in X3 and opt.get("touch_ui") is False:
        link_entry = "分组设置 / Link"
    return {
        "roles": roles,
        "pairing": "id99" if legacy else "key" if key else "unavailable",
        # The dedicated Pro page retains the factory PA6 power action.
        "long_press": key and (did in X3 or
                                               did in X3_PRO and opt.get("touch_ui") is False),
        "key_beep": did in X3 | X3_PRO,
        "mode_link_tx": sender, "mode_link_entry": link_entry,
        "mode_link_rx": key and "RX" in roles,
        "touch_key": key and did in TOUCH and opt.get("touch_ui", True),
        "ar": "full", "ar_selectable": selectable, "ar_limit": "",
        "tx_slot": controls.get("B02", {}).get("state") == "enabled",
        "preference_adapter": adapter, "preference_path": path,
        "panel": caps["panel"], "touch_hardware": caps["touch"],
        "touch_switch": controls.get("C13", {}).get("state"),
        "modes": modes, "entry": entry, "indicator": indicator,
        "alarm": "ATK" if selectable and did in ALARM_INDICATORS and indicator else None,
        "persistence": usage.get("persistence"),
        "impact": "无线 ID 99 同时用作旧版模式开关。" if legacy else usage.get("side_effect"),
        "resources": [{"resource": name, "use": use, "detail": detail}
                      for targets, name, use, detail in RESOURCE_USE if did in targets],
    }


def _codec_dependencies(did: str, role: str) -> tuple[str, ...]:
    if did in (_TX_SWITCH if role == "tx" else _RX_SWITCH):
        return ("native_ttl",)
    return ()


def ttl_controls(did: str) -> dict[str, tuple[str, ...]]:
    """Layout choices do not remove native TTL access when its codec is present."""
    controls = {}
    if did in TX:
        controls["tx"] = _codec_dependencies(did, "tx")
    if did in RX:
        controls["rx"] = _codec_dependencies(did, "rx")
    return controls


def ttl_help(did: str, declared: set[str]) -> tuple[str, str]:
    controls = {k for k, deps in ttl_controls(did).items() if declared.issuperset(deps)}
    tx = rx = ""
    if "tx" in controls:
        if did in V100:
            tx = "在设置中选择，无需开启 Gr 选组。"
        elif did == "it32_wz":
            tx = "生成时开启「TTL 收发」，在 TTL / POWER 页分别设置发射和接收。未编入时两项置灰。"
        elif did in IT32:
            tx = "在内置双列协议页分别设置收发偏好。"
        elif did in IT30:
            tx = "编入「TTL 发射」后可在 MENU 设置切换，无需开启 Gr 滑动选组。"
        elif did in COMPACT:
            tx = "生成时开启「TTL 收发」后，在 C.Fn → tL 选 St（原版协议）或 L1（增强协议）；rL 单独设置接收。"
        elif did in XPRO_II:
            tx = f"生成时开启「TTL 发射」后，{XPRO2_TTL_PATH}，按 SET 编辑，选 STD（原版协议）或 LIN（增强协议）。"
        elif did in XPRO | X2T | DOT:
            tx = "生成时开启「TTL 发射」后，在 C.Fn → TTL TX 选 STD（原版协议）或 LIN（增强协议）。"
        elif did in X1T | AVR | {"v860iin_g3"}:
            tx = "机内可直接选择发射协议。"
        else:
            tx = "生成时开启「TTL 发射」后，可在设置中切换发射协议。"
            if did in X3_PRO:
                tx = "生成时开启「TTL 发射」后，可在机内切换。开启增强触摸屏入口时从设置进入；简洁界面从 STEP 页点按 TTL。"
            if did == "x3pros":
                tx += "ID=99 兼容构建也默认编入切换功能，初次使用原版协议。"
        tx += "首次与复位为「原版协议」。" + MIXED
    if "rx" in controls:
        if did in {"xr", "xrs"}:
            rx = "在 KEY 后的 TTL RX 页按 SET 切换 AUTO（增强）或 STD（标准）。"
        elif did in G1_RELAY:
            rx = "同时按 GR + TEST 切换接收协议。切到标准时点亮背光。"
        elif did in RELAY:
            rx = "按住 GR + TEST 开机切换接收协议。切到标准时全屏点亮。"
        elif did in IT30:
            rx = "可在 MENU 设置中单独切换，无需开启 Gr 滑动选组。"
        elif did == "it32_wz":
            rx = "开启「TTL 收发」后可在 TTL / POWER 页独立设置接收。"
        elif did in COMPACT:
            rx = "开启「TTL 收发」后，在 C.Fn → rL 选 A0（增强）或 St（标准）。"
        elif did == "luxmaster":
            rx = "在第 3 页选择 AUT（增强）或 STD（标准）。"
        else:
            rx = "机内可独立设置接收。"
        rx += "首次与复位为「增强」。" + RECEIVE
    return tx, rx


def localize_radio_copy(text: str) -> str:
    """Translate user-facing prose, leaving identifiers and raw device routes alone."""
    patterns = (
        (r"TTL\s*(?:TX(?![A-Za-z0-9_])|发送|发射)", TX_LABEL),
        (r"TTL\s*(?:RX(?![A-Za-z0-9_])|接收)", RX_LABEL),
        (r"TTL\s*(?:Proto(?:col)?(?![A-Za-z0-9_])|协议)", PROTOCOL_LABEL),
        (r"(?:Master|主控)\s*(?:->\s*)?TX(?![A-Za-z0-9_])", "主控发射"),
        (r"(?:Slave|从机|从属)\s*(?:->\s*)?RX(?![A-Za-z0-9_])", "从机接收"),
        (r"(?<![A-Za-z0-9_])TX(?:_ID|\s+ID)(?![A-Za-z0-9_])", "机位编号"),
        (r"(?<![A-Za-z0-9_])TX\s*/\s*RX(?![A-Za-z0-9_])", "收发"),
        (r"(?<![A-Za-z0-9_])TX(?![A-Za-z0-9_])", "发射"),
        (r"(?<![A-Za-z0-9_])RX(?![A-Za-z0-9_])", "接收"),
    )
    for pattern, label in patterns:
        text = re.sub(pattern, label, text, flags=re.IGNORECASE)
    return text


def localize_ttl_instructions(did: str, text: str) -> str:
    """Translate the explanation while marking the actual printed C.Fn path."""
    if did in XPRO_II:
        path = "KEY → TTL TX"
    elif did in XPRO | X2T | DOT:
        path = "C.Fn → TTL TX"
    else:
        return localize_radio_copy(text)
    parts = re.split(rf"({re.escape(path)})(?:（机身字样）)?", text)
    return "".join(part + "（机身字样）" if i % 2 else localize_radio_copy(part)
                   for i, part in enumerate(parts))


def describe(info: dict, *, reviewed: bool = True) -> dict:
    """Normalize old content spellings without changing DEVICE or its choices."""
    did = info["id"]
    kind = info.get("kind") or info.get("role") or "unknown"
    opts = [dict(o) for o in info.get("options", ()) if isinstance(o, dict) and o.get("id")]
    tx, rx = ttl_help(did if reviewed else "", {o["id"] for o in opts})

    def display(value):
        if not isinstance(value, str):
            return value
        # These historical bilingual titles described the transmit menu.
        value = re.sub(r"TTL\s*协议\s*/\s*TTL\s+Proto(?:col)?\b", TX_LABEL, value)
        value = re.sub(r"TTL\s*(?:协议|Proto(?:col)?\b)", PROTOCOL_LABEL, value)
        # These panels print fixed ASCII menu names. In instructions, keep
        # the exact name players need to find on the device; Studio option
        # headings below are always localized separately.
        tx_pattern = r"TTL\s*(?:发送|发射)" if did in XPRO | XPRO_II | X2T | DOT else r"TTL\s*(?:发送|发射|TX\b)"
        rx_pattern = r"TTL\s*接收" if did in DOT | {"ad100proii"} else r"TTL\s*(?:接收|RX\b)"
        for legacy, localized in ((tx_pattern, TX_LABEL), (rx_pattern, RX_LABEL)):
            value = re.sub(legacy, localized, value)
            value = re.sub(rf"{localized}\s*/\s*{localized}", localized, value)
        for code, title in (("TX", "发射"), ("RX", "接收")):
            value = re.sub(rf"(无线|光控)\s+{code}(?![a-zA-Z0-9_])(?:\s*{title})?",
                           rf"\1{title}", value)
        value = re.sub(r"接收引闪\s+RX(?![a-zA-Z0-9_])", "接收引闪", value)
        # Translate explanatory radio roles, but keep literal hardware menu
        # names (TTL TX, TX Link, tL/rL) for locating the physical controls.
        for role, localized in (
            (r"(?:Master|主控)\s+TX\b", "主控发射"),
            (r"(?:Slave|从机|从属)\s+RX\b", "从机接收"),
            (r"接收\s+RX\b", "接收"),
            # Expand pairs before matching a prefixed single direction.
            (r"\bTX\s*/\s*RX\b", "收发"),
            (r"\bRX\s*/\s*TX\b", "接收 / 发射"),
            (r"2\.4G\s+TX\b", "2.4G 发射"),
            (r"2\.4G\s+RX\b", "2.4G 接收"),
            (r"\bTX\s+与\s+RX\b", "发射与接收"),
            (r"\bRX(?=\s+解锁)", "接收端"),
            (r"(?:4\s+机位\s+)?\bTX_ID\s+0\.\.3(?!\d)", "机位编号 0–3"),
        ):
            value = re.sub(role, localized, value)
        return value.replace("和独立 TTL 收发选择", "、TTL 发射和 TTL 接收" if tx else "和 TTL 接收")

    for opt in opts:
        key = opt["id"]
        description = display(opt.get("description") or opt.get("desc") or opt.get("help") or "")
        if isinstance(opt.get("label"), str):
            opt["label"] = display(opt["label"])
        if key == "tx_id":
            opt["label"] = OPTIONS[key][1]
            description = re.sub(r"\s*\bTX_ID\b\s*", "机位编号", description)
            if opt.get("choices"):
                opt["choices"] = [
                    dict(choice, label=re.sub(r"^TX(?:_ID)?\s+(?=\d)", "编号 ", choice["label"]))
                    if isinstance(choice, dict) and isinstance(choice.get("label"), str) else choice
                    for choice in opt["choices"]
                ]
        if key == "native_ttl":
            if tx and did in _RX_SWITCH:
                opt["label"] = SHARED_TTL_LABEL
            else:
                opt["label"] = TX_LABEL if tx else BUILD_LABEL
            description = tx or BUILD_HELP
        opt["description"] = description
        if "desc" in opt:
            opt["desc"] = description
    row = dict(info, options=opts, kind=kind, role=kind)
    if not reviewed:
        row.pop("usage", None)
        row.pop("notes", None)
        return row
    if "notes" in info:
        row["notes"] = display(info["notes"])
    if isinstance(info.get("usage"), dict):
        row["usage"] = {k: display(v) for k, v in info["usage"].items()}
    return row


def simulator_controls(did: str, caps: dict) -> dict[str, bool]:
    """Local modeling controls do not imply a remote controller."""
    return {"has_bluetooth": caps["bluetooth_control"], "is_touch": caps["touch"],
            "supports_1024": caps["manual_1024"],
            "supports_led_ctrl": caps["modeling_control"] or (caps["registered"] and did in MODELING_CCT)}


def capabilities(did: str, options: dict | None = None, *, lighting=()) -> dict:
    """Resolve menu availability from the selected build, separate from radio roles."""
    opt = options or {}
    features = {}
    menus = {}

    def add(code, label, deps=()):
        missing = [key for key in deps if opt.get(key) is not True]
        entry = {"label": label, "requires": list(deps), "missing": missing}
        features[code] = entry
        entry["state"] = "disabled" if missing else "enabled" if deps else "built_in"
        return not missing

    tx_deps = _codec_dependencies(did, "tx")
    if id_switch(did, opt):
        tx_deps = ID99_TTL
    tx = did in TX and add("A01", "线性发射", tx_deps)
    rx = did in RX and add("A02", "线性接收", _codec_dependencies(did, "rx"))
    for role, deps in ttl_controls(did).items():
        code, label = ("A03", TX_LABEL) if role == "tx" else ("A04", RX_LABEL)
        if role == "tx" and id_switch(did, opt):
            deps = ID99_TTL
        menus[role] = {"requires": list(deps), "enabled": add(code, label, deps)}
    if did in ALL:
        add("A12", "KEY ON/OFF", ("key_menu14",) if did == "ad100proii" else ())
        if "anti_replay" in opt:
            deps = ("anti_replay", "key_menu14") if did == "ad100proii" else ("anti_replay",)
            add("A13", "抗重放", deps)

    if did in SHOOT:
        add("B01", "单拍和群拍")
    if did in TX and "tx_id" in opt:
        add("B02", "机位编号", ("anti_replay",))
    center = did in CENTER_INPUT and add("B07", "热靴单触点")
    if did in TX:
        add("B13", "外灯 TTL 分组")

    if did in TCM_HEAD | TCM_GROUP | TCM_BANK:
        add("A14", "TTL 转手动")
    group_tcm = False
    if did in TCM_GROUP | TCM_BANK:
        deps = ("tx_gr_scroll",) if did in TCM_GR else ()
        group_tcm = add("A05", "逐组记录，长按整组转换" if did in TCM_BANK else "逐组 TCM", deps)
    tcm = {
        "local": did in TCM_HEAD,
        "groups": "bank" if did in TCM_BANK else "individual" if group_tcm else None,
    }
    echo = did in FEC_ECHO and add("B14", "E6 补偿回显", _codec_dependencies(did, "rx"))

    if did in X5:
        add("B12", "X5 联动")
    if did in OPTICAL_SKIP:
        add("B08", "屏蔽光控")
    if did in MENU_ZOOM or did in IT32:
        add("B09", "设置页单组变焦")
        groups = HEAD_ROWS[did]
        action = ("按组轮流使用快门中的焦距位置，清除后恢复自动"
                  if did == "it32_wz" else "单次发出 B2，不改相机焦距")
        features["B09"]["limitation"] = f"无线主控 A–{groups[-1]}，{action}。仅核对目标值。"

    capacity = SLOTS.get(did)
    presets = None
    if capacity and add("B06", "手动分组预设" if did in MANUAL_BANKS else "布光预设",
                        SLOT_DEPS.get(did, ())):
        presets = capacity
        if did in MANUAL_BANKS:
            features["B06"]["limitation"] = (
                f"仅无线主控的手动与关闭组，范围 A–{MANUAL_BANKS[did][-1]}"
                + ("，须关闭本灯并使用独立分组" if did in AVR and did.endswith("c") else "")
                + ("，本灯与 A 组共用一行，须先关闭本灯" if did in COMPACT and did.endswith("c") else "")
            )
        elif did in MIXED_BANKS:
            groups = "A–F、0–9" if did in NUMERIC_X1T | DOT_SURVEY else f"A–{MIXED_BANKS[did][-1]}"
            if did in DOT_SURVEY:
                controls = "在 C.Fn 用 BANK 选槽、KEEP 保存、LOAD 读取。须在相同组数下读取，仅 A–E 支持 TTL。"
            elif did in NUMERIC_X1T:
                controls = "在 C.Fn 扫描前的三页选槽、保存与读取。不含多重闪光与超频。"
            elif did in X1T:
                controls = "在 C.Fn 的 bA 选槽，bS 保存，bL 读取。不含多重闪光与超频。"
            else:
                controls = "长按组详情模式栏进入，选槽后长按保存或轻触读取。"
            features["B06"]["limitation"] = (
                f"无线主控 {groups}，保存手动功率、TTL 补偿与关闭状态。" + controls
            )

    # These controls address the flash head. They never require led_mgr.
    modeling = False
    if did in MODELING_REMOTE:
        deps = ("tx_gr_scroll",) if did in IT30 | V100 else ()
        modeling = add("C02", "造型灯亮度遥控", deps)
        add("C03", "造型灯色温遥控", deps)
    if did in HEAD_EDITOR:
        add("C02", "设置页单组亮度")
        add("C03", "设置页单组色温")
        features["C02"]["limitation"] = "确认后发送常亮模式与亮度请求。需接收端支持。"
        features["C03"]["limitation"] = "确认后发送 D8 色温请求。需接收端支持。"
    if "led_flash_mode" in opt and did in LAMPS:
        add("C01", OPTIONS["led_flash_mode"][1], ("led_flash_mode",))
        if did in DOT:
            features["C01"]["limitation"] = "C.Fn / PULS。先关闭 INTER 并打开本灯，重启后须重新选择。"
        elif did in X5:
            features["C01"]["limitation"] = "TTL / LED / FL。先关闭 INTER 并打开本灯，重启后须重新选择。"
        elif did == "ad100proii":
            features["C01"]["limitation"] = "先关闭 INTER，在造型灯页关灯后立即再开。再次关灯或重启退出。"
        elif did == "p2400":
            features["C01"]["limitation"] = "先关闭 INTER，A、B 两路分别用造型灯键关灯后立即再开。再次关灯或重启退出。"
        elif did in STUDIO_KEY:
            prompt = "先关闭 INTER。" if did in {"ad400", "ad600", "ad600m", "ad600pro", "ad1200", "ad600bm_g3"} else ""
            features["C01"]["limitation"] = prompt + "本机造型灯键关灯后立即再开，按到关闭或重启后退出。"
    if "led_mgr" in opt and did in MODELING_REMOTE | HEAD_EDITOR:
        add("C06", OPTIONS["led_mgr"][1], ("led_mgr",))
        if did in HEAD_EDITOR:
            groups = "A–F" if did in HEAD_ROWS else "A–F 与 0–9"
            features["C06"]["limitation"] = f"独立灯具页可选 {groups}，单次编辑开关、亮度或色温。"
        if "dual" in lighting:
            add("C07", "双模式调色", ("led_mgr",))
        if "program" in lighting:
            add("C08", "机内灯光编程", ("led_mgr",))
            if did in LAMP_STEPS:
                features["C08"]["limitation"] = "连续 1–4 步，每步选一组的开关、亮度或色温。重启清空。"
    if did in USB_TRIGGER and "usb_trigger" in opt:
        add("C09", "USB 引闪", ("usb_trigger",))
        if did in USB_OPTIONAL:
            features["C09"]["limitation"] = "构建时选用。已模拟运行期 HID。"
    if did in X3_PRO:
        add("C10", "蓝牙直连")
    elif did in BUTTON_MODULE:
        add("C10", "蓝牙模块控制")
        features["C10"]["limitation"] = (
            "LumaSync 独立常亮灯 L1–L4。在 LUMASYNC 开启并绑定，"
            "拨轮调亮度 0%–100%、CCT 或 RGB。已离线回放主控串口，不含蓝牙转发。"
        )
    if did in X3 | X3_PRO and "devinfo_batt" in opt:
        add("C11", "信息页电量", ("devinfo_batt",))
    elif did in BATTERY_BARS:
        add("C11", "设置页电量")
        features["C11"]["limitation"] = "显示当前电量格数 0–4，无百分比估算"
    elif did in X1T:
        add("C11", "电池采样与低电提示")
        features["C11"]["limitation"] = "在 Fn 最后一页按 SET 查看四位滤波读数。保留低电提醒，无格数、电压或百分比估算。"
    if did in CHANNEL_SCAN:
        add("C12", "频道扫描")
        if did in SHORT_SURVEY:
            features["C12"]["limitation"] = "仅推荐，32 个频道各采样四轮，扫描后保留手选频道"
    if "touch_ui" in opt and did in TOUCH:
        add("C13", OPTIONS["touch_ui"][1], ("touch_ui",))

    # An absent evidence record does not imply a measured zero capacity.
    unverified = {}
    if did in TX and capacity is None:
        unverified["B06"] = "本版预设容量待核实"
    if did in LAMP_QUIET:
        unverified["C01"] = "本组功率可调，所测无线灯控指令无响应。未确认本机造型灯输出。"
    if did in LAMP_STATE_ONLY:
        unverified["C01"] = "可保存灯控请求，未确认本机造型灯输出。"
    if did in TRIGGERS - BLUETOOTH:
        unverified["C10"] = "未找到模块直连入口。USB、热靴和无线引闪另计。"
    if did in TX and did not in MODELING_REMOTE | HEAD_EDITOR:
        unverified["C02"] = "未确认亮度遥控入口"
        unverified["C03"] = "未确认色温遥控入口"

    return {
        "registered": did in ALL,
        "manual_outputs": list(MANUAL_OUTPUTS.get(did, {}).get("channels", ())),
        "shared_budget_ws": MANUAL_OUTPUTS.get(did, {}).get("shared_budget_ws"),
        "transmitter": did in TX, "receiver": did in RX | MANUAL, "relay": did in RELAY,
        "ttl_tx": did in TX, "ttl_rx": did in RX, "ttl_menu": menus,
        "linear_tx": tx, "linear_rx": rx, "controls": features, "unverified": unverified,
        "shoot_modes": list(shoot_modes(did)), "tcm": tcm, "fec_echo": "E6" if echo else None,
        "center_input": CENTER_INPUT.get(did) if center else None,
        "shoot": SHOOT.get(did), "panel": PANEL.get(did, "dot_matrix_flash") if did in ALL else None,
        "touch": did in TOUCH, "usb_trigger": did in USB_TRIGGER and opt.get("usb_trigger") is True,
        "bluetooth_control": did in BLUETOOTH, "channel_scan": did in CHANNEL_SCAN,
        "modeling_control": modeling,
        "modeling_brightness": modeling or did in HEAD_EDITOR,
        "modeling_cct": modeling or did in HEAD_EDITOR,
        "standalone_lights": "C06" in features and opt["led_mgr"] is True,
        "manual_1024": did in LOW_M, "manual_hss_driver": did in HSS_M,
        "preset_capacity": capacity, "presets": presets,
        "preset_slots": list(range(1, (presets or 0) + 1)),
        "optical_skip": did in OPTICAL_SKIP,
    }
