# `app_state`内の辞書関係

`main.py`の`app_state`を構成する4つの辞書について、主な更新元とGUI表示との関係を示します。

```mermaid
flowchart LR
    START["FRAME_START"]
    RELOAD["RELOAD_STATUS"]
    FRAME["update_frame()"]
    STOP["FRAME_STOP"]

    SNAPSHOT["read_sensor_snapshot()"]
    TAMB["read_tamb()"]
    CALCULATE["get_frame_info_calculated()"]

    subgraph APP_STATE["app_state"]
        STATIC["sensor_info_static<br/>センサー種別 / FWバージョン<br/>デバイスID / テーブル番号"]
        LIVE["sensor_info_live<br/>FPS設定 / 放射率<br/>センサー取得Max / Min"]
        RUNTIME["frame_runtime<br/>動作状態 / フレーム数 / 経過時間<br/>周囲温度 / 更新時刻"]
        CALCULATED["frame_info_calculated<br/>取得画素から計算した<br/>Max / Min / Average / Diff / 測定FPS"]
    end

    GUI["update_status_labels(app_state)<br/>GUI表示"]

    START -->|センサー情報を取得| SNAPSHOT
    RELOAD -->|センサー情報を再取得| SNAPSHOT
    SNAPSHOT --> STATIC
    SNAPSHOT --> LIVE

    START -->|動作状態と計数値を初期化| RUNTIME
    START -->|計算値を未取得状態へ戻す| CALCULATED
    STOP -->|動作状態を停止へ変更| RUNTIME

    START --> TAMB
    RELOAD --> TAMB
    FRAME -->|連続取得中に更新| TAMB
    TAMB -->|周囲温度| RUNTIME

    FRAME -->|フレーム数・経過時間など| RUNTIME
    FRAME --> CALCULATE
    CALCULATE --> CALCULATED

    STATIC --> GUI
    LIVE --> GUI
    RUNTIME --> GUI
    CALCULATED --> GUI
```

- `sensor_info_static`と`sensor_info_live`は、`FRAME_START`または`RELOAD_STATUS`で取得したスナップショットから更新されます。
- `frame_runtime`は、連続取得の開始、フレーム取得、停止に応じて更新されます。
- `frame_info_calculated`は`FRAME_START`で未取得状態へ戻り、フレーム取得後に取得画素から再計算されます。
- GUIは4つの辞書を参照します。個別のReadボタンはログだけを更新し、これらの辞書は更新しません。
