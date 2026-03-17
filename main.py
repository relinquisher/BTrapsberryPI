#!/usr/bin/env python3
"""Homecoming Detector - メインループ

BLE (AirPods) またはping方式でデバイスを検知し、
帰宅/外出を判定して通知する。

使い方:
    python main.py          # 通常モード（config.yamlのmodeに従う）
    python main.py --demo   # デモモード（動作確認用）
"""

import argparse
import asyncio
import time
import logging
import sys
from pathlib import Path

import yaml

from tracker import PresenceTracker
from notifier import Notifier

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def load_config() -> dict:
    config_path = Path(__file__).parent / "config.yaml"
    if not config_path.exists():
        logger.error("config.yaml が見つかりません。config.example.yaml をコピーして作成してください。")
        sys.exit(1)
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def create_scanner(config: dict):
    """設定に応じたスキャナーを生成する。"""
    mode = config["scan"].get("mode", "ble")

    if mode == "ble":
        from ble_scanner import BleScanner
        scanner = BleScanner(config)
        return scanner, scanner.target_devices
    elif mode == "ping":
        from scanner import NetworkScanner
        scanner = NetworkScanner(config)
        return scanner, scanner.target_devices
    else:
        logger.error(f"不明なスキャンモード: {mode}")
        sys.exit(1)


def run_demo(config: dict):
    """デモモード: スキャンを使わず帰宅/外出をシミュレーション"""
    tracker = PresenceTracker(config)
    notifier = Notifier(config)

    mode = config["scan"].get("mode", "ble")
    if mode == "ble":
        devices = {d["model_id"]: d["name"] for d in config.get("ble_devices", [])}
    else:
        devices = {d["ip"]: d["name"] for d in config["devices"]}

    tracker.register_devices(devices)

    logger.info("=== デモモード ===")
    logger.info(f"スキャン方式: {mode}")
    logger.info(f"登録デバイス: {devices}")

    for dev_id, name in devices.items():
        logger.info(f"--- {name} の帰宅をシミュレーション ---")
        detected = {dev_id: name}
        events = tracker.update(detected)
        for event in events:
            msg = f"{event['name']}さんが帰宅しました！おかえりなさい！"
            notifier.send(msg)
        time.sleep(2)

    logger.info("--- 全員外出をシミュレーション (タイムアウト強制) ---")
    for dev_id in tracker.last_seen:
        tracker.last_seen[dev_id] = 0
    events = tracker.update({})
    for event in events:
        msg = f"{event['name']}さんが外出しました。いってらっしゃい！"
        notifier.send(msg)

    logger.info("=== デモ完了 ===")


async def main():
    config = load_config()
    scanner, target_devices = create_scanner(config)
    notifier = Notifier(config)
    cooldown_sec = config["scan"].get("cooldown_sec", 60)

    mode = config["scan"].get("mode", "ble")
    logger.info("Homecoming Detector 起動")
    logger.info(f"スキャン方式: {mode}")
    logger.info(f"監視デバイス: {target_devices}")
    logger.info(f"クールダウン: {cooldown_sec}秒")

    last_notified = 0  # 最後に通知した時刻
    interval_sec = config["scan"]["interval_sec"]

    while True:
        try:
            detected = await scanner.scan_once()
            if detected:
                now = time.time()
                name = list(detected.values())[0]
                if now - last_notified > cooldown_sec:
                    import datetime
                    hour = datetime.datetime.now().hour
                    if hour < 13:
                        msg = f"{name}、いってらっしゃい！"
                    else:
                        msg = f"{name}、おかえり！"
                    notifier.send(msg)
                    last_notified = now
                else:
                    logger.debug(f"クールダウン中（残り{int(cooldown_sec - (now - last_notified))}秒）")
        except Exception:
            logger.exception("スキャンエラー")
        await asyncio.sleep(interval_sec)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="デモモードで動作確認")
    args = parser.parse_args()

    try:
        config = load_config()
        if args.demo:
            run_demo(config)
        else:
            asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("終了")
