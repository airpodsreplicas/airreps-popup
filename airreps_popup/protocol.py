"""Airoha RACE / YFY vendor-channel protocol for the iOS popup flag.

The iOS "popup" is a flag in the earbud firmware (vendor setting id 3). It is
not an app setting, so once written it persists on the earbuds and applies to
every phone, including iPhone. This module only builds and parses the handful
of frames needed to read and write that one flag.

Wire format (all little-endian):

    RACE frame   : 05 5A <len u16> <cmd u16> <payload...>
    length       : 2 + len(payload)          (covers the 2 command bytes)
    vendor cmd   : 0x2100
    read all     : payload 0A                -> 0A <settings...>
    write one    : payload 0F <id> 00 00 <lo> <hi>  -> 0F <id> <status> 00 00

Setting ids are payload-relative; the popup flag is id 3 (0 = popup on,
1 = popup suppressed). Anc/battery ids are documented in PROTOCOL.md.
"""

RACE_HEAD = 0x05
TYPE_REQUEST = 0x5A
TYPE_RESPONSE = 0x5B
TYPE_INDICATION = 0x5D

VENDOR_CMD = 0x2100

SUB_CHECK_DEVICE = 0x09
SUB_GET_SETTINGS = 0x0A
SUB_STATUS = 0x0D
SUB_SET_SETTING = 0x0F

POPUP_SETTING_ID = 3

CHECK_PAYLOAD = bytes([SUB_CHECK_DEVICE, 0x44, 0x45, 0x56, 0x49, 0x43, 0x45])


def build_frame(cmd: int, payload: bytes = b"") -> bytes:
    """Encode one RACE request frame."""
    length = 2 + len(payload)
    return bytes(
        [RACE_HEAD, TYPE_REQUEST, length & 0xFF, (length >> 8) & 0xFF,
         cmd & 0xFF, (cmd >> 8) & 0xFF]
    ) + payload


def check_device_frame() -> bytes:
    """Identify the project; the buds answer with a status stream."""
    return build_frame(VENDOR_CMD, CHECK_PAYLOAD)


def read_settings_frame() -> bytes:
    return build_frame(VENDOR_CMD, bytes([SUB_GET_SETTINGS]))


def set_setting_frame(setting_id: int, value: int) -> bytes:
    return build_frame(
        VENDOR_CMD,
        bytes([SUB_SET_SETTING, setting_id & 0xFF, 0, 0, value & 0xFF, 0]),
    )


def set_popup_frame(suppress: bool) -> bytes:
    """suppress=True turns the popup off; False turns it on."""
    return set_setting_frame(POPUP_SETTING_ID, 1 if suppress else 0)


def _iter_frames(buffer: bytes):
    """Yield complete (cmd, payload) frames found in a raw byte buffer."""
    i, n = 0, len(buffer)
    while i + 6 <= n:
        if buffer[i] != RACE_HEAD or buffer[i + 1] not in (
            TYPE_REQUEST, TYPE_RESPONSE, TYPE_INDICATION
        ):
            i += 1
            continue
        length = buffer[i + 2] | (buffer[i + 3] << 8)
        total = 4 + length
        if length < 2 or i + total > n:
            i += 1
            continue
        cmd = buffer[i + 4] | (buffer[i + 5] << 8)
        yield cmd, buffer[i + 6:i + total]
        i += total


def parse_popup_state(buffer: bytes):
    """Return True/False for popup state from a buffer, or None if absent.

    True  -> popup currently ON  (flag 0)
    False -> popup suppressed    (flag 1)
    """
    for cmd, payload in _iter_frames(buffer):
        if cmd != VENDOR_CMD or not payload:
            continue
        if payload[0] == SUB_GET_SETTINGS and len(payload) > POPUP_SETTING_ID:
            # payload[0] is the sub-command, so setting id N is payload[N].
            value = payload[POPUP_SETTING_ID]
            if value in (0, 1):
                return value == 0
    return None


def parse_set_ack(buffer: bytes):
    """Return the acked setting id from a `0F <id> <status>` reply, else None."""
    for cmd, payload in _iter_frames(buffer):
        if cmd == VENDOR_CMD and len(payload) >= 2 and payload[0] == SUB_SET_SETTING:
            return payload[1]
    return None
