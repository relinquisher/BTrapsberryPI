"""BLE Scanner - AirPodsのBLEアドバタイズメントを検知する

AirPodsはAppleのBLE広告（Nearby型 0x07）を常時発信しており、
Wi-Fi接続前でもBluetooth範囲内に入れば検知できる。

model_idは毎回変わるため、type 0x07 の存在自体で「AirPodsが近くにいる」と判定する。
config の ble_devices で登録した名前と紐付ける。
"""

import asyncio
import logging
from bleak import BleakScanner

logger = logging.getLogger(__name__)

APPLE_COMPANY_ID = 0x004C
AIRPODS_NEARBY_TYPE = 0x07


def _parse_apple_tlv(data: bytes) -> list[tuple[int, bytes]]:
    """Apple manufacturer dataをTLV形式でパースする。"""
    entries = []
    i = 0
    while i + 1 < len(data):
        msg_type = data[i]
        msg_len = data[i + 1]
        if i + 2 + msg_len > len(data):
            break
        msg_data = data[i + 2 : i + 2 + msg_len]
        entries.append((msg_type, msg_data))
        i += 2 + msg_len
    return entries


def has_airpods_advertisement(apple_data: bytes) -> bool:
    """Apple manufacturer dataにAirPods型の広告（type 0x07）が含まれるか判定する。"""
    for msg_type, msg_data in _parse_apple_tlv(apple_data):
        if msg_type == AIRPODS_NEARBY_TYPE and len(msg_data) >= 3:
            return True
    return False


class BleScanner:
    """BLEスキャンでAirPodsを検知するスキャナー。

    AirPodsのtype 0x07広告を1つでも検出したら「帰宅」と判定する。
    ble_devices の最初のエントリの名前を使う（1台想定）。
    """

    def __init__(self, config: dict):
        self.scan_duration = config["scan"].get("ble_scan_sec", 5)
        self.rssi_threshold = config["scan"].get("rssi_threshold", -55)
        ble_devices = config.get("ble_devices", [])
        if ble_devices:
            self.owner_name = ble_devices[0]["name"]
        else:
            self.owner_name = "不明"
        # target_devicesはtracker登録用（キーは固定ID "airpods"）
        self.target_devices: dict[str, str] = {"airpods": self.owner_name}

    async def scan_once(self) -> dict[str, str]:
        """BLEスキャンを実行し、AirPodsが検知されたら返す。

        Returns: {"airpods": name} or {}
        """
        logger.debug("BLEスキャン開始...")
        try:
            devices = await asyncio.wait_for(
                BleakScanner.discover(
                    timeout=self.scan_duration,
                    return_adv=True,
                ),
                timeout=self.scan_duration + 10,
            )
        except asyncio.TimeoutError:
            logger.warning("BLEスキャンがタイムアウトしました")
            return {}
        logger.info(f"BLEスキャン完了: {len(devices)}デバイス検知")
        for addr, (device, adv_data) in devices.items():
            mfr_data = adv_data.manufacturer_data
            if APPLE_COMPANY_ID not in mfr_data:
                continue
            apple_data = mfr_data[APPLE_COMPANY_ID]
            if has_airpods_advertisement(apple_data):
                rssi = adv_data.rssi
                if rssi < self.rssi_threshold:
                    logger.info(
                        f"AirPods検知(遠い): rssi={rssi}dBm "
                        f"< 閾値{self.rssi_threshold}dBm, 無視"
                    )
                    continue
                logger.info(
                    f"AirPods検知: {self.owner_name} "
                    f"(addr={addr}, rssi={rssi}dBm)"
                )
                return {"airpods": self.owner_name}

        return {}
