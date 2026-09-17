"""module 'main.py'
:Date       2026/4/10
:Summary    Main module that connects the GUI, 
            SPI communication, sensor data handling, 
            and application control.
:概要       GUI、SPI通信、センサデータ処理、アプリ全体の制御を橋渡しするメインモジュール。
"""

# for Raspberry Pi OS 64bit
import os
os.environ["QT_QPA_PLATFORM"] = "xcb"

# import standard libraries
import csv
import time
import threading
import queue
import tkinter as tk
from tkinter import messagebox
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, DecimalException, InvalidOperation

# import thirdparty libraries
import spidev
import numpy as np
import cv2

# import local modules
from dict_sensor_profile import DICT_SENSOR_PROFILE
import dict_sensor_cmd as dict_cmd
import spi_cmd
import gui

#region Litearal
SPI_BUS = 0
SPI_DEVICE = 0
SPI_MODE = 0b11

SPI_SPEED_MAP = {
    "100 kHz": 100_000,
    "500 kHz": 500_000,
    "1 MHz": 1_000_000,
    "3 MHz": 3_000_000,
    "5 MHz": 5_000_000,
    #"7 MHz": 7_000_000,    # Not guaranteed avobe 5 MHz.
    #"8 MHz": 8_000_000,
    #"9 MHz": 9_000_000,
    #"10 MHz": 10_000_000,
}

# Converts GUI strings to write command values in handle_transfer("WRITECMD").
AVERAGE_MAP = {
    "40 %": 0x00,
    "60 %": 0x01,
    "80 %": 0x02,
    "100 %": 0x03,
}

# Converts GUI strings to write command values in handle_transfer("WRITECMD").
FPS_MAP = {
    "1 FPS": 0x00,
    "2 FPS": 0x01,
    "4 FPS": 0x02,
    "8 FPS": 0x03,
    "16 FPS": 0x04,
}

# Converts received FPS codes to display strings in decode_fps_setting().
FPS_MAP_REVERSE = {
    0x0000: "1 FPS",
    0x0001: "2 FPS",
    0x0002: "4 FPS",
    0x0003: "8 FPS",
    0x0004: "16 FPS",
}

# Converts GUI strings to write command values in handle_transfer("WRITECMD").
RUNNING_MAP = {
    "ON": 0x01,
    "OFF": 0x00,
}

# Converts GUI strings to write command values in handle_transfer("WRITECMD").
RELAY_POLE_MAP = {
    "ON over Threshold": 0x00,
    "ON under Threshold": 0x01,
    "OFF always": 0x02,
}

# Shared application state used across GUI update, frame update, and transfer handling.
# sensor_info_static:      Sensor profile values that rarely change after detection.
# sensor_info_live:        Current sensor setting values that may change during operation.
# frame_runtime:           Runtime state for frame capture and GUI update timing.
# frame_info_calculated:   Calculated values derived from the latest frame data.
app_state = {
    "sensor_info_static": {
        "sensor_type": None,
        "fw_version": None,
        "device_id": None,
        "table_number": None,
    },
    "sensor_info_live": {
        "fps_setting": None,
        "emi": None,
        "max_temp_c": None,     # from sensor
        "min_temp_c": None,     # from sensor
    },
    "frame_runtime": {
        "running": False,
        "frame_count": 0,
        "start_time": None,
        "last_frame_time": None,
        "last_gui_update_time": 0.0,
        "elapsed_time_s": 0.0,
        "t_ambient_c": None,
    },
    "frame_info_calculated": {
        "min_temp_c": None,      # calculated
        "max_temp_c": None,      # calculated
        "mean_temp_c": None,
        "diff_temp_c": None,
        "measured_fps": None,
    },
}

MESURE_AND_PRINT_FPS = False    # When True, prints FPS for every frame. This may slow down the application.
DISPLAY_SCALE = 6   # heatmap window size (60*DISPLAY_SCALE, 40*DISPLAY_SCALE)
FRAME_UPDATE_INTERVAL_MS = 1    # Highest-priority interval for frame updates.
GUI_UPDATE_INTERVAL_SEC = 0.1   # Middle-priority interval for other GUI updates.
CV2_MONITOR_INTERVAL_MS = 200   # Lowest-priority interval for OpenCV window kill monitoring.
#endregion

#region decode/split/type conversion functions
def decode_fps_setting(rx_status):
    """function 'decode_fps_setting'
    :Summary    Decodes the FPS setting from the received status value.
    :概要       受信したステータス値からFPS設定を取り出して文字列に変換する。
    :arg1       rx_status  'list[int]'  status values read from the sensor
    :return     'str'                 FPS setting string such as 1 FPS or 2 FPS
    :exception  None
    :Called by  read_sensor_snapshot()
    """
    fps_code = (rx_status[0] >> 8) & 0x0F
    return FPS_MAP_REVERSE.get(fps_code, "UNKNOWN") # error key, return UNKNOWN

def split_16bit_to_bytes(raw_value):
    """function 'split_16bit_to_bytes'
    :Summary    Splits a 16-bit value into high and low bytes.
    :概要       16ビット値を上位バイトと下位バイトに分割する。
    :arg1       raw_value  'int'  16-bit integer value
    :return     'tuple[int, int]' tuple of high byte and low byte
    :exception  None
    :Called by  read_sensor_snapshot() and handle_transfer()
    """
    high_byte = (raw_value >> 8) & 0xFF
    low_byte = raw_value & 0xFF
    return high_byte, low_byte

