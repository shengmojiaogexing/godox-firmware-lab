"""Version-scoped engineering evidence, independent of a particular build.

The migration assessment is a record of the original review. It never enables
a control. Runtime availability comes from the projected version and choices.
"""
from __future__ import annotations

if __package__:
    from . import feature_catalog as c
else:
    import feature_catalog as c


def _assessment(scope, default, *exceptions):
    result = dict.fromkeys(scope, default)
    seen = set()
    for ids, value in exceptions:
        if not ids <= scope or seen.intersection(ids):
            raise ValueError(f"Invalid or overlapping feature declaration: {ids}")
        result.update(dict.fromkeys(ids, value))
        seen.update(ids)
    return result


_TX, _RX, _HEAD = c.TX, c.RX, c.LAMPS
_RADIO = _TX | _HEAD
_LOW = c._ids("ad100 ad200 ad200_v1 ad200a ad200proii_mask")
_GR = c.IT30 | c.V100
_LIST = c.X3 | c.X3_PRO
_CCT = c.PRO_II | {"ad300"}
_CCT_LIMIT = c._ids("ad1200 ad400 ad600bmii ad600pro")
_X5R = {"it32r"}
_CHECK = "待查代码"
_BASE = "沿用"
_COND = "按条件"
_SOFT = "软件覆盖"
_PROOF = "软件证据"
_BOUND = "已知边界"
_TEST = "灯头专项"
_LIMIT = "受限"
_LIGHT_REMOTE = _assessment(_TX, _CHECK, (_GR, _COND), (c.V480, _PROOF), (_LIST, _BASE))

