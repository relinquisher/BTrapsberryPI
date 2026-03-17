#!/bin/bash
# Raspberry Pi Zero 2W セットアップスクリプト
# BLE (AirPods検知) + mDNS 対応

set -e

echo "=== Homecoming Detector セットアップ ==="

# 必要パッケージ（Bluetooth + mDNS + Python）
sudo apt-get update
sudo apt-get install -y \
    avahi-daemon \
    python3-pip \
    python3-venv \
    bluetooth \
    bluez \
    libdbus-1-dev \
    libglib2.0-dev

# Bluetoothサービスの有効化・起動
sudo systemctl enable bluetooth
sudo systemctl start bluetooth

# 現在のユーザーをbluetoothグループに追加（root以外でBLEスキャンするため）
sudo usermod -aG bluetooth "$(whoami)"

# BLEスキャンに必要なcapabilityをPythonに付与
# （root以外でhci0を使うために必要）
echo ""
echo "=== BLE権限設定 ==="
# venv作成後にcapabilityを設定するので、先にvenvを作る

# Python仮想環境
python3 -m venv venv
source venv/bin/activate

# venv内のPythonにBLEスキャン権限を付与
PYTHON_BIN="$(readlink -f venv/bin/python3)"
sudo setcap 'cap_net_raw,cap_net_admin+eip' "$PYTHON_BIN"
echo "BLE cap設定完了: $PYTHON_BIN"

# 依存パッケージ
pip install -r requirements.txt

# config.yaml が無ければテンプレからコピー
if [ ! -f config.yaml ]; then
    cp config.example.yaml config.yaml
fi

# BLEデバイス発見ツールを実行
echo ""
echo "=== BLE AirPodsスキャン (10秒間) ==="
echo "AirPodsを耳に装着した状態でお待ちください..."
python3 discover.py --ble

# systemdサービス登録
SERVICE_FILE=/etc/systemd/system/homecoming-detector.service
WORK_DIR=$(pwd)
sudo tee "$SERVICE_FILE" > /dev/null <<EOF
[Unit]
Description=Homecoming Detector (BLE AirPods Detection)
After=network-online.target bluetooth.target avahi-daemon.service
Wants=network-online.target bluetooth.target

[Service]
Type=simple
User=$(whoami)
WorkingDirectory=$WORK_DIR
ExecStart=$WORK_DIR/venv/bin/python main.py
Restart=always
RestartSec=10
# BLEアクセスに必要
AmbientCapabilities=CAP_NET_RAW CAP_NET_ADMIN

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable homecoming-detector

echo ""
echo "=== セットアップ完了 ==="
echo ""
echo "次のステップ:"
echo "1. python3 discover.py --ble でAirPodsのmodel_idを確認"
echo "2. config.yaml の ble_devices にmodel_idとnameを登録"
echo "3. sudo systemctl start homecoming-detector で起動"
echo "4. sudo journalctl -u homecoming-detector -f でログ確認"
echo ""
echo "※ BLEグループ追加を反映するには一度ログアウト/再ログインしてください"
