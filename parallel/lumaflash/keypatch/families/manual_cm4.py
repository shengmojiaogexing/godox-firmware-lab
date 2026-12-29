"""Emit the BC range check before an M4 receiver publishes its first power byte."""


import struct


# The adjacent leaf reads the Multi array. A shared instruction signature
# alone cannot distinguish it from the seven normal-sync M entry points.
RX_LOOKUP = {
    "it30proc": 0x080110D0,
    "it30prof": 0x08011450,
    "it30prol": 0x08010DB4,
    "it30pron": 0x08010AF8,
    "it30proo": 0x08010E84,
    "it30pros": 0x08010E7C,
    "it32_wz": 0x08018DF0,
}
_RX_CODE = bytes.fromhex(
    "0b490a480b4a0978405cc0f15000c1b209481170007800eb001202eb8010074a02eb400030f811007047"
)


def receiver_site(spec, base, payload):
    if spec.device_id not in RX_LOOKUP:
        return None
    addr = RX_LOOKUP[spec.device_id]
    if payload is not None:
        offset = addr - base
        if (payload[offset:offset + len(_RX_CODE)] != _RX_CODE
                or struct.unpack_from("<II", payload, offset + 44)
                != (spec.ext.mpwr_ram, spec.ext.rx_grp_ram)):
            raise ValueError("Unexpected manual receiver selector")
    return addr + 10


def receiver_drive(a, site, extended, symbols):
    """r0 is the selected BC byte, r2 the legacy 81-row index mirror.

    The existing low table is indexed by the low byte of 80 minus the
    attenuation. Pass it only to the M lookup, never to an 81-row bank.
    """
    a.label("rx_m_index")
    ordinary(a, 100 if extended else 70, "rx_m", reg=0)
    a.cmp_i(0, 255)
    a.bcc16("ne", "rx_power")
    a.movs(0, 0)
    a.strb_i(0, 2, 0)
    a.bx_lr()
    a.label("rx_power")
    if extended:
        a.cmp_i(0, 80)
        a.bcc16("ls", "rx_native_bank")
        a.rsb_i(1, 0, 80)
        a.movs(0, 0)
        a.strb_i(0, 2, 0)
        a.b(symbols["mp_core"])
    a.label("rx_native_bank")
    a.rsb_i(0, 0, 80)
    a.b(site + 4)


def ordinary(a, limit, name, reg=2):
    """FE has already gone through the head's OD policy."""
    if not 0 <= limit <= 130:
        raise ValueError("invalid manual floor")
    a.cmp_i(reg, 130)
    a.bcc16("ls", name + "_valid")
    a.movs(reg, 255)
    if limit < 130:
        a.b16(name + "_ready")
    a.label(name + "_valid")
    if limit < 130:
        a.cmp_i(reg, limit)
        a.bcc16("ls", name + "_ready")
        a.movs(reg, limit)
    a.label(name + "_ready")


def full(a, name):
    """If OD is unavailable, FE designates ordinary full power."""
    a.cmp_i(2, 254)
    a.bcc16("ne", name + "_plain")
    a.movs(2, 0)
    a.label(name + "_plain")
