"""Native, filtered 0–4 LCD readings. Each offset is relative to board RAM."""

LEVEL = {
    "x2tc": 0xC0,
    "x2tc_v1": 0x1C4,
    "x2tc_z01": 0xA0,
    "x2tf": 0x1C1,
    "x2tn": 0x1C4,
    "x2tn_z01": 0xA8,
    "x2to": 0x1BC,
    "x2tp": 0x1BC,
    "x2ts": 0xA0,
    "x2ts_v1": 0x1BC,
    "xpro2c": 0x1E5,
    "xpro2f": 0x1E6,
    "xpro2l": 0x1ED,
    "xpro2n": 0x1E5,
    "xpro2o": 0x1E6,
    "xpro2s": 0x1E5,
    "xproc": 0x63,
    "xprof": 0x5A,
    "xpron": 0x52,
    "xproo": 0x52,
    "xprop": 0x156,
    "xpros": 0x54,
}


def thresholds(did):
    """Steady ADC inputs at which the next LCD bar is lit."""
    if did not in LEVEL:
        raise ValueError("当前机型没有分档电量显示")
    if did == "x2tc":
        return 804, 848, 880, 928
    if did in ("x2tc_z01", "x2ts"):
        return 1072, 1168, 1204, 1312
    if did == "x2tn_z01":
        return 1536, 1632, 1668, 1768
    if did == "xprop":
        return 1500, 1592, 1656, 1748
    if did.startswith("xpro") and not did.startswith("xpro2"):
        return 1584, 1676, 1740, 1832
    return 1464, 1548, 1608, 1692