def format_bytes_hex(byte_values):
    """function 'format_bytes_hex'
    :Summary    Converts a list of byte values into a hexadecimal text string.
    :概要       1バイト値のリストを16進数の文字列に変換する。
    :arg1       byte_values  'list[int]'  byte values to convert
    :return     'str'                    formatted hexadecimal string
    :exception  None
    :Called by  make_command_log()
    """
    return "(" + ", ".join(f"0x{value:02X}" for value in byte_values) + ")"     # "02X" convert value to two-digit hex 

def format_16bit_hex(values_16bit):
    """function 'format_16bit_hex'
    :Summary    Formats a list of 2-byte values as a hexadecimal string.
    :概要       2バイト値のリストを16進表示文字列に整形する。
    :arg1       values_16bit  'list[int]'  2-byte values to format
    :return     'str'                    formatted hexadecimal string
    :exception  None
    :Called by  make_command_log()
    """
    return "(" + ", ".join(f"0x{value:04X}" for value in values_16bit) + ")"     # "04X" convert value to four-digit hex 

def format_16bit_dec(values_16bit):
    """function 'format_16bit_dec'
    :Summary    Formats a list of 2-byte values as a decimal string.
    :概要       2バイト値のリストを10進表示文字列に整形する。
    :arg1       values_16bit  'list[int]'  2-byte values to format
    :return     'str'                    formatted decimal string
    :exception  None
    :Called by  make_command_log()
    """
    return "(" + ", ".join(str(value) for value in values_16bit) + ")"

def format_tx_16bit_dec(byte_values):
    """function 'format_tx_16bit_dec'
    :Summary    Formats transmit byte values as decimal 2-byte values.
    :概要       送信バイト列を10進表示の2バイト値に整形する。
    :arg1       byte_values  'list[int]'  transmit byte values to format
    :return     'str'                    formatted decimal string
    :exception  None
    :Called by  make_command_log()
    """
    if len(byte_values) % 2 != 0:   # Return early if the byte count is not even number.
        return "(" + ", ".join(str(value) for value in byte_values) + ")"

    values_16bit = []
    for i in range(0, len(byte_values), 2):
        value_16bit = (byte_values[i] << 8) | byte_values[i + 1]
        values_16bit.append(str(value_16bit))

    return "(" + ", ".join(values_16bit) + ")"

def parse_int_gui_input(str_value, action, app):
    """function 'parse_int_gui_input'
    :Summary    Converts a GUI input string to an integer and logs an error if the conversion fails.
    :概要       GUI入力文字列を整数に変換し、変換に失敗した場合はエラーログを出す。
    :arg1       str_value  'str'          GUI input string to convert
    :arg2       action     'str'          action name used in the error log
    :arg3       app        'gui.App_GUI'  GUI instance used for logging
    :return     'int | None'              converted integer value, or None on failure
    :exception  None
    :Called by  handle_transfer()
    """
    if str_value == "":
        app.append_log(f"{action}: Please enter a number.")
        return None
    
    try:
        return int(str_value)
    except ValueError:
        app.append_log(f"{action}: Please enter a number.")
        return None
    
def parse_decimal_gui_input(str_value, action, app):
    """function 'parse_decimal_gui_input'
    :Summary    Converts GUI input to a finite Decimal value and logs invalid input.
    :概要       GUI入力文字列を有限のDecimal値に変換し、無効な入力はエラーログを出す。
    :arg1       str_value  'str'          GUI input string to convert
    :arg2       action     'str'          action name used in the error log
    :arg3       app        'gui.App_GUI'  GUI instance used for logging
    :return     'Decimal | None'          converted Decimal value, or None on failure
    :exception  None
    :Called by  handle_transfer()
    """
    if str_value == "":
        app.append_log(f"{action}: Please enter a number.")
        return None

    try:
        value = Decimal(str_value)
    except InvalidOperation:
        app.append_log(f"{action}: Please enter a number.")
        return None

    # Reject NaN and infinity before arithmetic or integer conversion.
    if not value.is_finite():
        app.append_log(f"{action}: Please enter a finite number.")
        return None

    return value
#endregion

#region Sensor functions
def open_spi():
    """function 'open_spi'
    :Summary    Creates an SPI device instance and applies the configured SPI settings.
    :概要       SPIデバイスのインスタンスを作成し、設定済みのSPIパラメータを適用する。
    :arg1       None
    :return     'spidev.SpiDev'  initialized SPI device instance
    :exception  OSError
    :Called by  main()
    """
    spi = spidev.SpiDev()
    spi.open(SPI_BUS, SPI_DEVICE)
    spi.mode = SPI_MODE
    spi.max_speed_hz = SPI_SPEED_MAP["5 MHz"]
    spi.lsbfirst = False
    return spi

def detect_sensor_type(spi):
    """function 'detect_sensor_type'
    :Summary    Detects the sensor type from the sensor ID information.
    :概要       センサID情報からセンサ種別を判定する。
    :arg1       spi  'spidev.SpiDev'  SPI device instance
    :return     'str'                detected sensor type, or UNKNOWN if not detected
    :exception  OSError
    :Called by  main() and handle_transfer()
    """
    SENSOR_TYPE_6040 = 14
    SENSOR_TYPE_8064 = 11
    rx_bytes = spi_cmd.read_command(spi, "READCMD_TYPE")
    sensor_type_code = rx_bytes[0]
    if sensor_type_code == SENSOR_TYPE_6040:
        return "60x40"
    elif sensor_type_code == SENSOR_TYPE_8064:
        return "80x64"
    else:
        return "UNKNOWN"

