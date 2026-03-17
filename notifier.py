"""通知モジュール - LINE Notify / Webhook / ロボホン"""

import logging
import requests

logger = logging.getLogger(__name__)


class Notifier:
    def __init__(self, config: dict):
        self.line_enabled = config["notify"]["line"]["enabled"]
        self.line_token = config["notify"]["line"].get("token", "")
        self.webhook_enabled = config["notify"]["webhook"]["enabled"]
        self.webhook_url = config["notify"]["webhook"].get("url", "")
        robohon = config.get("robohon", {})
        self.robohon_enabled = robohon.get("enabled", False)
        self.robohon_url = f"http://{robohon.get('ip', '')}:{robohon.get('port', 8080)}/notify"

    def send(self, message: str):
        logger.info(f"通知: {message}")
        if self.line_enabled:
            self._send_line(message)
        if self.webhook_enabled:
            self._send_webhook(message)
        if self.robohon_enabled:
            self._send_robohon(message)

    def _send_line(self, message: str):
        try:
            resp = requests.post(
                "https://notify-api.line.me/api/notify",
                headers={"Authorization": f"Bearer {self.line_token}"},
                data={"message": message},
                timeout=10,
            )
            resp.raise_for_status()
            logger.debug("LINE通知送信成功")
        except requests.RequestException as e:
            logger.error(f"LINE通知失敗: {e}")

    def _send_webhook(self, message: str):
        try:
            resp = requests.post(
                self.webhook_url,
                json={"message": message},
                timeout=10,
            )
            resp.raise_for_status()
            logger.debug("Webhook送信成功")
        except requests.RequestException as e:
            logger.error(f"Webhook送信失敗: {e}")

    def _send_robohon(self, message: str):
        try:
            resp = requests.post(
                self.robohon_url,
                json={"message": message},
                timeout=10,
            )
            resp.raise_for_status()
            logger.debug("ロボホン通知送信成功")
        except requests.RequestException as e:
            logger.error(f"ロボホン通知失敗: {e}")
