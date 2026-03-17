"""在宅状態トラッカー - 帰宅/外出を判定する

スキャナーから {device_id: name} を受け取り、
一定時間検知されなければ「外出」イベントを発火する。
device_idはスキャン方式によって異なる（BLE: model_id, ping: ip）。
"""

import time
import logging

logger = logging.getLogger(__name__)


class PresenceTracker:
    """各デバイスの在宅/外出状態を追跡する。"""

    def __init__(self, config: dict):
        self.away_timeout = config["scan"]["away_timeout_sec"]
        # {device_id: last_seen_timestamp}
        self.last_seen: dict[str, float] = {}
        # {device_id: True=在宅, False=外出}
        self.home_state: dict[str, bool] = {}
        # {device_id: name} - 全監視対象
        self.device_names: dict[str, str] = {}

    def register_devices(self, devices: dict[str, str]):
        """監視対象デバイスを登録する。{device_id: name}"""
        self.device_names.update(devices)
        for dev_id in devices:
            if dev_id not in self.home_state:
                self.home_state[dev_id] = False

    def update(self, detected: dict[str, str]) -> list[dict]:
        """検知結果を受け取り、状態変化イベントのリストを返す。

        Args:
            detected: {device_id: name} - 今回検知されたデバイス

        Returns:
            [{"device_id": ..., "name": ..., "event": "arrive"|"leave"}, ...]
        """
        now = time.time()
        events = []

        # 検知されたデバイスの処理
        for device_id, name in detected.items():
            self.last_seen[device_id] = now
            if not self.home_state.get(device_id, False):
                self.home_state[device_id] = True
                self.device_names[device_id] = name
                events.append({
                    "device_id": device_id,
                    "name": name,
                    "event": "arrive",
                })
                logger.info(f"帰宅検知: {name}")

        # タイムアウトチェック（外出判定）
        for device_id in self.device_names:
            if self.home_state.get(device_id, False):
                last = self.last_seen.get(device_id, 0)
                if now - last > self.away_timeout:
                    self.home_state[device_id] = False
                    name = self.device_names[device_id]
                    events.append({
                        "device_id": device_id,
                        "name": name,
                        "event": "leave",
                    })
                    logger.info(f"外出検知: {name}")

        return events