def read_tamb(spi):
    """function 'read_tamb'
    :Summary    Reads the ambient temperature from the sensor and returns it in Celsius.
    :概要       センサから環境温度を読み取り、摂氏値で返す。
    :arg1       spi  'spidev.SpiDev'  SPI device instance
    :return     'float'              ambient temperature in Celsius
    :exception  OSError
    :Called by  update_frame() and handle_transfer()
    """
    rx_tamb = spi_cmd.read_command(spi, "READCMD_TAMB")
    tamb_raw = rx_tamb[0]

    if tamb_raw & 0x8000:       # 0b1000 0000 0000 0000 16bit signed bit check
        tamb_raw -= 0x10000     # -65536 convert signed 16bit

    return tamb_raw / 10.0

def read_sensor_snapshot(spi, sensor_type):
    """function 'read_sensor_snapshot'
    :Summary    Reads static and current sensor information and returns it as a snapshot dictionary.
    :概要       センサの固定情報と現在情報を読み取り、スナップショット辞書として返す。
    :arg1       spi          'spidev.SpiDev'  SPI device instance
    :arg2       sensor_type  'str'            detected sensor type
    :return     'dict'                        snapshot dictionary with sensor_info_static and sensor_info_live
    :exception  OSError
    :Called by  handle_transfer()
    """
    rx_status = spi_cmd.read_command(spi, "READCMD_STATUS")
    rx_emi = spi_cmd.read_command(spi, "READCMD_EMI")
    rx_ver = spi_cmd.read_command(spi, "READCMD_VER")
    rx_id = spi_cmd.read_command(spi, "READCMD_ID")
    rx_type = spi_cmd.read_command(spi, "READCMD_TYPE")

    rx_tmax = spi_cmd.read_command(spi, "READCMD_TMAX")
    rx_tmin = spi_cmd.read_command(spi, "READCMD_TMIN")

    max_temp_raw = rx_tmax[1]
    min_temp_raw = rx_tmin[1]

    if max_temp_raw & 0x8000:
        max_temp_raw -= 0x10000

    if min_temp_raw & 0x8000:
        min_temp_raw -= 0x10000
    
    fw_version = f"{rx_ver[0] / 100:.2f}"

    device_id_raw = (rx_id[1] << 16) | rx_id[0] # Combine 16-bit words: low word first.
    device_id = str(device_id_raw)

    table_number_raw = rx_type[1]
    table_number = str(table_number_raw)

    emi = rx_emi[0] / 1000.0

    fps_setting = decode_fps_setting(rx_status)

    return {
        "sensor_info_static": {
            "sensor_type": sensor_type,
            "fw_version": fw_version,
            "device_id": device_id,
            "table_number": table_number,
        },
        "sensor_info_live": {
            "fps_setting": fps_setting,
            "emi": emi,
            "max_temp_c": max_temp_raw / 10.0,
            "min_temp_c": min_temp_raw / 10.0,
        },
    }
#endregion

#region Frame generation helper functions
def get_frame_info_calculated(pixels, frame_count, measured_fps):
    """function 'get_frame_info_calculated'
    :Summary    Calculates min, max, mean, diff, and FPS values from frame pixel data.
    :概要       フレーム画素データから最小値、最大値、平均値、差分、FPSを計算し、辞書として返す。
    :arg1       pixels        'np.ndarray'  frame pixel data
    :arg2       frame_count   'int'         current frame count
    :arg3       measured_fps  'float'       measured FPS value
    :return     'dict'                      dictionary with calculated frame information
    :exception  None
    :Called by  update_frame()
    """
    min_temp_c = float(np.nanmin(pixels) / 10.0)
    max_temp_c = float(np.nanmax(pixels) / 10.0)
    mean_temp_c = float(np.nanmean(pixels) / 10.0)
    diff_temp_c = max_temp_c - min_temp_c

    return {
        "frame_count": frame_count,
        "min_temp_c": min_temp_c,
        "max_temp_c": max_temp_c,
        "mean_temp_c": mean_temp_c,
        "diff_temp_c": diff_temp_c,
        "measured_fps": measured_fps,
    }

def get_frame_param(sensor_type, start_pix, req_pix_cnt):
    """function 'get_frame_param'
    :Summary    Gets the frame parameters for the selected sensor type and start pixel.
    :概要       選択されたセンサ種別と開始ピクセルに対応するフレームパラメータを取得する。
    :arg1       sensor_type  'str'  sensor type such as 60x40 or 80x64
    :arg2       start_pix    'int'  start pixel index
    :arg3       req_pix_cnt  'int'  reserved argument
    :return     'dict'              frame parameter dictionary
    :exception  None
    :Called by  handle_transfer()
    """
    sensor_profile = DICT_SENSOR_PROFILE[sensor_type]

    pix_cnt_max = sensor_profile["PIX_CNT_MAX"]
    end_pix = min(start_pix + req_pix_cnt, pix_cnt_max)
    valid_pix_cnt = end_pix - start_pix
    BYTES_PER_PIXEL = 2
    read_byte_cnt = valid_pix_cnt * BYTES_PER_PIXEL

    return {
        "WIDTH": sensor_profile["WIDTH"],
        "HEIGHT": sensor_profile["HEIGHT"],
        "PIX_CNT_MAX": pix_cnt_max,
        "START_PIX":start_pix,
        "END_PIX": end_pix,
        "VALID_PIX_CNT": valid_pix_cnt,
        "READ_BYTE_CNT": read_byte_cnt,
        "WINDOW_NAME": sensor_profile["WINDOW_NAME"],
        "CMD_KEY": sensor_profile["CMD_KEY"],
    }

