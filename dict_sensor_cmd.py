"""
:module     dict_sensor_cmd.py
:Date       2026/4/10
:Summary    Dictionary for SSV60x40, 80x64 Read/Write Commands and data sizes
:概要       SSV60x40, 80x64のRead/Writeコマンドと送受信バイト数を管理する辞書。
"""
DICT_READCMD = {
    "READCMD_STATUS": {
        "cmd": (0x00, 0x01),
        "rx_size": 2,
    },
    "READCMD_FRAME": {
        "cmd": (0x00, 0x02),
        "rx_size": "",
    },
    "READCMD_FRAME_6040": { # for simple usecase
        "cmd": (0x00, 0x02),
        "rx_size": 2*60*40,
    },
    "READCMD_FRAME_8064": { # for simple usecase
        "cmd": (0x00, 0x02),
        "rx_size": 2*80*64,
    },
    "READCMD_TAMB": {
        "cmd": (0x00, 0x03),
        "rx_size": 2,
    },
    "READCMD_TMAX": {
        "cmd": (0x00, 0x04),
        "rx_size": 4,
    },
    "READCMD_TMIN": {
        "cmd": (0x00, 0x05),
        "rx_size": 4,
    },
    "READCMD_EMI": {
        "cmd": (0x00, 0x0A),
        "rx_size": 2,
    },
    "READCMD_RELAY_TH": {
        "cmd": (0x00, 0x0D),
        "rx_size": 4,
    },
    "READCMD_ANA_OUT": {
        "cmd": (0x00, 0x0E),
        "rx_size": 2,
    },
    "READCMD_VER": {
        "cmd": (0x00, 0xD1),
        "rx_size": 2,
    },
    "READCMD_ID": {
        "cmd": (0x00, 0xD2),
        "rx_size": 4,
    },
    "READCMD_TYPE": {
        "cmd": (0x00, 0xD3),
        "rx_size": 4,
    },
}

DICT_WRITECMD = {
    "WRITECMD_CONFIG": {
        "cmd": (0x00, 0xF1),
        "tx_size": 2,   # Not used. Can be used to validate the length of w_data.
    },
    "WRITECMD_START_PIXEL": {
        "cmd": (0x00, 0xF2),
        "tx_size": 2,   # Not used. Can be used to validate the length of w_data.
    },
    "WRITECMD_EMI": {
        "cmd": (0x00, 0xFA),
        "tx_size": 2,   # Not used. Can be used to validate the length of w_data.
    },
    "WRITECMD_RELAY_TH": {
        "cmd": (0x00, 0xFD),
        "tx_size": 4,   # Not used. Can be used to validate the length of w_data.
    },
    "WRITECMD_ANA_OUT": {
        "cmd": (0x00, 0xFE),
        "tx_size": 2,   # Not used. Can be used to validate the length of w_data.
    },
}


