# Homecoming Detector

Raspberry Pi Zero 2W を玄関に設置し、mDNS (Bonjour) で家族のスマホを検知して帰宅/外出を通知するシステム。

## 方式
- **BLE (AirPods検知)**: AirPodsのBLEアドバタイズメント（Apple Nearby型 0x07）を検知
  - Wi-Fi接続前でもBluetooth圏内で検知可能（より早い帰宅検知）
  - `bleak` ライブラリ使用、`bluez` 必須
  - デバイスモデルID（例: `0e20` = AirPods Pro）で家族を識別
  - 同じモデルのAirPodsを持つ家族は区別不可（異なるモデルが必要）
- **ping方式（従来）**: 固定IP ping（DHCPリザベーション必要）
- config.yaml の `scan.mode` で切替: `"ble"` / `"ping"`

## プロジェクト構成
- `main.py` - メインループ（BLE/pingスキャン→状態判定→通知）
- `ble_scanner.py` - BLEスキャナー（AirPods検知、bleak使用）
- `scanner.py` - ネットワークスキャナー（ping方式、従来互換）
- `tracker.py` - 在宅/外出の状態管理
- `notifier.py` - 通知送信 (LINE Notify / Webhook)
- `discover.py` - デバイス発見ツール（`--ble` / `--mdns`）
- `config.yaml` - 設定ファイル（git管理外）
- `setup_raspi.sh` - Raspi初期セットアップ（BLE権限含む）+ systemd登録

## 開発メモ
- Python 3.11+
- BLE: `bleak` + `bluez`、ラズパイで `bluetooth` サービス必須
- mDNS: `zeroconf` + `avahi-daemon`
- BLEスキャンにはroot権限 or `cap_net_raw,cap_net_admin` capability が必要
- 将来的にロボホン連携モジュールを追加予定