def convert_pixels_to_heatmap(pixels, max_temp, min_temp):
    """function 'convert_pixels_to_heatmap'
    :Summary    Converts frame pixel data into a heatmap image for OpenCV display.
    :概要       フレーム画素データをOpenCV表示用のヒートマップ画像に変換する。
    :arg1       pixels    'np.ndarray'  frame pixel data
    :arg2       max_temp  'float'       upper temperature limit for the heatmap
    :arg3       min_temp  'float'       lower temperature limit for the heatmap
    :return     'np.ndarray'            heatmap image for OpenCV display
    :exception  None
    :Called by  update_frame()
    """
    temp_c = pixels.astype(np.float32) / 10.0

    valid_mask = ~np.isnan(pixels)

    temp_range = max_temp - min_temp    # block 0 divede error
    if temp_range <= 0.0:
        temp_range = 0.1

    normalized = (temp_c - min_temp) / temp_range      # MIN < temp_c < MAX then 0.0 ~ 1.0
    normalized = np.clip(normalized, 0.0, 1.0)                          # < MIN and MAX < then 0 or 1

    normalized_u8 = np.zeros_like(pixels, dtype=np.uint8)               # make zero-filled npdarray

    normalized_u8[valid_mask] = (normalized[valid_mask] * 255.0).astype(np.uint8)   # NumPy bool mask (255.0 color level)

    blue_channel = np.zeros_like(normalized_u8, dtype=np.uint8) # empty B, G, R color channel
    green_channel = np.zeros_like(normalized_u8, dtype=np.uint8)
    red_channel = np.zeros_like(normalized_u8, dtype=np.uint8)

    # Update only valid pixels and set the blue channel to the inverted intensity.
    blue_channel[valid_mask] = 255 - normalized_u8[valid_mask]  # 255 - red level = blue level
    red_channel[valid_mask] = normalized_u8[valid_mask]         # Update only valid pixels in the red channel.(255 color level map)

    heatmap = np.dstack((blue_channel, green_channel, red_channel))
    return heatmap
#endregion

#region log function
def make_command_log(command_type, dict_key, tx_values=None, rx_values=None, gui_value_txt=None):
    """function 'make_command_log'
    :Summary    Builds a formatted log string for command execution and related values.
    :概要       コマンド実行内容と関連する値をまとめた整形済みログ文字列を作成する。
    :arg1       command_type   'str'                 command type such as READ or WRITE
    :arg2       dict_key       'str'                 command key in dict_cmd
    :arg3       tx_values      'list[int] | None'   optional transmit values
    :arg4       rx_values      'list[int] | None'   optional receive values
    :arg5       gui_value_txt  'str | None'         optional GUI value text
    :return     'str'                               formatted log string
    :exception  None
    :Called by  handle_transfer()
    """
    if dict_key in dict_cmd.DICT_READCMD:
        cmd_bytes = dict_cmd.DICT_READCMD[dict_key]["cmd"]
    else:
        cmd_bytes = dict_cmd.DICT_WRITECMD[dict_key]["cmd"]

    log_text = f"{command_type} {dict_key} cmd={format_bytes_hex(cmd_bytes)}"

    if tx_values is not None:
        log_text += (
            f" tx_hex={format_bytes_hex(tx_values)}"
            f" tx_dec={format_tx_16bit_dec(tx_values)}"
        )

    if rx_values is not None:
        log_text += (
            f" rx_hex={format_16bit_hex(rx_values)}"
            f" rx_dec={format_16bit_dec(rx_values)}"
        )

    if gui_value_txt is not None:
        log_text += f" gui_value={gui_value_txt}"

    return log_text
#endregion

#region csv function
def csv_writer_worker(root, csv_queue, csv_path, header_row, column_names_row):
    """function 'csv_writer_worker'
    :Summary    Writes CSV rows from the queue in a background thread.
    :概要       バックグラウンドスレッドでキューからCSV行を書き込む。
    :arg1       root              'tk.Tk'         tkinter root instance
    :arg2       csv_queue         'queue.Queue'   queue that provides CSV rows
    :arg3       csv_path          'str'           output CSV file path
    :arg4       header_row        'list[str]'     CSV header row
    :arg5       column_names_row  'list[str]'     CSV column names row
    :return     None
    :exception  None
    :Called by  handle_transfer()
    """
    try:
        with open(csv_path, "a", newline="") as csv_file:   # "a"ppend mode
            csv_writer = csv.writer(csv_file)

            csv_writer.writerow(header_row)     # Write the first header row.
            csv_writer.writerow(column_names_row)   # Write the second header row with column names.

            while True:
                csv_row = csv_queue.get()   # Wait for the next CSV row from the queue.

                if csv_row is None:     # Exit the loop when the stop signal is received.
                    break

                csv_writer.writerow(csv_row)    # Write one CSV data row.
    except OSError as e:
        print(f"CSV error: {type(e).__name__}: {e}")
        root.after(
            0,
            messagebox.showerror,
            "CSV Error",
            f"CSV save failed. [{type(e).__name__}]\n"
            "See the console output for details."
        )
#endregion

