# Homecoming Detector - 試行記録

## 目的
家族（J, T）のスマホがWi-Fiに接続しているかを検知し、帰宅/外出を通知する。

## 環境
- Raspberry Pi Zero 2W（2.4GHz Wi-Fiのみ対応）
- ルーター: Elecom WRC-BE72XSD（OpenWrt/LuCIベース）
  - SSID: elecom-b05478-2g (2.4GHz), elecom-b05478-5g (5GHz), elecom-b05478 (MLO)
- J のiPhone: 192.168.2.177 (MAC: E6:B0:6A:79:D4:B6) — elecom-b05478 (MLO) に接続
- T のデバイス: 192.168.2.169 (MAC: EE:49:6D:5A:79:02) — elecom-b05478-2g に接続
- ラズパイ: 192.168.2.192 (固定) — elecom-b05478-2g に接続

## 試行した方式と結果

### 1. mDNS (Bonjour) 方式 ❌
- iPhoneの `_companion-link._tcp`, `_airplay._tcp` 等をmDNSでスキャン
- **問題**: iPhoneはスリープ中にmDNS広告を止めるため、帰宅時にスマホがポケットの中だと検知できない
- iMacやiPadは検出できたが、スリープ中のiPhoneは検出不可

### 2. ping方式 ❌
- 各デバイスの固定IPにpingを送り、応答で在宅判定
- **問題1**: iPhoneはスリープ中にpingに応答しないことがある
- **問題2**: ラズパイ(2.4GHz)からMLO帯のデバイスにpingが届かない（AP間通信の制限？）
- T (2.4GHz接続) は検出できたが、J (MLO接続) は検出不可

### 3. ping + ARPテーブル方式 △
- pingを送った後、`ip neigh` でARPテーブルを確認
- T は `REACHABLE` で検出成功
- J は `INCOMPLETE`（pingが届かないためARPも解決しない）
- **結論**: 同じ帯域のデバイスしか検出できない

### 4. ルーターAPI方式（調査中断）⚠️
- Elecomルーターの管理画面にログインしてデバイス情報を取得する試み
- ログイン成功（MD5ハッシュ認証: `calcMD5(username:realm:password)`、realm=`WRC-BE72XSD`）
- `stainfo` APIで各帯域の接続台数は取得できた（例: 2.4GHz=1台, MLO=3台）
- しかし個別デバイスのMAC/IP一覧を返すAPIが見つからなかった
- **問題**: 短時間に多数のリクエストを送った結果、ルーターがクラッシュし家全体のWi-Fiが停止
- 調査を中断

### 5. BLEスキャン方式 ❌
- `btmgmt find` でBLEデバイスは多数検出された
- **問題**: 全て `LE Random`（ランダムMAC）で、どのデバイスがJでTか識別不可能
- Apple Continuity広告の解析で識別できる可能性はあるが、複雑

## 未解決の課題
- ラズパイ(2.4GHz)とMLO帯デバイス間の通信ができない
- ルーターにAP隔離/プライバシーセパレーター設定は見つからず
- スマホ側のSSID変更は不可

## これから試すこと

### A. ルーターAPIで接続デバイス一覧を取得（慎重に）
- 前回はAPI探索で大量リクエストを送りルーターがクラッシュした
- 今回は**1回のリクエストだけ**で接続クライアント一覧を取得できるか試す
- ルーターのステータスページやDHCPリースページに、接続中デバイスのMACが含まれている可能性
- 本番運用では15秒に1回、1リクエストのみに制限する（ブラウザで管理画面を見るのと同等の負荷）

### B. ルーターのDHCPリーステーブル取得
- `/cgi-bin/luci/menu/lan-settings` にDHCPリース情報がある可能性
- 接続中かどうかに関わらず、リースが有効なデバイスを取得

### C. ラズパイを5GHz対応モデルに変更
- Pi 3B+, Pi 4B, Pi 5 は5GHz対応
- 同じ帯域なら直接ping/ARP検出が可能

## ルーターAPI情報（判明済み）
- ログインURL: `POST /cgi-bin/luci/auth`
  - パラメータ: `username`, `password`(空), `hash`(MD5)
- ステータスページ: `GET /cgi-bin/luci/menu/status`
- stainfo API: `POST /cgi-bin/luci/menu/status` (apply=stainfo)
  - 応答例: `1,0,0,0,0,3` (各帯域の接続台数)
- 固定DHCP設定: `GET /cgi-bin/luci/menu/fixed-dhcp`
  - MAC/IPの登録情報がHTML内に埋め込まれている（設定データであり接続状態ではない）
- CSRFトークン: 各ページの `var csrf_token = "..."` から取得
