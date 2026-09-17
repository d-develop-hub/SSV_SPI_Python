"""module 'spi_cmd.py'
:Date       2026/4/10
:Summary    SPI Read/Write function module
:概要       SPI通信用関数モジュール。
"""
import time
import dict_sensor_cmd as dict_cmd

COMMON_WAIT_SPI = 0.005         # Sensor needs 5 ms after each command or data transfer
WAIT_WRITECMD_CONFIG = 0.200    # Sensor needs 200 ms after WRITECMD_CONFIG transaction
COMMON_WAIT_WRITECMD = 0.050    # Sensor needs 50 ms after other WRITE commands transaction

def read_command(spi, DICT_KEY):
    """function 'read_command'
    :Summary    Sends a read command to the sensor and returns the received data as uint16 values.
    :概要       センサに読み出しコマンドを送信し、受信したデータを uint16 値として返す。
    :arg1       spi       'spidev.SpiDev'  SPI device instance
    :arg2       DICT_KEY  'str'            read command key in dict_cmd.DICT_READCMD
    :return     'list[int]'                received uint16 values in MSB-first order
    :exception  OSError  SPI transfer failure or unexpected response length
    """
    read_cmd = dict_cmd.DICT_READCMD[DICT_KEY]["cmd"]        # Get command from dictinary
    read_size = dict_cmd.DICT_READCMD[DICT_KEY]["rx_size"]   # Get buffer size from dictionary

    spi.xfer2(list(read_cmd))     # Pi cmd--> SSV

    time.sleep(COMMON_WAIT_SPI)   # Sensor needs 5 ms for ready data

    dummy_bytes = [0x00] * read_size
    rx_bytes = spi.xfer3(dummy_bytes)   # Pi dummy_data-> SSV, Pi <--data SSV
    time.sleep(COMMON_WAIT_SPI)   # Sensor needs 5 ms for finish

    # Validate the response length before returning or decoding the data.
    if len(rx_bytes) != read_size:
        raise OSError(
            f"{DICT_KEY}: Expected {read_size} bytes, "
            f"received {len(rx_bytes)} bytes."
        )

    rx_values = []
    for i in range(0, read_size, 2):
        raw_value = (rx_bytes[i] << 8 | rx_bytes[i + 1])    # raw_value[0x01, 0x23, 0x45, 0x67, ...]
        rx_values.append(raw_value)
    
    return rx_values              # rx_values[0x0123, 0x4567, ...]

def write_command(spi, DICT_KEY, w_data):
    """function 'write_command'
    :Summary    Sends a write command and write data to the sensor.
    :概要       センサに書き込みコマンドと書き込みデータを送信する。
    :arg1       spi       'spidev.SpiDev'  SPI device instance
    :arg2       DICT_KEY  'str'            write command key in dict_cmd.DICT_WRITECMD
    :arg3       w_data    'list[int]'      write data bytes in MSB-first order
    :return     None
    :exception  None
    """
    write_cmd = dict_cmd.DICT_WRITECMD[DICT_KEY]["cmd"]        # Get command from dictinary

    spi.xfer2(list(write_cmd))      # Pi cmd--> SSV
    
    time.sleep(COMMON_WAIT_SPI)
    
    tx_bytes = spi.xfer2(list(w_data))
    
    if DICT_KEY == "WRITECMD_CONFIG":
        time.sleep(WAIT_WRITECMD_CONFIG) 
    else:
        time.sleep(COMMON_WAIT_WRITECMD)
    
def read_command_raw(spi, DICT_KEY, READ_BYTE_CNT):
    """function 'read_command_raw'
    :Summary    Sends a read command to the sensor and returns the received data as raw bytes.
    :概要       センサに読み出しコマンドを送信し、受信したデータを生バイト列として返す。
    :arg1       spi            'spidev.SpiDev'  SPI device instance
    :arg2       DICT_KEY       'str'            read command key in dict_cmd.DICT_READCMD
    :arg3       READ_BYTE_CNT  'int'            number of bytes to read
    :return     'list[int]'                     received raw byte values
    :exception  OSError  SPI transfer failure or unexpected response length
    """
    read_cmd = dict_cmd.DICT_READCMD[DICT_KEY]["cmd"]        # Get command from dictinary
    read_size = READ_BYTE_CNT
    
    spi.xfer2(list(read_cmd))     # Pi cmd--> SSV

    time.sleep(COMMON_WAIT_SPI)   # Sensor needs 5 ms for ready data

    dummy_bytes = [0x00] * read_size
    rx_bytes = spi.xfer3(dummy_bytes)   # Pi dummy_data-> SSV, Pi <--data SSV

    time.sleep(COMMON_WAIT_SPI)   # Sensor needs  5 ms for finish
    # Validate the response length before returning or decoding the data.
    if len(rx_bytes) != read_size:
        raise OSError(
            f"{DICT_KEY}: Expected {read_size} bytes, "
            f"received {len(rx_bytes)} bytes."
        )

    return rx_bytes              # rx_values[0x01, 0x23, 0x45, 0x67, ...]