#region update window functions
def update_frame(root, app, spi, app_state, dict_frame_param, csv_queue):
    """function 'update_frame'
    :Summary    Reads frame data, updates app_state, refreshes the heatmap and GUI, and schedules the next update.
    :概要       フレームデータを読み取り、app_stateを更新し、ヒートマップとGUIを更新して次回の更新を予約する。
    :arg1       root              'tk.Tk'                tkinter root instance
    :arg2       app               'gui.App_GUI'          GUI instance
    :arg3       spi               'spidev.SpiDev'        SPI device instance
    :arg4       app_state         'dict'                 shared application state
    :arg5       dict_frame_param  'dict'                 frame parameter dictionary
    :arg6       csv_queue         'queue.Queue | None'   queue for CSV writing
    :return     None
    :exception  OSError, cv2.error
    :Called by  handle_transfer() and root.after()
    """
    try:
        frame_runtime = app_state["frame_runtime"]
        if frame_runtime["running"] == False:
            return
        
        rx_status = spi_cmd.read_command(spi, "READCMD_STATUS")
        bool_new_frame = (rx_status[0] & 0x01) == 0x01  # Check whether a new frame is ready.
        if bool_new_frame == False:
            root.after(
                FRAME_UPDATE_INTERVAL_MS,
                update_frame,
                root,
                app,
                spi,
                app_state,
                dict_frame_param,
                csv_queue,
            )
            return  # early return

        READ_BYTE_CNT = dict_frame_param["READ_BYTE_CNT"]
        START_PIX = dict_frame_param["START_PIX"]
        VALID_PIX_CNT = dict_frame_param["VALID_PIX_CNT"]
        WIDTH = dict_frame_param["WIDTH"]
        HEIGHT = dict_frame_param["HEIGHT"]
        WINDOW_NAME = dict_frame_param["WINDOW_NAME"]
        CMD_KEY = dict_frame_param["CMD_KEY"]

        color_range_values = app.get_color_range_values() # get dictionary from app
        max_temp = color_range_values["max_temp"]
        min_temp = color_range_values["min_temp"]

        rx_bytes = spi_cmd.read_command_raw(spi, CMD_KEY, READ_BYTE_CNT)
        timestamp_txt = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]    # get timestamp
        valid_pixels = np.frombuffer(bytearray(rx_bytes), dtype=">i2")

        frame_buffer = np.full(dict_frame_param["PIX_CNT_MAX"], np.nan, dtype=np.float32)
        frame_buffer[START_PIX:START_PIX + VALID_PIX_CNT] = valid_pixels.astype(np.float32)
        pixels_2d = frame_buffer.reshape(HEIGHT, WIDTH)

        heatmap = convert_pixels_to_heatmap(pixels_2d, max_temp, min_temp)
        enlarged_heatmap = cv2.resize(
            heatmap,
            (WIDTH * DISPLAY_SCALE, HEIGHT * DISPLAY_SCALE),
            interpolation=cv2.INTER_NEAREST
        )

        cv2.imshow(WINDOW_NAME, enlarged_heatmap)
        # Key input is not used here, but waitKey is required to keep the OpenCV window responsive.
        key_code = cv2.waitKey(1)

        current_time = time.perf_counter()
        if MESURE_AND_PRINT_FPS == True:
            if frame_runtime["last_frame_time"] is None:
                fps = 0.0
            else:
                elapsed_time = current_time - frame_runtime["last_frame_time"]
                fps = 1.0 / elapsed_time if elapsed_time > 0.0 else 0.0
        else:
            fps = "Not Measured"

        frame_runtime["last_frame_time"] = current_time
        frame_runtime["frame_count"] += 1

        if frame_runtime["start_time"] is not None:
            frame_runtime["elapsed_time_s"] = current_time - frame_runtime["start_time"]

        app_state["frame_info_calculated"] = get_frame_info_calculated(
            pixels_2d,
            frame_runtime["frame_count"],
            fps
        )
        
        tamb_c = read_tamb(spi)
        frame_runtime["t_ambient_c"] = tamb_c

        #MARK: CSVデータ行作成
        temp_c = pixels_2d.astype(np.float32) / 10.0   # Convert to float values

        csv_row = [
            timestamp_txt,
            f"{tamb_c:.1f}",
            ] + [f"{value:.1f}" for value in temp_c.ravel()]  
        # `.ravel` flatten the array into one row 
        # `f`   format each value as text
        
        if csv_queue is not None:   # Send the row to the queue unless writing has been stopped.
            csv_queue.put(csv_row)

        if MESURE_AND_PRINT_FPS == True:
            print(fps) # toggle show fps

        # Update the GUI less frequently than the frame loop.
        if current_time - frame_runtime["last_gui_update_time"] >= GUI_UPDATE_INTERVAL_SEC: 
            app.update_status_labels(app_state)
            frame_runtime["last_gui_update_time"] = current_time

        if frame_runtime["running"]:
            root.after(
                FRAME_UPDATE_INTERVAL_MS,
                update_frame,
                root,
                app,
                spi,
                app_state,
                dict_frame_param,
                csv_queue,
            )
    except OSError as e:
        print(f"SPI communication error in update_frame: {type(e).__name__}: {e}")
        app_state["frame_runtime"]["running"] = False

        if csv_queue is not None:
            csv_queue.put(None)

        app.update_start_btn_state(False)
        app.update_csv_gui_state(False)
        app.append_log("SPI communication error. See the console output for details.")
        return
    
    except cv2.error as e:
        print(f"OpenCV window error in update_frame: {type(e).__name__}: {e}")
        app_state["frame_runtime"]["running"] = False

        if csv_queue is not None:
            csv_queue.put(None)

        app.update_start_btn_state(False)
        app.update_csv_gui_state(False)
        app.append_log("Heatmap window error. See the console output for details.")
        return

#endregion

