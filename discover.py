#!/usr/bin/env python3
"""デバイス発見ツール - BLE / mDNS でデバイスを検索する

使い方:
    python3 discover.py --ble    # BLEでAirPodsを検索
    python3 discover.py --mdns   # mDNSでAppleデバイスを検索
    python3 discover.py          # 両方実行
"""

import argparse
import asyncio
import time
import sys
from zeroconf import Zeroconf, ServiceBrowser, ServiceListener
from ble_scanner import (
    APPLE_COMPANY_ID,
    KNOWN_MODELS,
    _parse_apple_tlv,
    AIRPODS_NEARBY_TYPE,
)


# === BLE Discovery ===

async def discover_ble(duration: int = 10):
    """BLEスキャンでAirPodsを含むAppleデバイスを検索する。"""
    from bleak import BleakScanner

    print(f"=== BLE デバイス検索中 ({duration}秒間スキャン) ===")
    print("AirPodsを耳に装着した状態でお待ちください...\n")

    devices = await BleakScanner.discover(
        timeout=duration,
        return_adv=True,
    )

    airpods_found = []
    other_apple = []

    for addr, (device, adv_data) in devices.items():
        mfr_data = adv_data.manufacturer_data
        if APPLE_COMPANY_ID not in mfr_data:
            continue

        apple_data = mfr_data[APPLE_COMPANY_ID]
        entries = _parse_apple_tlv(apple_data)

        model_id = None
        for msg_type, msg_data in entries:
            if msg_type == AIRPODS_NEARBY_TYPE and len(msg_data) >= 3:
                model_id = msg_data[1:3].hex()
                break

        info = {
            "addr": addr,
            "rssi": adv_data.rssi,
            "model_id": model_id,
            "model_name": KNOWN_MODELS.get(model_id, "不明") if model_id else None,
            "raw_hex": apple_data.hex(),
        }

        if model_id:
            airpods_found.append(info)
        else:
            other_apple.append(info)

    # AirPods表示
    if airpods_found:
        # model_idでグループ化（MACは変わるので）
        by_model: dict[str, list] = {}
        for d in airpods_found:
            mid = d["model_id"]
            if mid not in by_model:
                by_model[mid] = []
            by_model[mid].append(d)

        print(f"{'model_id':<12} {'モデル名':<28} {'RSSI':<8} {'検出数'}")
        print("-" * 60)
        for mid, devs in by_model.items():
            best_rssi = max(d["rssi"] for d in devs)
            model_name = devs[0]["model_name"]
            print(f"{mid:<12} {model_name:<28} {best_rssi:>4}dBm  {len(devs)}台")

        print()
        print("config.yaml の ble_devices に登録してください:")
        print("ble_devices:")
        for i, mid in enumerate(by_model):
            model_name = by_model[mid][0]["model_name"]
            print(f'  - name: "家族{i+1}"        # ← 名前を変更')
            print(f'    model_id: "{mid}"    # {model_name}')
    else:
        print("AirPodsが見つかりませんでした。")
        print("- AirPodsが耳に装着されているか確認してください")
        print("- Bluetoothが有効か確認してください")

    if other_apple:
        print(f"\n他のApple BLEデバイス: {len(other_apple)}台検出")

    return airpods_found


# === mDNS Discovery ===

class DiscoveryListener(ServiceListener):
    def __init__(self):
        self.devices: list[dict] = []

    def add_service(self, zc: Zeroconf, type_: str, name: str):
        info = zc.get_service_info(type_, name)
        if info and info.server:
            hostname = info.server.rstrip(".")
            addresses = [addr for addr in info.parsed_addresses()]
            self.devices.append({
                "hostname": hostname,
                "service": type_,
                "addresses": addresses,
                "name": name,
            })

    def update_service(self, zc: Zeroconf, type_: str, name: str):
        pass

    def remove_service(self, zc: Zeroconf, type_: str, name: str):
        pass


def discover_mdns():
    print("=== mDNS デバイス検索中 (10秒間スキャン) ===\n")

    listener = DiscoveryListener()
    zc = Zeroconf()

    service_types = [
        "_companion-link._tcp.local.",
        "_airplay._tcp.local.",
        "_raop._tcp.local.",
    ]
    browsers = []
    for stype in service_types:
        browsers.append(ServiceBrowser(zc, stype, listener))

    time.sleep(10)
    zc.close()

    # ホスト名でグループ化
    seen = {}
    for d in listener.devices:
        h = d["hostname"]
        if h not in seen:
            seen[h] = {"hostname": h, "addresses": set(), "services": set()}
        seen[h]["addresses"].update(d["addresses"])
        seen[h]["services"].add(d["service"])

    if not seen:
        print("デバイスが見つかりませんでした。")
        print("スマホがこのWi-Fiネットワークに接続されているか確認してください。")
        return

    print(f"{'ホスト名':<35} {'IPアドレス':<18} {'種別'}")
    print("-" * 70)
    for info in seen.values():
        hostname = info["hostname"]
        addrs = ", ".join(info["addresses"])
        is_iphone = "iphone" in hostname.lower()
        is_ipad = "ipad" in hostname.lower()
        label = ""
        if is_iphone:
            label = "iPhone"
        elif is_ipad:
            label = "iPad"
        elif "_airplay" in str(info["services"]):
            label = "Apple device"
        print(f"{hostname:<35} {addrs:<18} {label}")

    print()
    print("config.yaml の devices にホスト名を登録してください。")
    print('例: hostname: "' + list(seen.values())[0]["hostname"].lower() + '"')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="デバイス発見ツール")
    parser.add_argument("--ble", action="store_true", help="BLEでAirPodsを検索")
    parser.add_argument("--mdns", action="store_true", help="mDNSでAppleデバイスを検索")
    args = parser.parse_args()

    # 引数なしなら両方実行
    run_ble = args.ble or (not args.ble and not args.mdns)
    run_mdns = args.mdns or (not args.ble and not args.mdns)

    if run_ble:
        asyncio.run(discover_ble())
        print()

    if run_mdns:
        discover_mdns()
