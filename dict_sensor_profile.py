"""
:module     dict_sensor_profile.py
:Date       2026/4/20
:Summary    Dictionary for SSV60x40, 80x64 Profile
:概要       センサータイプ毎の固有値の管理用辞書。
"""
DICT_SENSOR_PROFILE = {
    "60x40": {
        "WIDTH": 60,
        "HEIGHT": 40,
        "PIX_CNT_MAX": 60 * 40,
        "CMD_KEY": "READCMD_FRAME",
        "WINDOW_NAME": "SSV 60x40 Heatmap"
    },
    "80x64": {
        "WIDTH": 80,
        "HEIGHT": 64,
        "PIX_CNT_MAX": 80 * 64,
        "CMD_KEY": "READCMD_FRAME",
        "WINDOW_NAME": "SSV 80x64 Heatmap"
    }
}