#MARK: main()
def main():
    """function 'main'
    :Summary    Initializes the SPI and GUI components, creates the main instances, and starts the application loop.
    :概要       SPIとGUIの構成要素を初期化し、主要なインスタンスを生成して、アプリケーションループを開始する。
    :arg1       None
    :return     None
    :exception  None
    :Called by  __main__
    """
    def monitor_cv_window():
        """function 'monitor_cv_window'
        :Summary    Monitors the OpenCV window and detects when it is closed by the user.
        :概要       OpenCVウィンドウを監視し、ユーザーによるウィンドウクローズを検出する。
        :arg1       None
        :return     None
        :exception  None
        :Called by  root.after() and main()
        """
        nonlocal current_window_name

        frame_runtime = app_state["frame_runtime"]

        if frame_runtime["running"] == False and current_window_name is not None:
            try:
                cv2.waitKey(1)
                window_state = cv2.getWindowProperty(
                    current_window_name,
                    cv2.WND_PROP_AUTOSIZE
                )

                if window_state == -1:
                    current_window_name = None
                    cv2.destroyAllWindows()

            except cv2.error as e:  # If OpenCV window cleanup fails, the application may need to be restarted.
                print(f"Heatmap window monitor error in monitor_cv_window: {type(e).__name__}: {e}")
                app.append_log(
                    "Heatmap window monitor error. Please close and restart the application."
                )
                current_window_name = None

        root.after(CV2_MONITOR_INTERVAL_MS, monitor_cv_window)
    
    #MARK: handle_transfer
    def handle_transfer(action, payload):
        """function 'handle_transfer'
        :Summary    Dispatches GUI actions to SPI commands, state updates, and frame control.
        :概要       GUIから渡されたactionとpayloadを振り分け、SPI通信、app_state更新、フレーム開始・停止を制御する。
        :arg1       action   'str'   action name from gui.App_GUI
        :arg2       payload  'dict'  data dictionary for the requested action
        :return     None
        :exception  None
        :Called by  gui.App_GUI
        """
        nonlocal csv_queue, csv_thread  # Access variables defined in the outer main() scope.
        nonlocal current_window_name    # Access variables defined in the outer main() scope.
        try:
            #MARK: "WRITECMD"
            # GUI入力を送信バイト列へ変換して SPI write を行う。
            # Converts GUI input values to transmit bytes and executes write commands.
            if action == "WRITECMD":
                if payload["key"] == "WRITECMD_CONFIG":
                    str_average = payload["average"]
                    str_fps = payload["fps"]
                    str_running = payload["running"]
                    int_average = AVERAGE_MAP[str_average]
                    int_fps = FPS_MAP[str_fps]
                    int_running = RUNNING_MAP[str_running]

                    high_byte = (int_average << 4) | int_fps
                    low_byte = int_running << 1
                    config_bytes = [high_byte, low_byte]

                    spi_cmd.write_command(spi, payload["key"], config_bytes)
                    app.append_log(
                        make_command_log("WRITE", payload["key"], tx_values=config_bytes)
                    )

                elif payload["key"] == "WRITECMD_START_PIXEL":
                    frame_runtime = app_state["frame_runtime"]
                    if frame_runtime["running"] == True:
                        frame_runtime["running"] = False
                        if csv_queue is not None:   # Send the stop signal only when the CSV writer thread is active.
                            csv_queue.put(None)

                        csv_queue = None
                        csv_thread = None
                        app.append_log("FRAME_STOP")
                        app.update_start_btn_state(frame_runtime["running"])
                        app.update_csv_gui_state(frame_runtime["running"])

                    int_start_pix = parse_int_gui_input(payload["start_pixel"], "Start Pixel", app) # exception handler
                    if int_start_pix == None:   # exception: ValueError
                        return

                    start_pix_bytes = split_16bit_to_bytes(int_start_pix)
                    spi_cmd.write_command(spi, payload["key"], start_pix_bytes)
                    app.append_log(
                        make_command_log("WRITE", payload["key"], tx_values=start_pix_bytes)
                    )

                elif payload["key"] == "WRITECMD_EMI":
                    decimal_emi = parse_decimal_gui_input(payload["emission"], "Emission", app) # exception handler
                    if decimal_emi is None:
                        return
                    
                    # Stop before sending if scaling, rounding, or conversion fails.
                    try:
                        int_emi = int((decimal_emi * Decimal("1000")).quantize(
                            Decimal("1"), rounding=ROUND_HALF_UP
                        ))
                    except (DecimalException, ValueError, OverflowError):
                        app.append_log("Emission: Number cannot be converted. Check the value.")
                        return
                                    
                    emi_bytes = split_16bit_to_bytes(int_emi)
                    spi_cmd.write_command(spi, payload["key"], emi_bytes)
                    app.append_log(
                        make_command_log("WRITE", payload["key"], tx_values=emi_bytes, gui_value_txt=payload["emission"])
                    )

                elif payload["key"] == "WRITECMD_RELAY_TH":
                    decimal_relay_th = parse_decimal_gui_input(payload["relay_th"], "Relay Threshold", app) # exception handler
                    if decimal_relay_th is None:
                        return
                    
                    # Stop before sending if scaling, rounding, or conversion fails.
                    try:
                        int_relay_th = int((decimal_relay_th * Decimal("10")).quantize(
                            Decimal("1"), rounding=ROUND_HALF_UP
                        ))
                    except (DecimalException, ValueError, OverflowError):
                        app.append_log("Relay Threshold: Number cannot be converted. Check the value.")
                        return
                    high_byte = (int_relay_th >> 8) & 0xFF   # 8bit Shift AND 1111 1111, extract high byte(spelled out clearly)
                    low_byte = int_relay_th & 0xFF           # AND 0000 0000 1111 1111 then, extract low byte

                    str_relay_pole = payload["relay_pole"]
                    int_relay_pole = RELAY_POLE_MAP[str_relay_pole]
                    high_reserved_byte = 0x00
                    low_reserved_byte = (0x00 << 2) | int_relay_pole
                    relay_th_bytes = (high_byte, low_byte, high_reserved_byte, low_reserved_byte)
                    spi_cmd.write_command(spi, payload["key"], relay_th_bytes)
                    app.append_log(
                        make_command_log("WRITE", payload["key"], tx_values=relay_th_bytes, gui_value_txt=payload["relay_th"])
                    )

                elif payload["key"] == "WRITECMD_ANA_OUT":
                    ana_out_bit = payload["ana_out_bit"]
                    high_reserved_byte = 0x00
                    low_reserved_byte = (0x00 << 2) | ana_out_bit
                    ana_out_bytes = (high_reserved_byte, low_reserved_byte)
                    spi_cmd.write_command(spi, payload["key"], ana_out_bytes)
                    app.append_log(
                        make_command_log("WRITE", payload["key"], tx_values=ana_out_bytes)
                    )

            elif action == "CHANGE_SPI_SPEED":
                str_spi_speed = payload["spi_speed"]
                int_spi_speed_hz = SPI_SPEED_MAP[str_spi_speed]
                spi.max_speed_hz = int_spi_speed_hz

                app.append_log(
                    f"CHANGE_SPI_SPEED {str_spi_speed} ({int_spi_speed_hz} Hz)"
                )

            elif action == "RELOAD_STATUS":
                sensor_type = detect_sensor_type(spi)
                if sensor_type == "UNKNOWN":
                    app.append_log("Sensor not detected or SPI communication error.")
                    return

                sensor_snapshot = read_sensor_snapshot(spi, sensor_type)
                app_state["sensor_info_static"].update(sensor_snapshot["sensor_info_static"])
                app_state["sensor_info_live"].update(sensor_snapshot["sensor_info_live"])
                app_state["frame_runtime"]["t_ambient_c"] = read_tamb(spi)

                app.update_start_pix_limit(sensor_type)
                app.update_combo_fps(sensor_type)
                app.update_color_range_limit(sensor_type)
                app.update_status_labels(app_state)

                app.append_log("RELOAD_STATUS")

            #MARK: "READCMD"
            # SPI read を実行し、結果をログ出力する。
            # Executes read commands and logs the received values.
            elif action == "READCMD":
                if payload["key"] == "READCMD_FRAME":
                    sensor_type = detect_sensor_type(spi)
                    if sensor_type == "UNKNOWN":
                        app.append_log("Sensor not detected or SPI communication error.")
                        return

                    if sensor_type == "80x64":
                        read_byte_cnt = 80 * 64 * 2
                    else:
                        read_byte_cnt = 60 * 40 * 2

                    rx_bytes = spi_cmd.read_command_raw(spi, "READCMD_FRAME", read_byte_cnt)
                    pixels = np.frombuffer(bytearray(rx_bytes), dtype=">i2")

                    pixel_log = ", ".join(str(value) for value in pixels.tolist())
                    app.append_log(f"READCMD_FRAME {sensor_type} [{pixel_log}]")
                
                else:
                    rx_bytes = spi_cmd.read_command(spi, payload["key"])
                    app.append_log(
                        make_command_log("READ", payload["key"], rx_values=rx_bytes)
                    )

            #MARK: "FRAME_START"
            # 状態初期化、センサ情報取得、描画開始、CSV開始準備を行う。
            # Initializes frame-related state, starts frame updates, and prepares CSV writing if enabled.
            elif action == "FRAME_START":
                frame_runtime = app_state["frame_runtime"]  # Extract the nested dictionary

                sensor_type = detect_sensor_type(spi)
                int_start_pix = parse_int_gui_input(payload["start_pixel"], "Start Pixel", app) # exception handler

                if sensor_type == "UNKNOWN":    # Handle "UNKNOWN" case
                    frame_runtime["running"] = False
                    app.update_start_btn_state(frame_runtime["running"])    # enable GUIs
                    app.update_csv_gui_state(frame_runtime["running"])
                    app.append_log("Sensor not detected or SPI communication error.")
                    return

                if int_start_pix == None:   # exception: ValueError
                    frame_runtime["running"] = False
                    app.update_start_btn_state(frame_runtime["running"])    # enable GUIs
                    app.update_csv_gui_state(frame_runtime["running"])
                    return

                if sensor_type == "80x64":
                    req_pix_cnt = 80 * 64
                else:
                    req_pix_cnt = 60 * 40

                # Reset the start pixel if it is outside the detected sensor's range.
                if int_start_pix < 0 or int_start_pix >= req_pix_cnt:
                    int_start_pix = 0
                    app.start_pix_var.set("0")

                app_state["frame_info_calculated"] = {  # Reset the calculated frame information.
                    "min_temp_c": None,
                    "max_temp_c": None,
                    "mean_temp_c": None,
                    "diff_temp_c": None,
                    "measured_fps": None,
                }

                frame_runtime["running"] = True
                frame_runtime["frame_count"] = 0
                frame_runtime["last_frame_time"] = None
                frame_runtime["last_gui_update_time"] = 0.0
                frame_runtime["start_time"] = time.perf_counter()
                frame_runtime["elapsed_time_s"] = 0.0
                frame_runtime["t_ambient_c"] = read_tamb(spi)

                app.update_start_btn_state(frame_runtime["running"])  # disable START btn
                app.update_csv_gui_state(frame_runtime["running"])

                app.update_start_pix_limit(sensor_type)
                app.update_combo_fps(sensor_type)
                app.update_color_range_limit(sensor_type)

                sensor_snapshot = read_sensor_snapshot(spi, sensor_type)        # Read the current sensor values.
                app_state["sensor_info_static"].update(sensor_snapshot["sensor_info_static"]) # Update the nested state dictionary.
                app_state["sensor_info_live"].update(sensor_snapshot["sensor_info_live"]) # Update the nested state dictionary.

                app.update_status_labels(app_state)

                start_pix_bytes = split_16bit_to_bytes(int_start_pix)
                spi_cmd.write_command(spi, "WRITECMD_START_PIXEL", start_pix_bytes)

                app.append_log(
                    f"FRAME_START sensor_type={sensor_type} start_pixel={int_start_pix}"
                )

                dict_frame_param = get_frame_param(sensor_type, int_start_pix, req_pix_cnt)
                current_window_name = dict_frame_param["WINDOW_NAME"]   # for batsu button

                #MARK: "CSV Threading Start"
                bool_csv_save_enabled = payload["csv_save_enabled"]
                str_csv_path = payload["csv_path"]

                sensor_info_static = sensor_snapshot["sensor_info_static"]    # Extract the nested dictionary
                header_row = [                                  # First header row for the CSV file.
                    "Sensor Type:", sensor_info_static["sensor_type"],
                    "FW ver:", sensor_info_static["fw_version"], 
                    "Table:", sensor_info_static["table_number"], 
                    "ID:", sensor_info_static["device_id"],
                    ] + [""] * dict_frame_param["PIX_CNT_MAX"]  # for opening by excel
                
                column_names_row = [
                    "Time",
                    "Tamb",
                ] + [str(i) for i in range(dict_frame_param["PIX_CNT_MAX"])]

                if bool_csv_save_enabled == True:
                    csv_queue = queue.Queue()       # make and insert Queue
                    csv_thread = threading.Thread(  # make Thread
                        target=csv_writer_worker,
                        args=(root, csv_queue, str_csv_path, header_row, column_names_row),
                        daemon=True,
                    )
                    csv_thread.start()
                else:
                    csv_queue = None    # reset field
                    csv_thread = None   # reset field

                cv2.namedWindow(dict_frame_param["WINDOW_NAME"], cv2.WINDOW_NORMAL)
                cv2.resizeWindow(
                    dict_frame_param["WINDOW_NAME"],
                    dict_frame_param["WIDTH"] * DISPLAY_SCALE,
                    dict_frame_param["HEIGHT"] * DISPLAY_SCALE
                )
                
                root.after(
                    FRAME_UPDATE_INTERVAL_MS,
                    update_frame,
                    root,
                    app,
                    spi,
                    app_state,
                    dict_frame_param,
                    csv_queue,
                )
                
            #MARK: "FRAME_STOP"
            # フレーム更新とCSV書き込みを停止し、GUI状態を戻す。
            # Stops frame updates, stops CSV writing, and restores the GUI state.
            elif action == "FRAME_STOP":
                frame_runtime = app_state["frame_runtime"]  # Extract the nested dictionary
                frame_runtime["running"] = False

                if csv_queue is not None:
                    csv_queue.put(None)

                csv_queue = None    # Reset threading parameter
                csv_thread = None

                app.update_start_btn_state(frame_runtime["running"])
                app.update_csv_gui_state(frame_runtime["running"])
                app.append_log("FRAME_STOP")
        
        except OSError as e:
            print(f"SPI communication error in handle_transfer: {type(e).__name__}: {e}")

            app_state["frame_runtime"]["running"] = False   # Stop heatmap

            if csv_queue is not None:   # Finish threading
                    csv_queue.put(None)

            csv_queue = None    # Reset threading parameter
            csv_thread = None
            
            app.update_start_btn_state(False)   # Reset GUI
            app.update_csv_gui_state(False)
            app.append_log("SPI communication error. See the console output for details.")
            return
        
        except cv2.error as e:
            print(f"OpenCV window error in FRAME_START: {type(e).__name__}: {e}")

            app_state["frame_runtime"]["running"] = False   # Stop heatmap

            if csv_queue is not None:   # Finish threading
                csv_queue.put(None)

            csv_queue = None    # Reset threading parameter
            csv_thread = None

            app.update_start_btn_state(False)    # Reset GUI
            app.update_csv_gui_state(False)  
            app.append_log("OpenCV heatmap window error. See the console output for details.")
            return  

    root = tk.Tk()
    root.title("SSV SPI TESTER")

    app = gui.App_GUI(root, transfer_value=handle_transfer)

    current_window_name = None

    csv_queue = None    # queue for csv writing
    csv_thread = None   # thread for csv writing

    try:
        spi = open_spi()
        sensor_type = detect_sensor_type(spi)
    except OSError as e:                                    # exception: OSerror
        print(f"SPI error: {type(e).__name__}: {e}")
        messagebox.showerror(
            "SPI Error",
            f"SPI initialization failed. [{type(e).__name__}]\n"
            "See the console output for details."
        )
        root.destroy()  # close tkinter window and finish main.py
        return

    if sensor_type == "UNKNOWN":    # UNKNOWN処理
        app.append_log("Sensor not detected or SPI communication error.")
    else:
        app.update_start_pix_limit(sensor_type)
        app.update_combo_fps(sensor_type)
        app.update_color_range_limit(sensor_type)

    root.after(CV2_MONITOR_INTERVAL_MS, monitor_cv_window)  # destroy window function
    root.mainloop()

if __name__ == "__main__":
    main()