# Each code has an explicit domain. A missing row inside the registry means
# outside that domain. Unreviewed images do not enter the matrix at all.
FEATURES = {
    "A01": ("线性发射", _assessment(_TX, _BASE)),
    "A02": ("线性接收", _assessment(_RX, _BASE)),
    "A03": ("发射选择", _assessment(_TX, _SOFT, (c.IT30, _COND), (c.X1T, _PROOF),
                                (_LIST | c.V100 | c.IT32, _BASE))),
    "A04": ("接收选择", _assessment(_RX, _SOFT, (c.IT30, _COND), (c.RELAY, _PROOF),
                                (c.V100 | c.IT32, _BASE))),
    "A05": ("逐组 TCM", _assessment(_TX, _CHECK, (c.IT30, _COND), (_LIST | c.XPRO_II | c.V100, _PROOF))),
    "A06": ("手动 1/1024", _assessment(_RADIO, _BASE, ({"ad600bm_g3"}, "手动灯专项"))),
    "A07": ("外灯 1/8192", _assessment(_TX, _BOUND, (c.USB_DEFAULT | _GR | c.X3_PRO, _COND), (c.X5, _PROOF))),
    "A08": ("本灯 1/8192", _assessment(_HEAD, _TEST, (_LOW, _COND), (c.IT30 | {"it32_wz"}, _LIMIT))),
    # The original assessment predates the AD100 Pro II RX-to-HSS replay.
    "A09": ("低档手动高速同步", _assessment(_HEAD, _TEST, (c.HSS_M - {"ad100proii"}, _BASE))),
    "A10": ("实验上限", _assessment(_RADIO, _LIMIT, (c.USB_DEFAULT | c.X3_PRO | _LOW, _COND))),
    "A11": ("低档转发", _assessment(c.RELAY, _BASE, (c.G1_RELAY, "接收专项"))),
    "A12": ("KEY 切换", _assessment(c.ALL, _BASE)),
    "A13": ("AR 设置", _assessment(c.ALL, _BASE, (_X5R, _SOFT))),
    "A14": ("TCM 基础", _assessment(_TX, _CHECK, (c.IT30, _COND),
                                 (_LIST | c.XPRO_II | c.V480 | c.V100 | _X5R | {"xpros"}, _BASE))),
    "B01": ("单拍和群拍", _assessment(_TX, _BASE)),
    "B02": ("机位编号", _assessment(_TX, _BASE, (c.DOT | c.AVR | c.V480 | c.V100, _SOFT), (_X5R, _SOFT))),
    "B03": ("16 组地址", _assessment(c.ALL, _BASE, ({"ad600bm_g3"}, "手动灯专项"),
                                ({"ad600bmii", "p2400"}, _PROOF), ({"v860iin_g3"}, _BOUND),
                                ({"x1tf", "x1to"}, _LIMIT))),
    "B04": ("Gr 选组范围", _assessment(_GR | c.USB_DEFAULT, "扩展核对", (c.IT30, _COND), (c.V100, _SOFT))),
    "B05": ("单组同屏", _assessment(_TX, _CHECK, (_GR | c.X3_PRO, _COND), (c.COMPACT | c.X1T, _LIMIT),
                                (c.X3 | c.V480, _SOFT))),
    "B06": ("机内预设", _assessment(_TX, "待核存储", (c.IT30, _COND),
                                  (c.X2T | c.XPRO_II | c.IT32 | c.X3 | c.X3_PRO | c.V100, _BASE))),
    "B07": ("单触点策略", _assessment(_TX, _CHECK, (c.IT30, _COND), (c.XPRO_II | c.X1T, "部分证据"))),
    "B08": ("屏蔽光控", _assessment(_HEAD, _CHECK, (c.OPTICAL_SKIP, _BASE))),
    "B09": ("逐组变焦", _assessment(_TX, _CHECK, (_GR, _COND), (c.X3_PRO | c.IT32, _BASE),
                                (c.X3 | c.V480, _PROOF), (c.X2T | c.XPRO_II, "部分证据"))),
    "B10": ("E 组记忆", _assessment(c.V100, _SOFT, ({"v100c"}, _CHECK))),
    "B11": ("旧组选取", _assessment(_GR | c.X3, _SOFT, (c.X3, "扩展核对"))),
    "B12": ("X5 联动", _assessment(c.X5, _BASE)),
    "B13": ("TTL 外灯限制", _assessment(_TX, "见 TTL 分组", (_GR, _PROOF))),
    "B14": ("补偿回显", _assessment(_TX | c.STUDIO, _CHECK, (c.IT32, _BASE), ({"it32_wz"}, _PROOF))),
    "C01": ("造型灯闪光", _assessment(_HEAD, _TEST, (c.V1_PRO | c.V860_III | {"ad100proii"}, "离线核对"),
                                 (c.V480 | c.V100 | c.PRO_II | {"ad600bmii"}, _BASE))),
    "C02": ("造型灯亮度遥控", _LIGHT_REMOTE),
    "C03": ("造型灯色温遥控", _LIGHT_REMOTE),
    "C04": ("本灯双色温", _assessment(_CCT | _CCT_LIMIT, _BASE, (_CCT_LIMIT, _LIMIT))),
    "C05": ("D8 调色接收", _assessment(_HEAD, _CHECK, (_CCT_LIMIT, _LIMIT), ({"ad200proii_mask"}, _BASE),
                                  (_CCT - {"ad200proii_mask"}, _SOFT))),
    "C06": ("独立常亮灯管理", _assessment(_TX, _CHECK, (c.IT30, _COND), (c.V100, _SOFT),
                                   (c.V480, "构建声明"), (_LIST, _BASE))),
    "C07": ("双模式调色", _assessment(c.MODELING_REMOTE, _BOUND, (c.IT30, _COND), (c.X3_PRO | c.V100, _SOFT),
                                 (c.V480, "构建声明"))),
    "C08": ("机内灯光编程", _assessment(_TX, _CHECK, (c.V480 | _GR, _BOUND), (c.X3, _SOFT), (c.X3_PRO, _BASE))),
    "C09": ("USB 引闪", _assessment(c.TRIGGERS, "待核端口", (c.USB_DEFAULT, _BASE))),
    "C10": ("蓝牙直连", _assessment(c.TRIGGERS, "待核端口", (c.X3_PRO, _BASE))),
    "C11": ("信息页电量", _assessment(c.TRIGGERS, _CHECK, (c.X3, _BASE), (c.X3_PRO, _SOFT))),
    "C12": ("频道扫描", _assessment(c.TRIGGERS, _CHECK, (c.X3, _SOFT), (c.X3_PRO, _BASE))),
    "C13": ("触控构建项", _assessment(c.TOUCH - {"luxmaster"}, _BASE, (_X5R, _BOUND))),
    "C14": ("休眠联动", _assessment(c.X5, _CHECK, ({"it32"}, _BASE), (_X5R, _SOFT))),
}


# Additional evidence outside menu switches. No inference of measured outputs.
FIELDS = {"A06": "manual_1024", "A09": "manual_hss_driver", "B08": "optical_skip",
          "B13": "ttl_profiles", "C09": "usb_trigger", "C10": "bluetooth_control", "C13": "touch"}


def assessments(did: str) -> dict:
    return {code: values.get(did, "不适用") for code, (_, values) in FEATURES.items()} if did in c.ALL else {}
