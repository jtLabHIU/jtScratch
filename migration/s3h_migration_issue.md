# s3h 依存関係更新の分析

調査日: 2026年12月1日

## 概要

s3hの依存関係は古く、すべてを最新版に更新するだけでは動作しない可能性が高い。特にElectron、Bluetooth、WebSocket、Wi-Fi、ビルド手順を併せて見直す必要がある。

調査対象は `repos/s3h` の `dev_3.0` ブランチ、コミット `1607130`。分析は読み取りのみで、s3h本体の変更、実際のインストール、ビルド、実機テストは行っていない。

## 現在のインストール失敗

[インストールログ](../logs/install_s3h.log)では、WindowsのNode.js 24.22.2に対応する `@abandonware/bluetooth-hci-socket` のビルド済みバイナリが見つからず、ソースビルドに移行している。その後、Windows側のPythonが見つからずビルドに失敗した。最終的には `@abandonware/noble` の `node-gyp rebuild` が失敗し、npmインストール全体が終了コード1で終了している。

PythonとWindows用C++ビルドツールを用意しても、古いネイティブモジュールがNode.js 24や更新後のElectronで動作する保証はない。Electronに組み込むネイティブモジュールは、必要に応じてElectron向けに再ビルドする。[Electron公式説明](https://www.electronjs.org/docs/latest/tutorial/using-native-node-modules)

## 直接依存関係

現在のバージョンは [package.json](../repos/s3h/package.json) の指定範囲、最新版は調査日時点のnpmレジストリの `latest` タグを示す。最新版への更新を決定したわけではなく、OS・Node.js・Electron・APIの互換性検証が必要。

| モジュール | 現在の指定 | npm最新版 | 更新方針・注意点 |
|---|---:|---:|---|
| [electron](https://registry.npmjs.org/electron/latest) | ^8.2.5 | 45.5.0 | 優先して更新。起動、トレイ、終了、パッケージングを確認する。 |
| [@abandonware/noble](https://registry.npmjs.org/@abandonware%2fnoble/latest) | ^1.9.2-5 | 1.9.2-26 | Bluetoothが必要なら、Windows側のビルド環境、Electron向けネイティブモジュール、対応アダプターと実機通信を検証する。 |
| [ws](https://registry.npmjs.org/ws/latest) | ^7.1.2 | 8.23.1 | WebSocketの受信データ型と既存プロトコルを確認し、受信処理を修正する。 |
| [uuid](https://registry.npmjs.org/uuid/latest) | ^3.3.3 | 14.0.3 | `require('uuid/v4')` を見直す。`crypto.randomUUID()` への置換も候補。 |
| [@network-utils/arp-lookup](https://registry.npmjs.org/@network-utils%2farp-lookup/latest) | ^1.0.4 | 2.1.0 | API変更と日本語WindowsでのARP出力解析を確認する。 |
| [ping](https://registry.npmjs.org/ping/latest) | ^0.2.2 | 1.0.0 | APIと日本語Windowsでの応答解析を確認する。 |
| [iconv-lite](https://registry.npmjs.org/iconv-lite/latest) | ^0.5.0 | 0.7.3 | 既存のコードページ変換を回帰テストする。 |
| [node-fetch](https://registry.npmjs.org/node-fetch/latest) | ^2.6.0 | 3.3.2 | 使用箇所を確認する。現在はテスト用ファイルのみで使用しており、標準 `fetch` への置換も候補。 |
| [wifi-control](https://registry.npmjs.org/wifi-control/latest) | ^2.0.1 | 2.0.1 | 最新版でも日本語Windows向けの既存手修正が課題。更新以外の対応が必要。 |
| [minilog](https://registry.npmjs.org/minilog/latest) | ^3.1.0 | 3.1.0 | 更新以外に、標準機能などへの置換を検討する。 |
| [sync-exec](https://registry.npmjs.org/sync-exec/latest) | ^0.6.2 | 0.6.2 | 標準 `child_process` への置換を検討し、終了コードや出力形式の違いを確認する。 |
| [electron-packager](https://registry.npmjs.org/electron-packager/latest) | ^15.1.0 | 17.1.2 | 後継の [@electron/packager](https://registry.npmjs.org/@electron%2fpackager/latest) 20.3.1への移行を検討する。 |

現在の [package-lock.json](../repos/s3h/package-lock.json) は `lockfileVersion: 1`。更新後はlockfileの再生成と差分確認が必要。

## 変更時に重要な箇所

### Bluetooth

[startup.js](../repos/s3h/src/startup.js) の標準起動経路ではBluetoothモジュールの読み込みがコメントアウトされている。一方、[jtDevBLE.js](../repos/s3h/src/jtDevice/jtDevBLE.js) と [jtDevMicrobit.js](../repos/s3h/src/jtDevice/jtDevMicrobit.js) には `noble` を使うコードが残っている。削除する前に、micro:bit/Bluetooth機能を引き続き利用するか確認する。

### WebSocket

[jtWebSockRepeater.js](../repos/s3h/src/jtWebSockRepeater.js) は受信値に直接 `split()` を呼んでいる。`ws` 8のNode.jsイベントではテキストもBufferで受け取るため、テキストの変換とバイナリの扱いを明示し、Scratchとの要求・応答を検証する。

### Wi-FiとWindowsの文字コード

[jtWiFi.js](../repos/s3h/src/jtWiFi.js) と [jtShell.js](../repos/s3h/src/jtShell.js) の説明は、非英語Windows環境で `node_modules` の一部を手修正することを前提にしている。再インストールで変更が失われるため、日本語Windows対応をs3h側で管理できる方法を検討する。Wi-Fiスキャン、接続、ARP、ping、文字コード変換を確認する。

### ビルドと起動

[build.command](../repos/s3h/build.command) は旧scratch-vm・scratch-gui構成、`npm link`、特定の成果物配置を前提としている。[startup.js](../repos/s3h/src/startup.js) はScratch Desktopの実行ファイルの場所を決め打ちしている。現在のscratch-desktopとの成果物配置、起動・終了、配布方法を見直す。

### テスト

[package.json](../repos/s3h/package.json) の `npm test` は未実装。更新前に少なくとも起動・終了、WebSocket要求・応答、Wi-Fi関連処理の確認方法を用意する。Bluetoothを維持する場合は実機テストも必要。

## 推奨する進め方

1. 維持する機能を確定する。特にmicro:bit/Bluetoothを引き続き利用するか確認する。
2. Windowsでの起動とWebSocket通信の回帰テストを整備する。
3. Electron、`ws`、`uuid`を更新し、既存の通信と起動を確認する。
4. Wi-Fi・ネットワーク処理を更新し、日本語Windowsで確認する。
5. Bluetoothを維持する場合は依存関係を更新し、Electron向けのビルドと実機通信を検証する。
6. パッケージング、ドキュメント、lockfileを更新する。

依存関係の脆弱性は別途内容を調査する。破壊的な変更を伴う可能性があるため、内容を確認せず `npm audit fix --force` を実行しない。
