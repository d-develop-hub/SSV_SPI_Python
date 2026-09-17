# SSV_SPI_Python

Raspberry PiからSPI通信でSSV 60x40／SSV 80x64を制御するPythonサンプルです。

GUIによるセンサー設定・熱画像表示・CSV保存のほか、`spi_cmd.py`を使ってPythonスクリプトから直接センサーを制御することもできます。

## 主な機能

- SSV 60x40／SSV 80x64とのSPI通信
- センサー情報、温度、設定値の読み出し
- 平均化・FPS・測定動作、放射率、開始画素、リレー、アナログ出力の設定
- フレームの連続取得と熱画像表示
- 取得画素からの最高温度・最低温度・平均温度・温度差の計算
- センサーが返す最高温度・最低温度の表示
- 取得時刻、周囲温度、各画素温度のCSV保存
- GUIを使用しないPythonスクリプトからの直接制御
- フルフレーム／部分フレームの読み出し

## はじめに

### GUIを使用する場合

必要なPythonライブラリを導入した環境で、`SSV_SPI_Python`ディレクトリから`main.py`を実行します。

```bash
python main.py
```

初めて使用する場合は、先に以下を確認してください。

1. [ハードウェア接続](#ハードウェア接続)
2. [Raspberry Piの準備](#raspberry-piの準備)
3. [GUI版の起動と基本操作](#gui版の起動と基本操作)

GUIの詳しい操作方法は`README_GUI.md`を参照してください。

### Pythonから直接制御する場合

`spi_cmd.py`と`dict_sensor_cmd.py`を使用します。

通常のReadでは、コマンド辞書に定義された受信サイズを使用する`read_command()`を使います。

```python
rx_status = spi_cmd.read_command(spi, "READCMD_STATUS")
```

固定サイズのフルフレームを取得する場合も`read_command()`を使用できます。

```python
frame_data = spi_cmd.read_command(spi, "READCMD_FRAME_6040")
```

受信サイズを呼び出し側で指定したい場合は`read_command_raw()`を使用します。

```python
raw_bytes = spi_cmd.read_command_raw(
    spi,
    "READCMD_FRAME",
    read_byte_count
)
```

詳しくは[GUIなしで使用する](#guiなしで使用する)と[SPI API](#spi-api)を参照してください。

## ファイル構成

アプリケーションコードは`SSV_SPI_Python/`にあります。

| ファイル | 役割 |
|---|---|
| `main.py` | SPI初期化、コマンド処理、フレーム取得、熱画像生成、CSV保存 |
| `gui.py` | GUIの配置、入力処理、表示更新 |
| `spi_cmd.py` | SPI送受信と通信待機処理 |
| `dict_sensor_cmd.py` | コマンドのバイト列と送受信サイズの定義 |
| `dict_sensor_profile.py` | センサーごとの画素数・画像サイズなどの定義 |

GUIの詳しい操作方法は`README_GUI.md`を参照してください。

## 対応センサー・環境

対応センサー：

- `SSV 60x40`
- `SSV 80x64`

GUIはTkinter、熱画像表示はOpenCVを使用します。  
GUI版はデスクトップ環境で実行してください。

### 動作確認済み環境

| 項目 | 確認環境 |
|---|---|
| ボード | Raspberry Pi 4 Model B 2GB|
| OS | Raspberry Pi OS 13（64 bit） |
| SPIデバイス | `/dev/spidev0.0` |
| Python | 3.13.5 |
| spidev | 3.8 |
| NumPy | 2.5.3 |
| opencv-python | 5.0.0.93 |

## ハードウェア接続

SPI0のCE0を使用します。

| Raspberry Pi | センサー |
|---|---|
| GPIO11／SCLK | SCLK |
| GPIO10／MOSI | MOSI |
| GPIO9／MISO | MISO |
| GPIO8／CE0 | CS# |
| GND | GND |
| 5V | 5V |

センサー側コネクタのピン配列は、使用する製品の仕様書を確認してください。

CE1を使用する場合は、`main.py`の`SPI_DEVICE`を変更します。

```python
SPI_DEVICE = 1
```

### 接続部品の例

- 6ピンZHコネクタ：`ZHR-6`
- 4ピンZHコネクタ：`ZHR-4`
- ZH圧着端子：`SZH-002T-P0.5` `SZH-003T-P0.5`
- Raspberry Pi接続用のQIコネクタ、デュポンコネクタなど

## Raspberry Piの準備

### SPIを有効にする

`raspi-config`を起動します。

```bash
sudo raspi-config
```

`Interface Options`からSPIを有効にし、再起動します。

```bash
sudo reboot
```

再起動後、SPIデバイスを確認します。

```bash
ls -l /dev/spidev*
```

本サンプルでは`/dev/spidev0.0`を使用します。

`/dev/spidev0.0`が表示されない場合は、SPIが有効か、SPI液晶などのoverlayが同じバス・CSを使用していないか確認してください。

設定ファイルは環境により次のいずれかです。

```text
/boot/firmware/config.txt
/boot/config.txt
```

### Python環境を準備する

GUI版では以下を使用します。

- `spidev`
- `numpy`
- `opencv-python`
- `Tkinter`

Pythonライブラリのインストール例：

```bash
python -m pip install spidev numpy opencv-python
```

仮想環境は必須ではありません。  
既存のPython環境を使用する場合は、このまま必要なライブラリを導入してください。

仮想環境を使用する場合は、例えば次のように準備できます。

```bash
python3 -m venv .venv_ssv
source .venv_ssv/bin/activate
python -m pip install --upgrade pip
python -m pip install spidev numpy opencv-python
```

GUIを使用せず、`spi_cmd.py`とコマンド辞書だけを使用する場合は、外部ライブラリは`spidev`のみで利用できます。

後述のフレーム変換例では`numpy`も使用します。

## GUI版の起動と基本操作

必要なライブラリを導入したPython環境で、`main.py`を起動します。

```bash
cd SSV_SPI_Python
python main.py
```

仮想環境を使用している場合は、先にその環境を有効にしてください。

基本的な操作は次のとおりです。

1. `Reload Status`でセンサー情報を読み出します。
2. 必要に応じてセンサー設定を変更します。
3. CSV保存を行う場合は、開始前に保存先と保存の有効／無効を設定します。
4. `START`で連続取得と熱画像表示を開始します。
5. `STOP`で取得を停止します。

個別のReadボタンは結果をログに表示します。  
ステータス表示を更新する場合は`Reload Status`を使用してください。

GUIの詳しい操作方法は`README_GUI.md`を参照してください。

### センサー取得値と計算値

GUIには、センサーから直接読み出した値と、取得したフレームからPython側で計算した値があります。

| 項目 | 値の取得元 | 更新タイミング |
|---|---|---|
| Sensor Max／Min | センサーが返す最高・最低温度 | START時、Reload Status時 |
| Calculated Max／Min／Average／Diff | 取得した熱画像から計算した温度 | 連続取得中に更新 |
| Ambient | センサーが返す周囲温度 | START時、Reload Status時、連続取得中 |
| FPS | センサーのFPS設定 | START時、Reload Status時 |

`Diff`は取得画素の最高温度と最低温度の差です。

部分読み出しの場合、Calculated値の対象は取得した画素のみです。

Sensor Max／MinとCalculated値は更新タイミングが異なるため、表示値が一致しない場合があります。

まだ取得していない値は`---`で表示します。  
通信に失敗した場合は、前回の表示が残ります。  
連続取得中のSPI通信でエラーが発生した場合は、フレーム取得を停止します。

### 熱画像の色範囲

熱画像の色分けに使う上限・下限温度を、数値入力または入力欄の矢印で変更できます。

入力後はEnterキーを押すか、別の欄を選択すると反映されます。

設定範囲は  
`SSV 60x40`では-20～200℃  
`SSV 80x64`では-20～380℃、0.1℃単位です。  
上限は常に下限より高くなるようになっています。

色範囲を変更しても、測定値やCSVに保存される温度は変わりません。

### CSV保存

CSVには以下を保存します。

- センサー情報のヘッダー
- 取得時刻
- 周囲温度
- 各画素温度

Calculated値やSensor Max／Minを個別の列として保存する形式ではありません。

保存先と保存の有効／無効は、連続取得を停止してから変更してください。

## GUIなしで使用する

以下の例は`SSV_SPI_Python/`にPythonスクリプトを置いて実行する想定です。

コマンドAPIは、温度の符号や単位を自動変換しません。  
必要に応じて呼び出し側で復号してください。

### 最高・最低・周囲温度を取得する

```python
import spidev
import spi_cmd

SPI_BUS = 0
SPI_DEVICE = 0
SPI_MODE = 0b11
SPI_SPEED_HZ = 5_000_000


def decode_temperature(raw_value):
    # 16ビット値の最上位ビットが1の場合は、2の補数表現の負数として符号付き値へ変換する。
    if raw_value & 0x8000:
        raw_value -= 0x10000

    # センサーの温度値は0.1℃単位のため、10で割って℃へ変換する。
    return raw_value / 10.0


def main():
    spi = spidev.SpiDev()

    try:
        spi.open(SPI_BUS, SPI_DEVICE)
        spi.mode = SPI_MODE
        spi.max_speed_hz = SPI_SPEED_HZ
        spi.lsbfirst = False

        max_data = spi_cmd.read_command(spi, "READCMD_TMAX")
        min_data = spi_cmd.read_command(spi, "READCMD_TMIN")
        ambient_data = spi_cmd.read_command(spi, "READCMD_TAMB")

        # Max/Minの先頭ワードは画素位置、次のワードは温度。
        print(f"Max: {decode_temperature(max_data[1]):.1f} C")
        print(f"Min: {decode_temperature(min_data[1]):.1f} C")
        print(f"Ambient: {decode_temperature(ambient_data[0]):.1f} C")

    except OSError as error:
        print(f"SPI communication failed: {error}")

    finally:
        spi.close()


if __name__ == "__main__":
    main()
```

`read_command()`は受信値を16ビット符号なし整数として返すため、温度として使用する場合は符号付き値に変換し、10で割ります。

### フルフレームを取得する

次の例はSSV 60x40用です。

SSV 80x64を使用する場合は、

```python
FRAME_KEY = "READCMD_FRAME_8064"
```

に変更します。

センサーが測定動作中であることを前提とし、更新ビットを一度確認してからフレームを取得します。

```python
import numpy as np
import spidev
import spi_cmd

# SSV 60x40用
FRAME_KEY = "READCMD_FRAME_6040"


def main():
    spi = spidev.SpiDev()

    try:
        spi.open(0, 0)
        spi.mode = 0b11
        spi.max_speed_hz = 5_000_000
        spi.lsbfirst = False

        spi_cmd.write_command(
            spi,
            "WRITECMD_START_PIXEL",
            [0x00, 0x00]
        )

        status = spi_cmd.read_command(
            spi,
            "READCMD_STATUS"
        )

        if not (status[0] & 0x01):
            print("No new frame")
            return

        frame_data = spi_cmd.read_command(
            spi,
            FRAME_KEY
        )

        # 受信した16ビット符号なし値を、同じビット列の符号付き値として解釈する。
        signed_pixels = np.array(
            frame_data,
            dtype=np.uint16
        ).view(np.int16)

        # 各画素の温度値は0.1℃単位のため、10で割って℃へ変換する。
        temperatures = (
            signed_pixels.astype(np.float32) / 10.0
        )

        # thresholdに全要素数を指定し、画素値を省略せずに表示する。
        print(np.array2string(
            temperatures,
            threshold=temperatures.size
        ))

    except OSError as error:
        print(f"SPI communication failed: {error}")

    finally:
        spi.close()


if __name__ == "__main__":
    main()
```

固定サイズのフルフレームでは、以下のキーを使用できます。

- `READCMD_FRAME_6040`
- `READCMD_FRAME_8064`

受信サイズを自由に指定したい場合は、後述の`read_command_raw()`を使用します。

## SPI API

SPI通信APIは`spi_cmd.py`に定義されています。

通常は次の3つを使用します。

| API | 用途 | 戻り値 |
|---|---|---|
| `read_command(spi, DICT_KEY)` | 辞書の`rx_size`で読み出す | 16ビット符号なし値の`list[int]` |
| `read_command_raw(spi, DICT_KEY, READ_BYTE_CNT)` | 呼び出し側で受信バイト数を指定する | 受信バイト列の`list[int]` |
| `write_command(spi, DICT_KEY, w_data)` | コマンドとデータを書き込む | `None` |

`DICT_KEY`には`dict_sensor_cmd.py`に定義されているコマンドキーを指定します。

`w_data`には送信するバイト値のリストなどを渡します。

### `read_command()`

コマンド辞書に定義された`rx_size`を使用して読み出します。

例えば、センサーの状態を読み出す場合：

```python
status = spi_cmd.read_command(
    spi,
    "READCMD_STATUS"
)
```

固定サイズのフルフレームにも使用できます。

```python
frame_data = spi_cmd.read_command(
    spi,
    "READCMD_FRAME_6040"
)
```

`READCMD_FRAME_6040`と`READCMD_FRAME_8064`には、対応するフルフレームの受信サイズがあらかじめ定義されています。

### `read_command_raw()`

受信するバイト数を呼び出し側で指定します。

```python
raw_bytes = spi_cmd.read_command_raw(
    spi,
    "READCMD_FRAME",
    read_byte_count
)
```

開始画素を変更して一部だけ読み出す場合などに使用します。

`READCMD_FRAME`は、`read_command_raw()`と組み合わせて受信バイト数を指定して使用します。

### `write_command()`

センサーへ設定値を書き込みます。

```python
spi_cmd.write_command(
    spi,
    "WRITECMD_EMI",
    [0x03, 0xE8]
)
```

送信データは、コマンドに対応するバイト数で指定してください。

### 通信エラーの処理

`read_command()`と`read_command_raw()`は、SPI通信に失敗した場合に`OSError`を送出します。

また、実際の応答が要求したバイト数と一致しない場合も`OSError`になります。

GUI版ではこの例外を処理しますが、`spi_cmd.py`を直接使用する場合は、呼び出し側で必要に応じて処理してください。

```python
try:
    max_data = spi_cmd.read_command(
        spi,
        "READCMD_TMAX"
    )

except OSError as error:
    print(f"SPI read failed: {error}")
```

`read_command_raw()`では、呼び出しごとに指定した`READ_BYTE_CNT`を期待する応答長として使用します。

例えば、指定した画素数を読み出す場合：

```python
read_byte_count = requested_pixel_count * 2

raw_bytes = spi_cmd.read_command_raw(
    spi,
    "READCMD_FRAME",
    read_byte_count
)
```

応答長の確認では、未接続時に全`0x00`または全`0xFF`が返る状態は検出できません。

接続確認が必要な場合は、センサー種別を読み出し、対応する種類コードか確認してください。

### 放射率を書き込む

放射率は1000倍した整数を送信します。

例えば放射率1.000は、

```text
1.000 × 1000 = 1000 = 0x03E8
```

なので、次のように送信します。

```python
spi_cmd.write_command(
    spi,
    "WRITECMD_EMI",
    [0x03, 0xE8]
)
```

### 部分フレームを読み出す

`WRITECMD_START_PIXEL`で開始画素を変更し、`read_command_raw()`で必要なバイト数だけ読み出します。

次はSSV 60x40の画素2から末尾までを取得する例です。

`spi`は初期化済みで、新しいフレームが準備されていることを確認してから呼び出してください。

```python
import numpy as np
import spi_cmd

START_PIXEL = 2
PIXEL_COUNT = 60 * 40


def read_partial_frame(spi):
    spi_cmd.write_command(
        spi,
        "WRITECMD_START_PIXEL",
        # 16ビットの開始画素番号を上位バイト、下位バイトの順に分割して送信する。
        [
            (START_PIXEL >> 8) & 0xFF,
            START_PIXEL & 0xFF,
        ]
    )

    read_byte_count = (
        PIXEL_COUNT - START_PIXEL
    ) * 2

    raw_bytes = spi_cmd.read_command_raw(
        spi,
        "READCMD_FRAME",
        read_byte_count
    )

    # 2バイトごとの応答を、ビッグエンディアンの16ビット符号付き値として復号する。
    signed_pixels = np.frombuffer(
        bytearray(raw_bytes),
        dtype=">i2"
    )

    # 各画素の温度値は0.1℃単位のため、10で割って℃へ変換する。
    return (
        signed_pixels.astype(np.float32) / 10.0
    )
```

## データの復号

APIが返す値は、用途に応じて呼び出し側で復号します。

ビットの送信順序と、複数バイト・複数ワードの並びは別のものとして扱ってください。

### ビット順と16ビット値

SPIのビット順はMSB Firstです。

`read_command()`は、受信した2バイトを

```text
上位バイト → 下位バイト
```

の順で16ビット値に結合します。

### 温度

温度は16ビット符号付き整数で、値は0.1℃単位です。

例えば、

```python
def decode_temperature(raw_value):
    # 16ビット値の最上位ビットが1の場合は、2の補数表現の負数として符号付き値へ変換する。
    if raw_value & 0x8000:
        raw_value -= 0x10000

    # センサーの温度値は0.1℃単位のため、10で割って℃へ変換する。
    return raw_value / 10.0
```

のように変換できます。

### FWバージョン

FWバージョンは、受信値を100で割り、小数点以下2桁で扱います。

### 放射率

放射率は、受信値を1000で割ります。

書き込み時は逆に、設定したい放射率を1000倍した整数を送信します。

### デバイスID

デバイスIDは16ビットワード単位で下位ワードが先に返ります。

```python
device_id = (
    rx_id[1] << 16
) | rx_id[0]
```

各ワード内の2バイトを逆転させる処理ではありません。

## コマンド一覧

コマンドのバイト列と送受信サイズは`dict_sensor_cmd.py`に定義されています。

### Read

| キー | 内容 |
|---|---|
| `READCMD_STATUS` | 動作状態・フレーム更新状態 |
| `READCMD_FRAME` | 受信サイズを指定するフレーム取得 |
| `READCMD_FRAME_6040` | SSV 60x40のフルフレーム取得 |
| `READCMD_FRAME_8064` | SSV 80x64のフルフレーム取得 |
| `READCMD_TAMB` | 周囲温度 |
| `READCMD_TMAX` | 最高温度と画素位置 |
| `READCMD_TMIN` | 最低温度と画素位置 |
| `READCMD_EMI` | 放射率 |
| `READCMD_RELAY_TH` | リレー設定 |
| `READCMD_ANA_OUT` | アナログ出力設定 |
| `READCMD_VER` | FWバージョン |
| `READCMD_ID` | デバイスID |
| `READCMD_TYPE` | センサー種別・テーブル情報 |

### Write

| キー | 内容 |
|---|---|
| `WRITECMD_CONFIG` | 平均化・FPS・測定動作の設定 |
| `WRITECMD_START_PIXEL` | 読み出し開始画素 |
| `WRITECMD_EMI` | 放射率 |
| `WRITECMD_RELAY_TH` | リレー閾値・動作設定 |
| `WRITECMD_ANA_OUT` | アナログ出力設定 |

## 通信設定と待機時間

初期設定は次のとおりです。

| 項目 | 設定 |
|---|---|
| SPI Bus | 0 |
| SPI Device | 0 |
| SPI Mode | Mode 3（`0b11`） |
| Bit Order | MSB First |
| SPI Speed | 5 MHz |

GUIでは以下の通信速度を選択できます。

- 100 kHz
- 500 kHz
- 1 MHz
- 3 MHz
- 5 MHz

GUIで選択する値は要求する速度です。  
実際のSCLK周波数は、Raspberry Pi側のクロックと分周条件に依存します。  
5 MHz以上の速度については、環境によって動作安定性の差が顕著であるため実装しておりません。

### API内部の待機時間

現在のAPIでは、センサー仕様に合わせて通信の途中に待機時間を設けています。

| 操作 | コマンド送信後 | データ転送後 | 合計待機時間 |
|---|---:|---:|---:|
| Read | 5 ms | 5 ms | 10 ms |
| `WRITECMD_CONFIG` | 5 ms | 200 ms | 205 ms |
| その他のWrite | 5 ms | 50 ms | 55 ms |

これはAPI内部で行う待機時間です。

転送そのものやPython側の処理にかかる時間は含みません。

フレーム読み出しはまとめて転送するため、画素ごとに5 ms待機する処理ではありません。

### 連続取得時のFPS

連続取得では、状態確認、フレーム取得、周囲温度取得を行います。

そのため、

- センサーに設定したFPS
- Pythonが実際に取得・描画・保存できるFPS

は一致するとは限りません。

GUIのFPS欄にはセンサーの設定FPSを表示します。

## トラブルシュート

### SPIデバイスが見つからない

`/dev/spidev0.0`が存在しない場合は、以下を確認してください。

- `raspi-config`でSPIを有効にしたか
- SPI有効化後に再起動したか
- 使用するバス・CSが正しいか
- SPI液晶など、別のoverlayが同じSPIバス・CSを使用していないか

設定ファイルは環境により以下のいずれかです。

```text
/boot/firmware/config.txt
/boot/config.txt
```

### Pythonモジュールが見つからない

実行に使用しているPython環境に、必要なライブラリが導入されているか確認してください。

仮想環境を使用している場合は、その環境を有効にしてから実行してください。

### OpenCVの読み込み・表示に失敗する

GUI版はOpenCVを使用して熱画像を表示します。

以下を確認してください。

- デスクトップ環境で実行しているか
- 導入したOpenCVがGUI表示に対応しているか
- 必要な共有ライブラリが不足していないか

共有ライブラリ不足のエラーが表示された場合は、そのエラーに示された依存ライブラリを確認してください。

### 読み出した温度やIDが期待と異なる

以下を確認してください。

- SPI Mode
- 配線
- SPI通信速度
- 温度値の符号変換
- 温度の単位
- デバイスIDの16ビットワード順序

個別Readボタンのログとステータス表示は更新経路が異なります。

ステータス表示を更新する場合は`Reload Status`を使用してください。

### GUIが画面に収まらない

画面解像度や表示倍率、フォント設定を確認してください。

解像度を1280×720以上などに変更すると改善する場合があります。

## ライセンス・免責事項

外部ライブラリは、それぞれの配布元ライセンスに従います。

詳細は各依存ライブラリのライセンス表示を確認してください。

本サンプルコードは参考実装として提供するものです。

技術的なサポート・フォロー対応は致しかねます。

本コードの使用により生じた損害について、提供者は責任を負いません。

実機組み込み時は、ユーザー側で十分な検証を実施してください。
