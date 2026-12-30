"""Revision-specific X3 Pro images that share the same main controller ABI."""

# The republished V1.14 shares the entire U5 application with the early
# release. The F0 image at offset 0x1D4000 has its own length and code.
N_V114_SHOE_START = 0x1D4000
N_V114_REISSUE_SIZE = N_V114_SHOE_START + 21_792
N_V114_REISSUE_SHA = "33b4c23add2be953e98f543a408ea182daea10bbc25ba57acd4964c6f66d0e56"
N_V114_REISSUE_SHOE_SHA = "845d39f4f5d6918063a64f7be6fda34b346cc58f36527f4eb352748128279dfd"


def image_spec(device, image):
    """Choose the layout only. Raw input is checked by the device's full SHA check."""
    if device.SPEC.device_id == "x3pron" and len(image) == N_V114_REISSUE_SIZE:
        return device.CURRENT_SPEC
    return device.SPEC
