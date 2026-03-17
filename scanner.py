"""Network Scanner - pingでデバイスの在宅を検知する

各デバイスの固定IPアドレスにpingを送り、応答があれば在宅と判定する。
ルーターでDHCP予約を設定し、デバイスごとに固定IPを割り当てること。
"""

import logging
import subprocess

logger = logging.getLogger(__name__)


class NetworkScanner:
    def __init__(self, config: dict):
        self.target_devices = {
            d["ip"]: d["name"] for d in config["devices"]
        }

    def _ping(self, ip: str) -> bool:
        """1回pingして応答があればTrue"""
        try:
            result = subprocess.run(
                ["ping", "-c", "1", "-W", "2", ip],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
            return result.returncode == 0
        except subprocess.TimeoutExpired:
            return False

    async def scan_once(self) -> dict[str, str]:
        """全デバイスにpingして、応答があったものを返す。
        Returns: {ip: name} の辞書
        """
        detected = {}
        for ip, name in self.target_devices.items():
            if self._ping(ip):
                detected[ip] = name
                logger.debug(f"検知: {name} ({ip})")
            else:
                logger.debug(f"未検知: {name} ({ip})")
        return detected
