# s3h 依存関係更新の分析

> **アーカイブ（2026年12月9日）:** この文書は、s3hを旧版から現行版へ移行した際の調査・作業・
> 検証の記録である。移行段階は2026年12月9日に完了し、この文書は以後更新しない。
> 未検証・未実施の事項は、末尾の「移行段階から開発段階への引き継ぎ事項」を参照する。
>
> **追記（2026年12月24日）:** 末尾の「移行段階から開発段階への引き継ぎ事項」は、開発段階の
> [backlog.md](../backlog.md) へ移して扱い、すべて対応または整理を終えた。各項目の対処は
> [worklog.md](../worklog.md) に記録している。この文書の未検証・未実施の事項への対応は、これで終了した。

初回調査日: 2026年12月1日

最終更新日: 2026年12月9日

## 概要

s3hの依存関係は古く、すべてを最新版に更新するだけでは動作しない可能性が高い。特にElectron、Bluetooth、WebSocket、Wi-Fi、ビルド手順を併せて見直す必要がある。

初回調査の対象は `repos/s3h` の `dev_3.0` ブランチ、コミット `1607130`。
初回は読み取りのみで分析し、その後の実装変更、インストール・ビルドと実機検証の結果を
各節に追記している。日付やコミットを明記した過去の調査記録は、その時点の状態を示す。
移行段階で未検証・未実施のまま残った事項は、末尾の「移行段階から開発段階への引き継ぎ事項」にまとめた。
install、開発サーバー、プロセスの停止など、jtScratchの開発環境に関する改善と検証は
[AGENTS.md](../../AGENTS.md) の「buildとstartに関する方針・検証記録」を参照する。

## 旧リリースブランチと現行ブランチの比較

調査日: 2026年12月3日。ローカルにある `dev191017` の `c4fa3ce`
（2020年6月20日）と `dev_3.0` の `1607130`（2024年3月5日）を比較した。
どちらもローカルのリモート追跡ブランチと同じコミットだが、今回fetchは行っておらず、
GitHub上の最新状態は確認していない。ブランチの切り替えやs3h本体の変更は行っていない。

配布物の調査結果を踏まえ、ユーザーは `dev_3.0` がリリースブランチであったと
最終判断した。GitHubのデフォルトブランチも `dev_3.0` であることを確認した。
以前のREADMEに記された `dev191017` は旧リリースブランチとして扱う。

`dev191017` の先端 `c4fa3ce` は `dev_3.0` の祖先であり、旧ブランチだけの
コミットはない。`dev_3.0` には次の3コミットが追加されている。

| コミット | 内容 |
|---|---|
| `a7516f9` | コミットメッセージは `merge from release_mBlock_191125`。mBlock向け分岐やBLE/RESTを変更。親は1つであり、Git上のマージコミットではない。 |
| `de52961` | Scratch 3.18.1への移行としてElectron・ビルド設定・Scratch起動ファイル名などを変更。 |
| `1607130` | READMEのビルド手順を更新。 |

全体では9ファイルに差があり、s3hのJavaScript本体で変わったのは
`src/startup.js`、`src/jtDevice/jtDevBLE.js`、`src/jtDevice/jtDevREST.js` の3ファイル。
主な違いは以下のとおり。

| 項目 | `dev191017` | `dev_3.0` |
|---|---|---|
| パッケージ | `1.0.0`。Electron `^7.1.7`、electron-packager `^14.0.6`。 | `2.99.0`。Electron `^8.2.5`、electron-packager `^15.1.0`。 |
| lockfile | lockfileVersion 1。Electron `7.1.7`、electron-packager `14.0.6` を固定。 | lockfileVersion 1。Electron `8.5.5`、electron-packager `15.2.0` を固定。lockfileには間接依存を含む変更もある。 |
| 直接の実行時依存 | `ws`、`wifi-control`、`@abandonware/noble` など。 | `package.json` の実行時依存の指定はすべて同じ。上記3つのlockfile上のバージョンも同じ。ただし、間接依存の違いまで同一ではない。 |
| Scratch起動 | `win-unpacked/Scratch Desktop.exe` を起動する。 | `win-unpacked/Scratch 3.exe` を起動する。起動時のログ表示は旧ファイル名のまま。 |
| mBlock向け分岐 | 通常のWebSocket repeaterを起動。 | mBlock向けのBLE起動分岐が追加されているが、`mblock_mod` は `false` で、通常は従来どおりrepeaterを起動する。 |
| BLE/REST | BLEのREST生成時に `/microbit` を指定。温度フィールド名は `temperatrure`。 | `/jtDev/microbit/target` を指定し、温度フィールド名を `temperature` に修正。RESTで末尾が `target` の要求を `magnetometerBearing` に読み替える。BLEの `close()` も追加されたが、処理は空。 |
| ビルド | 旧scratch-vm・scratch-gui・scratch-desktopを順にビルド・リンク。 | 同じ旧構成に加えてNode.jsのヒープ上限 `4096` MBを設定し、scratch-desktopで `npm install` を実行する。 |
| ドキュメント | 旧ビルド手順。 | 調査時のREADMEには `dev191017` をリリース、`dev_3.0` を開発ブランチと記載し、当時のScratch upstream `3.18.1` と手順を更新。LICENSEは著作権年の表記のみ変更。 |

`jtWebSockRepeater.js`、`jtMesh.js`、Wi-Fi関連など、上記3ファイル以外の
s3hソースはブランチ間で変更されていない。ただし依存関係や起動経路が異なるため、
両ブランチの実行時動作が完全に同じという意味ではない。

### 移行時の注意

- 今後の調査・移行は、現行のリリースブランチ `dev_3.0` を出発点とする。
  ブランチの判断は、配布物の全依存関係や動作の検証完了を意味しない。
- ユーザーによると、現在利用中のjtS3Hに含まれるScratchの起動ファイルは
  `Scratch 3.exe` で、タイムスタンプは2020年12月6日。この名前は `dev_3.0` の
  起動コードと一致し、名前が変わったコミット `de52961` は `dev_3.0` の12月7日の
  コミットである。
- 配布物の `resources/app/src` をユーザーが再度コピーし、ブランチで管理される
  ファイルをバイト単位で比較した。24ファイルすべてが `de52961` と `1607130` の
  両方に一致し、`dev191017` とは3ファイル、`a7516f9` とは `startup.js` が異なる。
  コピーされた `startup.js` のタイムスタンプは2020年12月6日21:45で、その内容は
  12月7日の `de52961` と一致する。ビルド・配布後にコミットした可能性と整合するが、
  タイムスタンプだけではビルド・配布時刻や正確な配布元コミットを確定できない。
- この結果は、実際に利用している配布物が以前のREADMEに書かれた `dev191017` ではなく、
  `dev_3.0` の `de52961` と同じソースを含むことを強く示す。コピーにはGit管理外の
  `src/test*.js` が5ファイル含まれていた。`package.json` とlockfileはコピーされて
  いないため、配布物の依存関係や全体が特定のコミットと一致するかは未確認。
- mBlock向けの `target` と `microbit` の宣言はコメントアウトされているため、
  `mblock_mod` の値だけを変更しても有効化できない。BLEとRESTは既存機能を含めて
  利用要否と互換性を確認する。RESTは末尾の名前で振り分け、指定したAPIルートを
  検証していない点にも注意する。
- `Scratch 3.exe` の名前は現在のDesktop配布物と一致するが、s3hは従来の相対配置を
  前提としており、現在のjtScratchの配置でそのまま起動できるとは限らない。
- 両ブランチとも `npm test` は未実装。今回の比較は履歴・ソース・lockfileの静的分析で、
  インストール、実行、Scratch連携、BluetoothやTelloの実機動作は検証していない。
  上記の通信・依存関係の課題と併せて確認する。

## 移行前のインストール失敗

調査時のインストールログでは、WindowsのNode.js 24.22.2に対応する `@abandonware/bluetooth-hci-socket` のビルド済みバイナリが見つからず、ソースビルドに移行した。その後、Windows側のPythonが見つからずビルドに失敗した。最終的には `@abandonware/noble` の `node-gyp rebuild` が失敗し、npmインストール全体が終了コード1で終了した。ログはインストールのたびに更新される。

PythonとWindows用C++ビルドツールを用意しても、古いネイティブモジュールがNode.js 24や更新後のElectronで動作する保証はない。Electronに組み込むネイティブモジュールは、必要に応じてElectron向けに再ビルドする。[Electron公式説明](https://www.electronjs.org/docs/latest/tutorial/using-native-node-modules)

その後、Bluetooth依存を除外し、Windowsでインストールとs3hの起動を確認した。
さらにその後、`@stoprocent/noble` 2.8.0を `@abandonware/noble` の別名として導入し、
HCI用のoptional依存関係を導入しない構成（`--omit=optional`）で、ビルド済みバイナリによる
インストールとmicro:bit V1・V2の実機通信を確認した（下記「Bluetooth」節を参照）。

## 直接依存関係

旧指定とnpm最新版は2026年12月1日の調査時点の値を示す。最新の指定は
[package.json](../../repos/s3h/package.json) を参照する。未対応項目は最新版への更新を
決定したわけではなく、OS・Node.js・Electron・APIの互換性検証が必要。

| モジュール | 旧指定 | npm最新版（調査時） | 対応状況 | 更新方針・注意点 |
|---|---:|---:|---|---|
| [electron](https://registry.npmjs.org/electron/latest) | ^8.2.5 | 45.5.0 | 対応済み | Scratch Desktopと同じ42.11.18に更新。起動・終了とパッケージングを確認した。 |
| [@abandonware/noble](https://registry.npmjs.org/@abandonware%2fnoble/latest) | ^1.9.2-5 | 1.9.2-26 | 置換済み・Windows実機確認済み | 一度依存関係から除外した後、`@stoprocent/noble` 2.8.0を `@abandonware/noble` の別名として導入した。WinRTのWindows bindingのビルド済みバイナリを使い、HCI用のoptional依存関係は導入しない。BLE処理は `utilityProcess` に分離し、ソース実行と配布版でmicro:bit V1・V2の実機通信を確認した。 |
| [ws](https://registry.npmjs.org/ws/latest) | ^7.1.2 | 8.23.1 | 対応済み | 8.23.1に更新。テキスト受信と接続中の終了を修正し、Windowsで要求・応答と終了を確認した。 |
| [uuid](https://registry.npmjs.org/uuid/latest) | ^3.3.3 | 14.0.3 | 対応済み | `crypto.randomUUID()` に置き換え、依存関係から削除。ホストとデバイスの識別を検証した。 |
| [@network-utils/arp-lookup](https://registry.npmjs.org/@network-utils%2farp-lookup/latest) | ^1.0.4 | 2.1.0 | 更新済み・Windows実機確認済み | 2.1.0に更新。日本語Windowsで一覧とMACからIPへの検索、およびTello実機への接続・電源再投入後の再接続を確認した。他OSは未検証。 |
| [ping](https://registry.npmjs.org/ping/latest) | ^0.2.2 | 1.0.0 | 更新済み・Windows実機確認済み | 1.0.0に更新。日本語Windowsでループバックと模擬応答に加え、Tello実機の接続・電源OFF中の切断判定・再接続を確認した。他OSは未検証。 |
| [iconv-lite](https://registry.npmjs.org/iconv-lite/latest) | ^0.5.0 | 0.7.3 | 対応済み | 0.7.3に更新。Windows Node.jsとElectronでjtShellの文字コード変換を確認した。 |
| [node-fetch](https://registry.npmjs.org/node-fetch/latest) | ^2.6.0 | 3.3.2 | 対応済み | テスト用ファイルをNode.js標準 `fetch` に置き換え、直接依存から削除。ローカルHTTP応答を検証した。 |
| [wifi-control](https://registry.npmjs.org/wifi-control/latest) | ^2.0.1 | 2.0.1 | 置換済み・Windows実機確認済み | 直接依存から削除し、WindowsではWiFiManagerとnetshに置換。Tello実機への接続・電源OFF中の失敗判定・電源再投入後の再接続と、元のAPへの復帰を確認した。日本語SSIDと明示的な切断は未検証。Windows以外のWi-Fi操作は未対応。詳細は下記のWi-Fiの項を参照。 |
| [minilog](https://registry.npmjs.org/minilog/latest) | ^3.1.0 | 3.1.0 | 対応済み | インストール済みの3.1.0が最新版のため、更新せず維持する。 |
| [sync-exec](https://registry.npmjs.org/sync-exec/latest) | ^0.6.2 | 0.6.2 | 置換済み・互換性一部未検証 | `jtShell.js` の同期実行を標準 `child_process.spawnSync` に置き換え、直接依存から削除。呼び出し側と模擬テストを更新したが、旧APIとの完全な互換性は未検証。 |
| [electron-packager](https://registry.npmjs.org/electron-packager/latest) | ^15.1.0 | 17.1.2 | 対応済み | Scratch Desktopと同じelectron-builder 26.18.0に移行。ASARを使用せず従来のフォルダー形式で生成する。 |

[package-lock.json](../../repos/s3h/package-lock.json) はElectronとパッケージャーの更新時に
再生成し、`lockfileVersion: 3` になった。

ARP検索では英語とは限らない `type` を使用しない。2.1.0の `toIP` は同じMACに
複数のIPがある場合に最初の一致を返すため、s3hではARP一覧を一度取得し、従来どおり
最後の一致を選ぶ。ARPキャッシュに候補がある場合もpingの成功を必要とし、
キャッシュにない場合はpingが成功したときだけ既定IPを使う。
ARPコマンドの失敗や不正なMACは接続失敗として通知する。ARPはキャッシュの参照であり、
機器の検出を保証しない。

`arp-lookup`内部の手修正による `jtShell` への置換は不要としたが、その結果、
`getTable()` の `type` 欄は日本語Windowsで正しく取得できない場合がある。
`arp-lookup` はコマンド出力をUTF-8として文字列化するため、日本語部分が文字化けし、
元のバイト列を復元できないことがある。確認した環境では取得した12件すべての
`type` に置換文字が含まれていた。IP・MACを使う現行の検索には影響しないが、
将来 `type` やその値を参照するAPIを使う場合は文字コード対応が必要。

`ping` はNode.js 22以上を必要とし、OSのpingコマンドを実行する。日本語Windowsの
ローカルホストへの応答と、模擬した日本語の応答・タイムアウト・到達不能を確認した。
コマンドの生出力は文字化けする場合があるが、s3hは解析結果の `alive` を使い、
生出力の日本語を参照しない。Tello実機での接続・切断判定・再接続も確認した。
出力形式やロケールの違い、他OSは未検証。

`iconv-lite` 更新前後で、jtShellのCP932・UTF-8変換、`decodePage` 指定、標準出力と
標準エラーの変換を模擬テストした。日本語のCP932・UTF-8出力を返すWindows子プロセスでも
変換を確認した。さらにCP932・CP437・UTF-8について、すべての2バイト入力のデコードと
BMPの各コード単位のエンコード結果を旧版と比較し、一致した。その他の文字コードや
任意長の入力すべての互換性を保証するものではない。

## 変更時に重要な箇所

### Bluetooth

調査日: 2026年12月6日。s3h `208cca0` とscratch-editor `6b9bbd76b` の
ソース、および下記の公開資料を調査した。当日はインストール、ドライバー変更、
Bluetooth通信や実機テストは行っていない。その後の隔離検証は以下に記録する。

#### micro:bit V1・V2の隔離実機検証（2026-12-08）

当面の目標は `jtDevMicrobit.js` 末尾のテスト相当の処理を動かすことであり、
ScratchのjtV2micro:bit拡張と旧mBlock向けBLE/RESTの復旧は保留する。
既存リポジトリのソース・依存関係を変更せず、Windowsの一時ディレクトリに
`jtDevMicrobit.js` と `jtSleep.js` をコピーして検証した。

- `@stoprocent/noble` 2.8.0を隔離環境で旧require名へのnpm aliasとして導入した。
  `--omit=optional` でHCI用依存を除外し、`NOBLE_BINDINGS=win` でWinRT経路を指定した。
  aliasやoptional依存除外の本体への適用方法は未決定。
- 校正不要のボタンサービスを使い、V1・V2にはMakeCodeの
  `bluetooth.startButtonService()` を書き込んだ。プロジェクト設定を
  **No Pairing Required** にした後は通常起動だけで検出できた。
  A+Bによるペアリングモード移行やWindowsでのペアリング操作は不要。
  ペアリング不要では近くの第三者も接続可能なため、今回はボタン情報の検証に限定した。
- 隔離コピーではGATT定義の階層・UUID参照と接続完了待ちを修正した。
  広告の後続の名前更新も受信し、対象の広告名を完全一致で指定する。
  通常のread応答を通知として扱わないようにし、購読失敗を明示して、
  切断時は接続・リスナー・取得済み状態を破棄する。HTTPサーバーは起動しない。
- Windows x64のNode.js `24.23.0` と、準備済みのElectron `42.11.18`
  （内蔵Node.js `24.19.0`）で、発見・接続・Aボタンのreadと通知受信を確認した。
  両環境とも同一プロセス内で切断・再接続し、再度通知を受信した。
  押下・解放・長押しの値 `1`・`0`・`2` を確認し、試験は正常終了した。
- V1もV2と同じ隔離コード・依存関係・接続方式で検証した。
  V1・V2それぞれで、Node.jsとElectronの両方によるread・通知・同一プロセス内の
  切断後の再接続が成功した。V1用の分岐やネイティブモジュールの変更は不要だった。
- V1・V2とも、Electron上で通知受信中に電源をOFFにする試験も成功した。
  切断を検出すると通知待ちがエラーで終了し、その後のread・通知取得も明示的に失敗した。
  接続先・サービス・characteristic・取得済み状態を破棄したことも確認した。
  OFFの合図から切断検出まではV1で約7.3秒、V2で約10.8秒だった。
  操作に要した時間を含むため、実際の電源OFFからの検出時間ではない。
  電源ON後は同じElectronプロセス内で新しいクライアントを生成して明示的に再接続し、
  readと押下・解放・長押しの通知が再び成功し、最後に正常終了した。
  自動再接続や、Node.js単体での電源OFF試験は行っていない。
- この試験に向け、隔離コピーでは予期しない切断時にも接続情報・通知リスナー・
  取得済み状態を破棄し、処理中のreadを切断エラーで終了させるよう修正した。
  処理中のread・通知待ちの失敗と古い状態の破棄は模擬テストでも確認した。
- 両環境とも `prebuilds/win32-x64/node.napi.node` を読み込み、
  ローカルでのネイティブコンパイル・Electron向け再ビルド・
  ドライバー変更は行っていない。`ETROBO_*` を外した試験プロセスで動作を確認した。
  配布コードではこれらの環境変数を前提にせず、実行環境の情報を利用する。
- 隔離環境の模擬テスト17件が成功した。配布パッケージでの動作は未検証。
  s3h本体への依存導入・修正反映はまだ行っていない。
  （その後、s3h本体へ組み込み、配布版でもV1・V2の実機動作を確認した。下記「s3h本体への組み込み」
  「Scratch拡張jtV2micro:bitの実装」を参照。）

#### GATT書き込みの隔離実機検証（2026-12-08）

前項と同じ隔離環境・依存関係・接続方式で、GATT書き込みを実機検証した。

- MakeCodeの検証プログラムに `bluetooth.startLEDService()` を追加して
  V1・V2へ書き込み、校正不要のLEDサービスを書き込み対象にした。
  設定は引き続き **No Pairing Required**。
- 隔離コピーの `write()` はread・通知と同様に堅牢化した。closed・エラー時は失敗し、
  5秒でタイムアウトし、切断時は処理中の書き込みも切断エラーで終了する。
  未発見のcharacteristicへの書き込みは数値 `-4989` を返さずエラーにする。
  処理中のread・writeの失敗通知は共通の集合で管理する。模擬テストは22件に増やし、
  全件成功した。
- 検証用の `write.cjs` を追加し、`run.ps1` に `Write`・`ElectronWrite` モードを設けた。
  表示の消灯書き込み、`scrollingDelay`（uint16）の書き込みとread-backによる照合、
  `ledMatrixState`（5バイト）の書き込みとread-backによる照合、`ledText` への
  テキスト書き込みを行い、市松模様とスクロール文字列の表示はボタンAの押下で
  段階ごとに目視確認した。終了時は `scrollingDelay` を元の値へ戻して照合し、
  表示を消灯して切断する。
- V1・V2それぞれで、Windows Node.js `24.23.0` とElectron `42.11.18` の
  計4通り全てが成功した。bindingは `NobleWinrt`、prebuilt読み込み・
  `ETROBO_*` なしの条件も前項と同じ。
- 書き込んだ `scrollingDelay` は切断・再接続後も保持されており、
  書き込みが実機へ反映されたことを別接続からのreadでも確認した。
- 最初の試行では、終了時の消灯書き込みが1回だけ5秒でタイムアウトした。
  原因は未特定で、その後の4回の完走では再現しなかった。切り分け用に
  消灯書き込みへ1回だけの再試行とログを追加している。
- コンソール出力は実行完了までユーザーに見えないため、目視確認は本体表示の変化
  （消灯から市松模様への遷移）を合図にボタンAを押す方式にした。
- 配布パッケージでの動作、`writeWithoutResponse`、長いペイロードの分割は未検証。
  （その後、配布版での書き込み（文字・LED表示）は確認した。`writeWithoutResponse` と
  長いペイロードの分割は未検証のまま。）

#### 磁力計キャリブレーションの隔離実機検証（2026-12-08）

磁力計の校正が必要時に自動で行われるかを、前項と同じ隔離環境で実機検証した。
V2で分析・検証し、その後V1で確認した。実行環境はWindows Node.js `24.23.0` のみで、
Electronでは未検証。

- 検証用の `magneto.cjs` を追加し、`run.ps1` に `Magneto`（読み取りのみ）と
  `MagnetoCalibrate`（校正要求）、各Electron版のモードを設けた。
  `magnetometerBearing` は2バイトのuint16、`magnetometerCalibration` の通知は
  1バイト（0:未要求、1:要求、2:成功、3:失敗）として扱う。
- MakeCodeの検証プログラムに `bluetooth.startMagnetometerService()` を追加した。
  V1ではボタン・LED・磁力計の3サービスを有効にすると本体に `020`（メモリ不足）が
  表示されて起動しなかったため、V1はボタン・磁力計の2サービスに減らした。
  V1で多数のBLEサービスを同時に提供する構成は使えない可能性が高い。
- **BLEからのbearing読み取りでは自動校正は始まらない。** V1・V2とも、未校正時に
  bearingを繰り返し読んでも本体の表示は変わらず、校正の通知も届かなかった。
  ファームウェアのソースの調査でも、BLEのread時に校正を始める処理はなく、
  自動校正はプログラム側で `heading()` を呼んだ場合に限られることを確認した。
- 未校正時のbearingの値はV1とV2で異なる。V2は2バイトの `0` を返し、真北と区別できない。
  V1は0バイトの空の値を返すため、未校正を判別できる。
- V2では、`magnetometerCalibration` に `1` を書き込むと本体で傾けるゲームが始まり、
  完了時に通知 `2` だけが届いた（`1` の通知はない）。完了後はbearingが有効な値を返した。
  校正結果は電源の再投入後と、同じhexの再書き込み後も保持された。
- V1では、BLEから `1` を書き込むと約4秒以内に本体がハングし（LEDが一部点灯したまま停止）、
  接続が切れた。3回試行し、いずれも同じだった。V1はBLEからの校正要求を使えない。
- V1では代わりに、`input.calibrateCompass()` を呼ぶ校正専用のhexを書き込んで本体で校正し、
  BLE用のhexへ書き戻したところ、BLEからbearingが有効な値として読めた。
  校正結果はフラッシュに保存され、**別のhexへの書き換え後も保持される**。
- **noble（WinRT）は、GATT操作の処理中に接続が切れるとプロセスごと異常終了する。**
  V1の校正要求の書き込み後に通知の購読を始めた場合、購読の完了前にV1がハングして
  接続が切れ、プロセスがアクセス違反（`0xC0000005`）で終了した。2回再現した。
  購読を書き込みの前に済ませておくと、同じハングでも切断エラーとして正常に処理された。
  V2で通知待ち中（処理中のGATT操作なし）に電源を抜いた場合も正常に処理された。
- s3hへの反映では次の点を考慮する。
  - 通知の購読は接続直後など、書き込みより前に完了させる。
  - 処理中のGATT操作と相手側の停止・電源断が重なるとs3h全体が落ちるため、
    Bluetooth処理を別プロセスに分離するか、noble側の修正を検討する。
  - V1にはBLEからの校正要求を送らず、本体での校正を案内する。
    V2の未校正判定は値だけではできないため、校正状態の扱いを別途設計する。
- 方針として、置き方による方角の精度にはシステムとして関与しない。
  校正データがどの操作で残るかの網羅的な検証は行わず、未校正などで校正が必要なときに
  ユーザーへ校正を促せればよいものとする。
- Electronでの動作は後日確認する。`writeWithoutResponse` を含む他のGATT操作の処理中の
  切断、`magneto.cjs` の模擬テストは未検証・未実施。
  （その後、s3h（Electron）上のjtV2micro:bitで、V2の校正とV1での本体校正の案内を確認した。
  `writeWithoutResponse` を含む他のGATT操作の処理中の切断と `magneto.cjs` の模擬テストは未実施のまま。）

#### Bluetooth処理のプロセス分離の隔離検証（2026-12-08）

nobleには手を加えず、nobleが異常終了してもs3h本体が終了しない構成を、
前項と同じ隔離環境とElectron `42.11.18`（内蔵Node.js `24.19.0`）で検証した。

- 方針として、nobleを直接修正せず、Bluetooth処理をElectronの
  [`utilityProcess`](https://www.electronjs.org/docs/latest/api/utility-process) で
  起動する専用プロセスへ分離する。nobleと `jtDevMicrobit` を読み込むのはこのプロセスだけとし、
  メインプロセスとは `postMessage` で接続・read・write・通知・切断を要求する。
  GATTのデータはプロセス間を16進文字列で受け渡す。
- 現行の [startup.js](../../repos/s3h/src/startup.js) はmicro:bitを読み込んでいないため、
  s3hへの組み込み時に最初からこの構成で実装する。
- 試作として、専用プロセスの `ble-host.cjs` と、メインプロセス側の `supervisor.cjs` を作成した。
  メインプロセス側は要求ごとのタイムアウト、専用プロセス終了時の処理中の要求の一括失敗、
  専用プロセスが終了した場合だけの再起動を担う。
- 専用プロセス内で `process.crash()` を実行する模擬試験では、終了コード
  `0xC0000005`（実機で観測したアクセス違反と同じ）をメインプロセスが受け取り、
  処理中の要求は専用プロセスの終了エラーで失敗し、メインプロセスは動作を続け、
  再起動した専用プロセスとの通信も成功した。
- 専用プロセス内でnobleは `NobleWinrt` として読み込まれ、V2への接続、
  磁力計データとbearingのreadが成功した。
- 接続が切れたときに処理中だったGATT操作ごとの結果は次のとおり。
  - 処理中の操作なし（通知待ち）: V2の電源断。切断エラーとして正常に処理された。
  - read中: V2でbearingを連続read中に電源断（84回read後）。切断エラーとして正常に処理され、
    専用プロセスを再起動せずに再接続できた。
  - 購読（CCCDへの書き込み）中: V1のハングによる切断で、プロセスがアクセス違反で終了した（2回）。
- V1のハングは、校正要求後のどの時点で止まるかが毎回異なり（表示途中、TILTのスクロール後の
  ゲーム開始時など）、購読中の切断は再現性が低い。専用プロセスでの実際のアクセス違反は
  再現できなかったが、模擬試験で同じ終了コードによる分離を確認しており、十分と判断した。
- s3hへの反映では、購読を接続直後など書き込みより前に完了させ、専用プロセスの終了時は
  Scratch側へ切断を通知し、間隔を空けて専用プロセスを再起動する。
- 配布フォルダー（ASARなし）での `utilityProcess` 起動、`jtScratch start s3h` での動作、
  Scratch側への切断通知と再接続の流れは未検証。
  （その後、下記「s3h本体への組み込み」以降で、ソース実行と配布フォルダーの両方で確認した。）

#### s3h本体への組み込み（2026-12-08）

隔離環境での検証結果をs3h本体へ反映し、ソース実行と配布フォルダーの両方で実機を確認した。
デバイス制御をs3hが集中的に担う [readme_jtDevice.md](../../repos/s3h/src/jtDevice/readme_jtDevice.md)
の構想は未実装のため、今回はBLEの中継に限定し、値の意味の解釈はScratch側で行う分担とした。
この分担は暫定で、将来s3h側へ移せるよう、BLEホストには値の解釈を含めていない。

- [jtDevBLE.js](../../repos/s3h/src/jtDevice/jtDevBLE.js) を白紙から書き直し、
  `utilityProcess` で動くBLEホストとした。nobleを読み込むのはこのプロセスだけで、
  同時に接続するmicro:bitは1台とする。接続時はサービス探索の完了を待ち、
  notify・indicateに対応するcharacteristicをすべて購読してから成功を返す。
  スキャンと接続は同時に実行しない。
- メインプロセス側の監視役として [jtDevBLEHost.js](../../repos/s3h/src/jtDevice/jtDevBLEHost.js)
  を追加した。最初のmicro:bit要求でBLEホストを起動し、要求ごとのタイムアウト、
  BLEホスト終了時の処理中要求の一括失敗と切断通知、1・2・5・10秒の間隔での再起動を担う。
  BLEホストの標準出力・標準エラーはパイプで受け取り、`[BLE]` を付けてログに出す
  （`stdio: 'inherit'` では `jtScratch start s3h` のターミナルに表示されなかった）。
- [jtDevMicrobit.js](../../repos/s3h/src/jtDevice/jtDevMicrobit.js) は隔離環境で検証した版に
  置き換え、探索完了の判定、`subscribe()` の分離、通知・切断のコールバックを追加し、
  HTTPサーバーとテストの自動実行を削除した。
- [jtWebSockRepeater.js](../../repos/s3h/src/jtWebSockRepeater.js) に `microbit` ターゲットを追加した。
  Telloのシーケンサーを通さずに即時処理する。命令は `scan [秒]`、`connect <広告名>`、
  `disconnect`、`status`、`read <characteristic>`、`write <characteristic> <16進>`、
  `notified <characteristic>`（最後に届いた通知の16進、未受信なら空文字列）で、
  GATTの値は16進文字列のまま中継する。最後のクライアントが切断した場合と
  WebSocketサーバーの終了時はmicro:bitも切断する。
- `package.json` に `"@abandonware/noble": "npm:@stoprocent/noble@2.8.0"` を追加した。
  BLEホストはWindowsでは `NOBLE_BINDINGS=win` で起動する。
- nobleのoptionalなHCI用依存関係は一切使わない方針とし、`jtScratch install` で
  s3hを `--omit=optional` でインストールするよう変更した。npmは特定のoptional依存関係だけを
  除外できないため、Electronダウンロード時のプロキシ対応（`global-agent`、`undici`）や
  Squirrel用の署名（`@electron/windows-sign`）なども導入されない。
  `package-lock.json` にはHCIがoptionalとして記録されるが、インストールはされない。
- 学内ネットワークのUTMがHTTPSを検査する場合があり、WSL側がその証明書を信頼していなかったため、
  Linuxの `nvm install` が失敗した。Windowsの証明書ストアにあるUTMのルート証明書
  （SHA-1 `D1E88C04E83772A7E82C5C47D5F0527B05A07B18`）をWSLのシステムに登録して解消した。
  Windows側のnpmとNode.jsは影響を受けなかった。
- 模擬テストを追加した（jtDevMicrobit 25件、BLEホスト11件、監視役9件、WSRのmicro:bit向け5件）。
  s3hのJavaScriptテストはWindows Node.jsで102件、Pythonの回帰テストは17件が成功した。
  Linux Node.jsでは既存の `test_wifi_arp.js` の1件がWindows依存のため失敗する。
- `jtScratch start s3h` とWebSocketのテスト用クライアントでV2を検証し、スキャン、接続、
  方角とボタンAのread、`ledText` へのwrite、不正な16進のエラー、ボタンAの通知
  （押下・解放・長押し）、切断が成功した。
- 接続中に電源を抜くと、約4秒で処理中のreadが切断エラーになり、`status` が未接続になった。
  BLEホストは終了せず、電源を戻した後の `connect` で再接続できた。電源が戻るまでの
  `connect` はスキャンを続けて待つため、s3hのログでは要求の受け付けから完了まで時間が空く。
- `jtScratch build dist` が成功した。electron-builderはnobleをソースからビルドせず
  （`buildFromSource=false`）、`noble/build/Release/.forge-meta` を作成しただけで、
  配布フォルダーにはWinRT用の `prebuilds/win32-x64/node.napi.node` が含まれ、HCIは含まれない。
  配布版の `jtS3H.exe` でも、ASARなしの構成でBLEホストが起動し、V2とのスキャン・接続・
  read・write・切断が成功した。
- 接続時に購読する `magnetometerData`・`magnetometerBearing` は通知の頻度が高く、
  接続中はBLEホストからメインプロセスへメッセージが流れ続ける。Scratch拡張の実装後も
  購読対象の絞り込みや通知の間引きは行っておらず、引き続き検討課題とする。
- [jtDevREST.js](../../repos/s3h/src/jtDevice/jtDevREST.js) は使われなくなったが、
  jtDeviceの構想が未実装のため変更していない。

#### Scratch拡張jtV2micro:bitの実装（2026-12-08〜09）

scratch-editorの
[jtV2micro:bit](../../repos/scratch-editor/packages/scratch-vm/src/extensions/scratch3_jtv2microbit/index.js)
にあったMesh関連のブロックを、s3hの `microbit` ターゲットを使うmicro:bitのブロックに置き換えた。
s3hは16進文字列を中継し、拡張が値を解釈する暫定の分担に従う。ブロックの表示文はjtTelloと同様に
日本語で直接記述した。

- 第1段階のブロックは、接続（micro:bitに表示される5文字の名前、例 `pogot` を指定し、
  `BBC micro:bit [pogot]` に補完する。接続待ちは60秒）、切断、接続状態、ボタンのハットと
  真偽値（A・B・どれか）、文字表示（`ledText`、印字可能なASCIIで20バイトまで）、
  LEDマトリクス表示と消去（`ledMatrixState`）、方角、コンパスの校正、最後の返答とした。
- 接続後に `modelNumberString` を読み、V1・V2を判別する。s3hは通知をScratchへ送らないため、
  拡張は接続中にボタンの最新通知を100msごと、接続状態を1秒ごとに問い合わせる。
  s3h側で切断された場合と、helperのWebSocketが再接続された場合は、micro:bitの状態を破棄する。
- 方角の値ブロックは、ステージのモニターに表示すると毎フレーム評価される。応答待ちの要求を共有し、
  取得した値を100ms再利用して、s3hへの問い合わせを毎秒10回程度に抑えた。
  校正前の方角は、V1では空の値、V2では0が返るため、空の値のときだけ校正を促す。
- 校正はV2だけBluetoothで行う。s3hに追加した `forget <characteristic>` で前回の通知を消してから
  `magnetometerCalibration` に1を書き込み、完了（2）または失敗（3）の通知を最大180秒待つ。
  V1は書き込みでハングするため送信せず、本体で校正するよう案内する。
- MakeCodeのプログラムで必要なBluetoothサービスを開始していない場合は、s3hの
  `Characteristic not ready` を日本語の案内に置き換えて返答に表示する。
- ボタンのハットブロックは、既定の条件監視型（`isEdgeActivated`）では、置いただけで
  VMが毎フレーム条件を確認するスレッドを起動するため、緑の旗が実行中を示し続けた。
  組み込みの「[タイマー] > 10 のとき」も同じ動作である。ボタンの操作はキー操作と同等のため、
  `isEdgeActivated: false` のイベント型とし、ポーリングで「離れている→押された」の変化を
  検出したときに `runtime.startHats` で該当ボタンと「どれか」のハットを起動する。
  起動するハットをメニューの値で絞り込むため、ハットのメニューは値ブロックを受け付けない。
  ハットのクリックでもスクリプトを実行できる。ボタンの状態は100msごとに読むため、
  それより短い押下は取りこぼす場合がある。
- s3hは、拡張が繰り返し送る `notified`・`status` と成功した `read` の要求をログに出さないようにした。
  失敗したmicro:bitの命令は従来どおりログに出る。
- 統合テストのjtTelloの期待値が、接続タイムアウトを90秒に延ばした変更（`8083f4127`）に
  追従していなかったため修正した。VMの統合テストは起動中の実際のs3h（ポート5963）に
  接続すると終了せずタイムアウトするため、s3hを停止した状態で実行する。
- 実機のV2で、`jtScratch start editor`（ブラウザ）と `jtScratch start s3h` を使い、
  接続とV2の判別、ボタン、文字・LED表示、方角とモニターでの追従、校正、ログが流れないこと、
  イベント型のハット（置いただけで緑の旗が反応しない、押下ごとに1回起動、B・どれか、クリック実行）
  を確認した。
- 確認中に、`jtScratch start s3h` をCtrl+Cで止めてもs3hがタスクトレイに残る問題が見つかった。
  Ctrl+Cで監視用のPowerShellが先に終了すると、停止処理は起動ごとのトークンを持つプロセスを
  見つけられず、Ctrl+Cを受け取らないElectronが残っていた。Electronの起動引数にもトークンを付け、
  [windows-stop.ps1](../../scripts/windows-stop.ps1) がトークン付きのElectronも停止するよう修正し、
  実環境でCtrl+C後にs3hのプロセスが残らないことを確認した。
- テストは、VMのjtV2micro:bitのユニットテスト（模擬helper）と統合テスト、
  s3hのJavaScriptテスト103件、jtScratchの回帰テスト48件が成功した。
- 実機のV1でも、`jtScratch start editor`（ブラウザ）と `jtScratch start s3h` を使って確認した
  （2026-12-09）。V1は3サービスで `020` になるため、2つのプログラムに分けた。
  - ボタン・磁力計のプログラム: 接続とV1の判別、ボタン、未校正時の方角（値は空で、
    「micro:bitからの返答」に校正を促す案内）、校正ブロックでの本体での校正の案内、
    LEDサービスがない状態での文字・LED表示の案内、切断を確認した。
  - ボタン・LEDのプログラム: V1で起動し、文字表示、LEDマトリクス表示、消去を確認した。
- ブロックと返答の表記は「方位磁針」から「コンパス」に統一した。
- 未検証の項目は、配布版（`jtScratch build dist`）での拡張の動作と、
  Scratch Desktop上での動作である。加速度、温度、端子などのブロックは第2段階で追加する。
  （その後、2026-12-09に配布版のDesktopでV1・V2の実機動作を確認した。第2段階のブロックは
  今回の移行作業では取り下げた。）

#### 現状と残る課題

- [startup.js](../../repos/s3h/src/startup.js) は `jtWebSockRepeater` と、BLEホストの監視役を生成する。
  mBlock向け分岐の `mblock_mod` は `false` のままで、旧BLE/RESTは復旧していない。
- jtV2micro:bitの第1段階のブロックは、`jtScratch start`（ブラウザ）と配布版（Desktop）の両方で、
  V1・V2の実機で確認した（2026-12-09）。加速度、温度、端子などの第2段階のブロックは、
  今回の移行作業では取り下げた。値の解釈は暫定的にScratch側で行っており、
  readme_jtDevice.mdの構想に沿ってs3h側へ移すかは今後検討する。
- s3hは通知をScratchへ送らず、拡張がポーリングしている。通知の送信（push）を実装すれば、
  ボタンの取りこぼしと問い合わせの量を減らせる。

#### 候補の比較

| 候補 | 利点 | 制約・未確認事項 |
|---|---|---|
| 無効のまま保留 | 現在のインストール・起動に影響を加えない。 | 旧BLE/RESTは利用できない。利用者・対象機器・必要な機能を確認してから復旧要否を決める。 |
| [`@abandonware/noble` 1.9.2-26](https://registry.npmjs.org/@abandonware%2fnoble/1.9.2-26) | 旧コードと同じAPI系統。MIT。公開版の[Windows binding選択コード](https://unpkg.com/@abandonware/noble@1.9.2-26/lib/resolve-bindings.js)は通常、Windows 10 build 15063以降でWinRTを選ぶ。 | HCIを強制する環境変数や古いWindowsでは別経路になる。以前のnpm失敗はHCI依存のビルドとnoble本体のビルドを含み、実行時にHCIが必須だったことを意味しない。WinRTでの動作、Node 24・Electron 42と配布物は未検証。 |
| [`@stoprocent/noble` 2.8.0](https://registry.npmjs.org/@stoprocent%2fnoble/2.8.0) | nobleのfork、MIT。[公開版のREADME](https://unpkg.com/@stoprocent/noble@2.8.0/README.md)はイベント・コールバックとPromise API、Windows bindingの改良を説明する。公開版の[選択コード](https://unpkg.com/@stoprocent/noble@2.8.0/lib/resolve-bindings.js)も通常はWindows 10 build 15063以降でWindows bindingを選ぶ。 | 旧コードとの完全互換は未確認。Windows bindingでもネイティブモジュールが必要。OS・環境変数・bindingの選択によりHCIに切り替わり得る。Node/Electron・実機・配布の検証が必要。 |
| Electronの[Web Bluetooth](https://www.electronjs.org/docs/latest/tutorial/devices) | Electronに組み込まれた仕組みを利用し、nobleへの直接依存を避けられる。 | renderer、デバイス選択・権限処理とmain側へのIPCが必要。Web Bluetoothの `requestDevice` は[secure contextとユーザー操作](https://developer.chrome.com/docs/capabilities/bluetooth)を要し、名前フィルター時には利用するサービスの指定も必要。非表示ウィンドウ・トレイ主体の現行s3hでの操作設計やElectron 42の動作は未検証。 |
| Node.js用 [`webbluetooth` 7.1.1](https://registry.npmjs.org/webbluetooth/7.1.1) | [公開資料](https://github.com/thegecko/webbluetooth-rs)ではRustのbtleplugとnapi-rsを使用し、Windows向けネイティブバイナリを別パッケージで提供する。ライブラリー本体はMIT。 | nobleとはAPIが異なり、旧コードの書き換えが必要。対象バージョンの依存物・配布ライセンス、ペアリング、Node/Electronと実機の互換性は未検証。旧 `webbluetooth` のバージョンごとは依存ライブラリーのライセンスが異なるため混同しない。 |
| Windowsの[WinRT GATT API](https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/gatt-client)を直接利用 | Windows標準スタックを使う方式を自分たちで制御できる。 | ネイティブモジュールまたは別ヘルパーの実装・配布・保守が必要。非パッケージアプリでの権限、ペアリング、配布条件も要検証。ライブラリー利用より工数が大きい。 |
| nobleのHCI＋対応USBアダプター | 標準スタックとは異なる経路を使う選択肢。 | 対応アダプターやWinUSBなどの準備が必要となり得る。ドライバー変更はWindowsの他のBluetooth機能に影響し得るため、既存アダプターへの自動適用はしない。 |

両noble公開版は `node-gyp-build` を使い、HCI socketをoptional dependencyとして
指定する。Windows bindingを選んでもnpm導入時にHCI依存の取得・ビルドが試みられる
可能性があるため、実際に何がインストールされ、何が必要かをログで確認する。
ビルド済みバイナリが利用できない場合、Windowsでのソースビルドには通常Pythonと
Visual C++環境が必要で、[node-gypの現行条件](https://github.com/nodejs/node-gyp#on-windows)
を確認する。READMEに古い `windows-build-tools` の案内があっても、そのまま
採用しない。Node-APIはABI互換性の助けになるが、ネイティブ依存すべての
Electron互換性を保証しない。[Electronの説明](https://www.electronjs.org/docs/latest/tutorial/using-native-node-modules)
も参照し、開発起動とelectron-builderによる配布物の両方を確認する。

#### 提案と検証順序

1. **復旧の要否を先に確認する。** 対象のmicro:bitの版・ファームウェア・利用する
   GATTサービス、mBlock/旧RESTクライアントの有無、選択・ペアリング方法を決める。
   [micro:bitのBluetoothサービス](https://makecode.microbit.org/reference/bluetooth)
   はファームウェア側の設定やペアリングに依存する。現行のMesh拡張があるだけでは
   BLE復旧の必要性は判断できない。
2. 旧BLE/RESTの継続が必要なら、**Windows標準スタックを使う
   `@stoprocent/noble` を第一検証候補**とし、同じ条件で
   `@abandonware/noble` のWinRT経路も比較する。前者は公開版にWindows bindingの
   改良と新しいAPIの説明があり、旧nobleのイベントAPIにも近い。ただし互換性や
   保守性が実証されたわけではなく、結果次第で旧パッケージを採用してもよい。
   `webbluetooth` とElectron Web BluetoothはAPI・操作設計を変更できる場合の
   代替とする。いずれも採用は未決定。
3. ユーザーの確認後、既存環境やリポジトリを変更しない隔離環境で、使用する
   Windows・Node.js・Electron・アーキテクチャを固定し、依存導入ログと選択された
   bindingを確認する。Windows標準ドライバーのまま発見・接続・GATTのread/write/
   notification・ペアリング・切断・再接続を検証する。対象ファームウェアにない
   機能は区別して記録する。USBドライバーの変更は別途確認する。
4. 旧クライアントとの互換性を決めたうえで、起動経路、終了処理、RESTの公開範囲と
   失敗時の応答を設計・テストする。Bluetoothがなくても通常のs3h起動やMesh・Telloに
   影響しない構成とし、要求失敗を明示する。
5. 開発起動と配布フォルダーの双方で実機通信、停止・再起動、アダプター無効時と
   機器不在時の挙動を確認する。Windows標準Bluetoothの他の利用への影響と、
   他者への再配布時の依存物・ライセンス条件も確認する。Linux対応は後で検討する。

**対応結果（2026-12-09）:** 上記の提案に対し、実際には次のように対応した。

1. **復旧の要否:** 対象はmicro:bit V1・V2とし、MakeCodeで開始したBluetoothサービスを
   **No Pairing Required** の設定で使った。旧mBlock/RESTクライアント向けのBLE/RESTは復旧せず、
   jtS3Hの `microbit` ターゲットとScratch拡張jtV2micro:bitによる新しい経路とした。
   旧mBlock/RESTは今回は復旧していない。
2. **ライブラリーの選定:** 第一検証候補の `@stoprocent/noble` 2.8.0を採用し、
   `@abandonware/noble` の別名として導入した。隔離検証で問題がなかったため、
   `@abandonware/noble` のWinRT経路との比較は行っていない。
3. **隔離検証:** 既存環境を変更しない隔離環境で、Windows Node.js・Electronを固定し、
   WinRTのWindows binding（HCI用依存なし）で発見・接続・GATTのread/write/notification・
   切断・再接続を検証した。No Pairing Requiredのため、ペアリングは検証の対象外とした。
   USBドライバーの変更は行っていない。
4. **旧クライアントとの互換性と構成:** 旧RESTは対象外とした。BLE処理を `utilityProcess` の
   BLEホストに分離し、nobleが異常終了してもs3h本体やMesh・Telloが動き続け、
   要求の失敗と切断が通知される構成にした。
5. **実機・配布の確認:** `jtScratch start s3h`（ソース実行）と配布版の両方で、V1・V2の実機通信、
   停止・再起動、通信中の電源断からの再接続を確認した。次の項目は未確認のまま残る。
   - Bluetoothアダプターが無効な場合・ない場合の動作
   - Windowsの他のBluetooth機器の利用への影響
   - 他者への再配布時の依存物・ライセンス条件
   - No Pairing Requiredでは近くの第三者も接続できるため、授業などで使う際の運用上の注意
   - Linux対応

### WebSocket

[jtWebSockRepeater.js](../../repos/s3h/src/jtWebSockRepeater.js) は `ws` 8のテキストをUTF-8で文字列に変換する。バイナリはログを出して無視し、サーバー終了時は既存接続も切断する。Windowsの実s3hで要求・応答、バイナリ無視と接続中の終了を確認した。Mesh通知は模擬接続で検証し、ユーザーがjtMeshの動作を確認した。Tello実機の接続・コマンド応答・電源再投入後の再接続も確認した。

複数のeditor接続のうち1本が閉じると共有の接続状態が無効になり、
残る接続からの要求までキューで停止する不具合を修正した。現在は残存するOPEN接続で
接続状態を判断し、要求の実行・応答は要求元ソケットの状態で判断する。
切断済みソケットの待機要求はログを出して破棄し、UDP・ffplayの後始末は
最後のクライアントが切断したときに行う。本番の要求ループを動かす回帰テストで、
新旧どちらの接続を閉じても残る接続が応答することと、切断済み要求の破棄を確認した。

### Scratch VMとs3hの通信

調査日: 2026年12月2日。[helper.js](../../repos/scratch-editor/packages/scratch-vm/src/io/helper.js) と
[jtWebSockRepeater.js](../../repos/s3h/src/jtWebSockRepeater.js) を照合した。s3hは上記の `1607130`、
helperはscratch-editorの `d903cd9ec` 時点。以下の表は調査当時の実装と検討案であり、
現在の実装とは異なる箇所がある。

その後、helperの再接続と要求のタイムアウト処理を実装し、Meshの状態破棄に対応した。
Windowsでeditorとs3hを接続し、jtMeshのホスト開始・終了を確認した。
2026年12月7日にはTello実機で接続、電源OFF中の失敗判定、電源再投入後の再接続を
確認した。別端末とのMesh通信や、その他のタイムアウト・失敗条件は引き続き検証が必要。

#### 通信形式と処理

| 項目 | 調査時の仕様・実装 | 推奨する方向 |
|---|---|---|
| 接続先 | helperは生成時に `ws://localhost:5963/jtS3H` へ接続を試みる。s3hの起動設定もポート5963。サーバーはパスを指定していない。 | 既存接続先を維持する。パスや接続先を変更する場合は両端の互換性を確認する。 |
| 要求 | テキスト `commID:target:type:command`。s3hは先頭3区切り以降を再結合するため、command内の `:` は保持される。 | 既存形式を維持し、不正な形式の扱いを両端で明確にする。別形式への移行は互換性・バージョン交渉を検討する。 |
| 通常の応答 | s3hは要求元のソケットにJSON `{commID, result, message}` を返す。helperは `commID` で照合し、応答オブジェクトを返す。 | フィールドと既存の成功時の返り値を維持し、識別・妥当性確認をテストする。 |
| 実行順 | `async` と `broadcast` は即時処理。それ以外はキューで順次処理され、`status` もキューに入る。 | 種類ごとの順序と並行性を明文化する。タイムアウトにはキュー待ちも含まれることを考慮する。 |
| 即時処理の応答 | `async` と `broadcast` も処理後に応答を返す。`async` は「応答なし」を意味しない。 | 応答を待つ／待たない条件を明確にし、遅延応答も含めて検証する。 |
| s3hからの通知 | Mesh受信は `commID: -1` と `message`, `key`, `value` を送る。helperはbroadcastを開始し、sensor-updateを保存する。`commID: 0` は通知としてログ出力のみ。 | 要求への応答と通知を区別して保持し、既存のMesh通知の動作を維持する。 |
| 応答時間 | s3hのTello応答待ちは既定で約10秒。これにキュー待ちや接続処理が加わり得る。 | 接続待ちと要求応答待ちを区別し、処理・キュー待ちを考慮した値を決める。 |
| 複数クライアント | 通常応答は要求元ソケットを使うが、接続状態とMesh通知先は共有され、最後に接続したソケットが使われる。いずれかの切断でも共有状態が変更される。 | 単一クライアント前提を明示するか、接続ごとの状態・通知先を管理する。複数VMとの組み合わせを検証する。 |
| 命令の再送 | タイムアウトや切断でs3h側の送信済み命令は取り消されない。 | 実行済みか不明な命令を自動再送しない。必要なら命令IDによる重複排除や取消を両端で設計する。 |
| ログ | helperとs3hは命令をログに出力する。Wi-Fi設定命令にはパスワードが含まれ得る。 | 接続先や失敗理由は残し、認証情報を記録しないよう両端のログを見直す。 |

#### helper APIと互換性

| API・項目 | 調査時の仕様・問題 | 推奨する方向 |
|---|---|---|
| `open(param)` | 接続成功で `true`、失敗・5秒のタイムアウトで `false`。接続中は同じPromiseを返し、接続済みの場合は成功を返す。この場合、新しい `param` は反映されない。 | 成否を明確にしつつ、旧実装と異なる接続中・接続済みでの引数の扱いについて互換性を確認する。 |
| `waitReadyState()` | 自分では接続を開始せず、最大5秒待ち、接続状態を真偽値で返す。 | メソッドと戻り値を維持する。接続前・接続中・失敗時の挙動を回帰テストする。 |
| `request(message, target, type, timeout)` | 既定値は順に `command`, `module`, `sync`, `null`。timeout省略時は通常10000ms、`async`・`broadcast`・`status` は1msと設定される。 | 引数と成功時の応答形式を維持する。既定値、明示したtimeout、計測開始点を決め、利用側への影響を確認する。 |
| タイムアウトの実際 | カウンターの減算は一致応答が見つかった場合にしか実行されない。応答がないと、設定した値にかかわらず待ち続ける。 | 実時間で期限を管理し、無応答や切断でも待機を終了する。期限の有効化は従来動作との差として扱う。 |
| 接続・送信失敗 | ソケットがない場合の参照や送信失敗が発生すると、内部でログ出力しても外側のPromiseが未完了になり得る。 | 原因を通知し、Promiseを確実に完了させる。未送信時の再接続と送信後の再送を区別する。 |
| 失敗時の戻り値 | 旧コードはtimeout時に `false` を返す意図だが、その経路は実質到達できない。一方、配置済みの拡張コードは応答オブジェクトの `result` や `message` を参照する。 | `false` を維持する案とエラー応答・例外を用いる案を比較し、拡張側を含めて決定する。黙って成功扱いしない。 |
| `responseBuffer`, `getResponse(id)`, `clearResponseBuffer()` | 応答を配列に保存し、`getResponse` は一致分を取り出す。空バッファでは `null`、バッファが非空で一致なしなら空配列。 | 公開済みの挙動を不用意に変更しない。遅延応答、重複応答、消費・破棄方針を定め、未処理データの蓄積を防ぐ。 |
| `onBroadcast`, `onChangeVariable` | 接続中のみMeshへ送信する。切断時は最後に接続を試みたURLをログに残す。 | 既存動作とログ情報を維持し、送信失敗時の通知方法を検討する。 |

#### 残る問題と検証

- `request()` は無応答や切断時に待機を終了し `false` を返す。既定の1ms/10秒と拡張側の明示的な `1000ms` が、s3hのキュー待ちやデバイス応答に適切か引き続き確認する。
- jtMesh・jtV2micro:bitは `false` を失敗応答に変換する。jtTelloもhelperの `false` を明示的な失敗応答に変換し、`addDevice` が失敗した場合は続く `connect` を送らないよう修正した。jtTelloの接続要求の期限は90秒とし、その他の要求の期限は変更していない。jtHTTPはhelperの `request()` を呼び出していない。
- jtHTTPは `nets` を標準の `fetch` に置き換え、生成時の外部URLへのテスト通信を削除した。VMの組み込み拡張として登録したが、旧版との互換性や実際のHTTP通信は未検証。jtV2micro:bitは当初旧コードのままVMへ登録し、Mesh関連のブロックと処理を持っていたが、その後jtS3Hの `microbit` ターゲットを使うmicro:bitのブロックに置き換えた（「Scratch拡張jtV2micro:bitの実装」を参照）。
- jtHTTPとjtMeshは同じ画像URLを選択キーに使っていたため、jtMeshの選択時にもjtHTTPが
  選ばれ、読み込みに失敗していた。jtHTTP用の画像を別パスに用意し、見た目は変えずに
  ビルド後のURLを分けた。ブラウザテストでjtMeshのブロック追加を確認し、DesktopとjtS3Hも
  再ビルドした。ユーザーは配布版でブロックの追加、Host Mesh、Stop Hosting or Leave Mesh、
  IP Addressの動作を確認した。別端末との通信は未検証。jtHTTPの実際の通信は未検証。
- jtMesh・jtV2micro:bitはVMの組み込み拡張として登録し、模擬応答でコマンドを検証した。テスト時に両拡張の `categoryName` の英語翻訳不足の警告が出たため、実際のGUIでの翻訳表示も確認する。
- jtTelloをVMの組み込み拡張として登録し、接続・バッテリー取得・状態取得を模擬応答で検証した。その後、Windowsのeditorとs3hからTello実機への接続、SDKの `command`・バッテリー取得、電源OFF中の失敗判定と電源再投入後の再接続を確認した。飛行操作や、今回の修正を反映した配布物でのTello実機試験は未実施。
- 旧VMパッチに従い、VMをcentral-dispatchの `vm` サービスへ登録し、`VM_CALL` イベントの受信時にログを出力する処理を移植した。ログは旧パッチの `console.log` ではなく既存の `log.info` を使い、出力形式は異なる。今回の拡張・helper・s3h内には利用箇所が見つからず、追加された本来の目的や外部コードからの利用有無は未確認。登録するとdispatch参加WorkerからVMのメソッドを呼び出せるほか、同じdispatchに複数VMを生成すると最後に登録したVMで上書きされるため、影響範囲の確認が必要。
- VMパッチの `runtime.js` 部分を参考にhelperを登録した。拡張機能の使用有無にかかわらず、Runtime生成時にjtS3HへのWebSocket接続が試行される。Runtimeの `dispose()` はプロジェクトを初期状態に戻す処理であり、現在はhelperの接続を閉じない。接続開始・終了のタイミングは既存動作との互換性を考慮して検討する。
- VMパッチの `scratch3_event.js` 部分は、メッセージ送信と送信して待つ処理の先頭でMeshへ通知する。送信して待つ処理は待機中に繰り返し呼ばれるため、パッチをそのまま適用すると同じメッセージが複数回通知され得る。移植時は通知をブロック実行ごとに1回とし、Scratch側に対応するメッセージが見つからない場合もMeshへ通知する旧パッチの動作を維持した。
- VMパッチの `variable.js` 部分は、`value` の代入時にcentral-dispatchのRuntimeへ通知する。移植時は変数の所有Runtimeへ通知するよう変更した。`value` の列挙・JSON表現は維持したが、プロパティ記述子はデータプロパティからアクセサに変わる。プロジェクト読込や変数の複製時の代入も通知し、リストの `push` や `splice` などは通知しない旧パッチの動作を維持した。
- s3h側ではTelloの `error` 応答を判定した後に `result = true` を設定する経路がある。実際の成功・失敗判定を見直す。
- s3hのMesh受信はTCP受信データをそのまま1フレームとして解析し、空白区切りで値を分割する。分割・連結受信や空白を含む値を検証する。
- helperの不正JSON処理、複数要求・順不同応答、遅延応答、切断・再接続、複数VMの独立性を確認する。
- 既存helperにはlintエラーが残る。段階的に修正し、APIや通信の変更と書式変更を区別する。
- 単体テストでは模擬WebSocketを使用する。Windowsでeditorとs3hのMeshホスト開始・終了とTello実機の接続・再接続を確認した。別端末とのMesh通信は未検証。

#### 変数通知の移植に向けた調査

| 項目 | 旧パッチの動作 | 移植時の対応・残課題 |
|---|---|---|
| 通知先 | 旧パッチは代入時にcentral-dispatchの `runtime` を使う。通常のVM生成時にはRuntimeが登録されるが、Runtimeを直接生成するテスト・読込処理では登録されない場合がある。未登録時の代入はエラーになり得て、複数VMでは最後に登録されたRuntimeを使う。 | Targetや読込処理で生成する変数に所有Runtimeを関連付け、そのhelperへ通知する。Runtimeを指定しない単独の `Variable` は通知せずに値を変更できる。後からTargetに配置する変数への関連付けは未対応。 |
| `value` の公開形 | 旧パッチ適用前は各インスタンスの列挙可能なデータプロパティ。旧パッチではプロトタイプのgetter/setterと列挙可能な `_value` に変わる。 | インスタンス自身の列挙可能なgetter/setterにし、内部値を列挙しないことで `Object.keys()` と `JSON.stringify()` の結果を維持した。ただしデータプロパティがアクセサに変わるため、プロパティ記述子は異なる。 |
| 通知される代入 | 変数ブロックやクラウド更新だけでなく、プロジェクト読込・変数複製・外部からの `value` 代入も通知する。コンストラクター内の初期値は通知しない。 | 所有Runtimeが関連付けられた変数では旧パッチと同様に通知する。読込・複製・直接代入を模擬テストで確認した。 |
| リスト | リスト全体の代入を通知するが、要素の追加・削除・変更など配列の直接操作は通知しない。 | 旧パッチの動作を維持した。全操作を通知する場合は追加の設計と互換性確認が必要。 |
| 変更箇所を限定する案 | 変数ブロックなど代入元で明示的に通知すれば、`value` のデータプロパティを維持できる。 | 外部からの直接代入を捕捉できないため採用しなかった。 |

外部コードが独自に生成・配置する変数の扱いと、helperの受信処理がcentral-dispatchのRuntimeを参照する問題は別途確認する。

### Wi-FiとWindowsの文字コード

[jtWiFi.js](../../repos/s3h/src/jtWiFi.js) から `wifi-control` の利用を削除し、`node_modules` を手修正させる旧説明も撤去した。文字化けを防ぐ責務は [jtShell.js](../../repos/s3h/src/jtShell.js) が担い、文字コード対応の方針を決める際は事前にユーザーに確認する。ARPとpingの手修正は不要としたが、生出力の制約は上記を参照。

#### wifi-controlからWindows向け実装への移行

`wifi-control` の最新版2.0.1は2017年公開で、更新だけでは
上記の課題を解決できないため、次の方針で実装した。

- Windowsでは `wifi-control` と `WlanScan.exe` の使用をやめ、
  [WiFiManager](https://github.com/calanchenlins/WiFiManager) と `netsh` を
  [jtShell.js](../../repos/s3h/src/jtShell.js) から呼び出す。
- Windows以外ではWi-Fiに関するすべての操作を失敗させ、未対応であることを通知する。
  `wifi-control` や各OSのコマンドへフォールバックしない。
- `wifi-control` と `sync-exec` は直接依存から削除済み。
- 以下のLinux・macOSの調査は将来の検討用に残すが、今回の対応には含めない。

外部アプリのローカル実行準備として、`ETROBO_OS=win` の `jtScratch install` はWiFiManagerのWindows x64版を
未取得時にGitHubのlatest releaseから取得し、SHA-256を確認して
`s3h/packages/WiFiManager` に展開する。取得済みのものは更新せず、
`asset/WiFiManager.exe` にコピーする。配布時には `packages/` 全体を含め、
MITライセンスと著作権表示を残す。ffplayはGyanの最新release essentialsのSHA-256を検証する。
各パッケージは再利用し、実行ファイルをassetへコピーする。Windows以外では取得しない。
出力はローカル実行用であり、他者への再配布時は各ライセンスと対応ソースの条件を別途確認する。

2026年12月8日にZadigの同梱をやめた。

2026年12月7日に未使用の `asset/WlanScan.exe` を削除してGitの追跡対象から外し、
`.gitignore` に再追加防止ルールを加えた。READMEの旧説明もWiFiManagerの説明に更新した
（s3h `97679d5`）。この時点のs3hにはGit追跡中の実行ファイル・ネイティブバイナリはない。
従来必要だった依存パッケージの手修正と実行ファイルのGit同梱は不要な構成としたが、
配布物には自動取得した実行ファイルとライセンスを引き続き含める。
新規クローンから手修正なしでインストール・ビルドを再現する最終確認は未実施。

##### Tello実機による追加検証（2026-12-07）

対象の修正はs3h `92b2dac` とscratch-editor `8083f4127`。
日本語Windows環境で、ユーザーが以下の4項目をすべて通過したと報告した。
接続時間についても実用的な範囲であることを確認した。

1. 接続ブロックを1回実行し、SDKの `command` とバッテリー取得が成功する。
2. Telloの電源をOFFにすると、`isAlive` が `false` になる。
3. 電源OFF中の接続要求は成功扱いにならず、失敗する。
4. Telloの電源を再投入し、editorとs3hを再起動せずに再接続できる。

接続前と待機中にSSIDを更新し、古いIP・ホスト情報を破棄するよう修正した。
ホスト確認は最大45秒まで再試行し、ARPキャッシュがあってもping成功を必要とする。
Telloとの切断時はUDPソケット・受信状態・ffplayを破棄し、UDP bindの失敗を成功扱いしない。
上記のWebSocket複数クライアント切断の修正後に、4項目の実機再試験が成功した。
editorの重複接続を避けるため、`jtScratch start editor` のブラウザ自動起動も撤去した
（jtScratch `eb7cb99`）。コンパイル後に表示URLを手動で開き、既存タブを再利用する。

映像については、ffplayの長時間実行を `exec()` から出力を逐次処理する `spawn()` に
変更し、出力上限による停止を防いだ。重複起動防止と所有プロセスの終了処理も修正し、
ユーザーがファイアウォールの通信許可後に実映像を確認した。
元のAPへの復帰もユーザーが実機で確認した。
飛行操作、日本語SSID、明示的なWi-Fi切断、今回の修正後の配布物での
Tello実機試験は未実施であり、上記の接続試験の成功とは区別する。

##### 接続遅延とDNS登録の比較試験（2026-12-07）

WiFiManager・WlanScanとnetsh・wifi-controlの4構成を比較したところ、
SSIDへの接続よりも、その後のIPv4適用・UDP応答までの待ちが支配的だった。
wifi-controlへ戻すことで改善する証拠は得られなかった。

DHCPログを取得した追加5回では、旧IPアドレスの削除後に約35.7〜36.3秒待ち、
DNS登録解除がWindowsエラー1460でタイムアウトしていた。
その後のDHCP REQUESTからACKまでは約7〜14msであり、接続要求からUDP応答までは
約38.6〜39.8秒だった。主な遅延箇所はTelloのDHCP応答ではなく、
Windows側の旧接続のDNS登録解除経路にあると判断した。

DNS登録を一時的に無効化した比較3回では、UDP応答までが約17.22秒、4.29秒、4.17秒に
短縮し、DNS登録解除も正常終了した。初回だけ待ちが残った理由や、タイムアウトの
さらに内部の原因は未特定。一時設定の復元直後と後続確認で設定値が一致しない事象も
あり、その理由は未解明。以後のDNS登録設定はユーザーが手動で管理し、
本番コードでは自動でオン・オフしない。DNS登録の対策と、古い接続情報による
成功誤判定・接続待ち・WebSocket切断処理の修正は別の課題として扱う。

##### 実装と検証の記録（2026-12-06）

WiFiアダプタ搭載のWindows実機（日本語環境、ACP=932）で検証した。
当日時点ではTello実機との接続、日本語SSID、`connect`・`disconnect` の実行は未検証だった。

- WiFiManager v1.0.4（win-x64）の `show interface`・`scan`・`scan -m bssid` の動作、
  終了コード（成功0・失敗1）、スキャン完了待機（約2.4〜3.9秒）を確認した。
  位置情報許可による拒否はこの環境では発生しなかった。非表示SSIDは空文字列になる。
- 出力エンコーディングはWindows Node.jsからのspawn（パイプ取得）で検証した。
  直接spawnではWiFiManagerのローカライズ文がCP932になる。cmdの `chcp 65001` 前置で
  netshは英語出力・WiFiManagerはUTF-8になり、PowerShell都度起動（約4倍のオーバーヘッド）と
  同等の効果を約140〜220ms/回で得られるため、cmd方式を採用した。
  netshの英語化は公式保証のない挙動のため、パースは最小限の項目に限定する。
- [jtShell.js](../../repos/s3h/src/jtShell.js) v3: Windowsコマンドの前に
  `chcp <codepage>>nul` を実行する。`windowsHide` は独立したコンソールを保証しないため、
  親コンソールへの影響は未検証。`sync-exec` を `spawnSync` に置き換え、
  `execSync()` の出力処理を変更し、`spawn()` のデコード対応と `execPromise()` を
  追加した。`decodePage` オプションは維持した。`spawn()` の分割文字や引数の扱い、
  従来の戻り値との互換性は未検証。
- 同じWindows環境の `ipconfig /all` は `chcp 65001` 後もCP932で出力されたため、
  [jtNetUtil.js](../../repos/s3h/src/jtNetUtil.js) の `decodePage: 932` は維持した。
- [jtWiFi.js](../../repos/s3h/src/jtWiFi.js) v2: スキャンはWiFiManagerの `scan --mode bssid`、
  接続・切断・プロファイル操作はnetshを使用する。現在接続中のSSIDはWiFiManagerでは
  取得できないため、`netsh wlan show interfaces` の英語出力から `State` と `SSID` のみを
  パースして補完する。未保存SSIDへの接続はWLANプロファイルXML（open・WPA2PSK）を生成して
  `netsh wlan add profile` で登録し、既存プロファイルは上書きしない。接続・切断要求後は
  状態を最大10秒ポーリングして成否を確認する。公開APIと接続後のARP・ping・監視処理は維持した。
- 実機で確認済み: `init`（スキャン30 BSSID・接続中インフラAPの記録とパスワード取得）、
  状態取得と変化検出、SSID・MACによる `lookup`、プロファイルXMLの `netsh` 受理と
  `_hasProfile` 判定（ダミーSSIDで追加・削除）、依存削除後のモジュールツリーのロード。

以下は移行前の調査記録。

現行の利用機能と、その周辺処理は次のとおり。

| 機能 | 現行の処理 |
|---|---|
| 初期化 | `wifi.init()` でインターフェースを準備し、スキャンと現在の接続状態の取得を行う。接続中なら元のインフラAPを記録する。 |
| スキャン | `wifi.scanForWiFi()` から一覧を取得し、SSIDまたはMACで検索する。Windowsでは事前に `WlanScan.exe` も実行する。接続後のARP検索には対象APのMACが必要。 |
| 接続 | `wifi.connectToAP()` にSSIDと必要に応じてパスワードを渡す。成功後にARP、必要ならpingでIPを調べ、監視を開始する。 |
| 状態取得 | `wifi.getIfaceState()` の成功・メッセージ・SSID・接続状態・電源状態を使う。監視中は状態を定期取得し、接続・切断イベントを発行する。 |
| 切断・復帰 | `wifi.resetWiFi()` を切断に使う。元のインフラAPへの復帰はWindowsでは保存済みプロファイルを `netsh` で指定し、それ以外では接続処理を呼ぶ。Windowsでは初期化時にプロファイルからパスワードを読み取ろうとする。 |

`resetWiFi()` の実際の操作はOSで異なり、現行の `wifi-control` はWindowsで切断、
LinuxでNetworkManagerのネットワーク全体の無効化・有効化、macOSでWi-Fi電源の
オフ・オンを行う。移行時にどの範囲のリセットを維持するか、再接続や他の通信への
影響を確認する。また `wifi-control` は `sync-exec` にも依存していたが、
[jtShell.js](../../repos/s3h/src/jtShell.js) の直接利用も `spawnSync` への置き換えで解消した。

##### Windows

| 機能 | コマンド・候補と注意点 |
|---|---|
| インターフェース・状態 | `netsh wlan show interfaces` でインターフェースや接続状態を取得する。複数ある場合は対象を特定する。出力の項目名・状態値は言語に依存するため、文字コード変換だけでは解決しない。 |
| スキャン・一覧 | 現行は `WlanScan.exe` でAP一覧の更新を促した後、`node-wifiscanner2` 経由で `netsh wlan show networks mode=Bssid` を使う。移行後はWiFiManagerの `scan --mode bssid` でスキャン要求・完了待機とSSID・BSSIDの取得を行う方針。日本語SSIDや出力解析を検証する。 |
| 接続 | 保存済みなら `netsh wlan connect name=<プロファイル名> interface=<インターフェース>` を使える。新規接続では `netsh wlan add profile filename=<XML> interface=<インターフェース>` によるプロファイル準備が候補。SSIDとプロファイル名は同一とは限らない。 |
| 切断 | `netsh wlan disconnect interface=<インターフェース>`。接続・切断要求後も、対象の状態を再取得して成否を確認する。 |
| 復帰 | 初期状態のインターフェースとプロファイルを特定し、保存済みプロファイルを指定して再接続する方法を検討する。パスワードの読み出しが不要かも確認する。 |

調査当時の [s3h README](../../repos/s3h/README.md) にも `WlanScan.exe` はWindowsのAP一覧の
自動更新用と記載されている。Microsoftの資料によると、Windowsの自動スキャンは通常60秒ごとで、
接続中などは行われない場合もあるため、一覧の参照だけでは直前に起動したAPを発見できるとは限らない。
同資料ではスキャン中に通信の遅延が増える可能性も記載されている。
当時の `WlanScan.exe` に `WlanScan` と通知登録の参照はあるが、完了を待つ実装かどうか、
当時の環境で正常終了するかは未検証だった。READMEには正常終了しないという旧記録も
あったが、現在は実行ファイルとその説明を撤去済み。

WiFiManagerはMITライセンスでソースが公開されている。スキャンにはNative Wi-Fi APIの
[`WlanScan`](https://learn.microsoft.com/en-us/windows/win32/api/wlanapi/nf-wlanapi-wlanscan)
を使い、完了通知またはタイムアウトを待つ。配布時のビルド・ライセンス表記、
終了コード、出力形式と文字コード、利用可能なアーキテクチャを確認する。単独の切断コマンドは
なく、`connect` は保存済みプロファイルを用いた常駐監視のため、これらの操作は
`netsh` を含めて別途検討する。Windowsの
[位置情報に関する変更](https://learn.microsoft.com/en-us/windows/win32/nativewifi/wi-fi-access-location-changes)
ではスキャン・BSSID取得などが位置情報の許可により拒否され得る。コマンドや既存実行ファイルを
使う場合の影響も実機で確認する。コマンドの仕様は
[Microsoftのnetsh wlanリファレンス](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/netsh-wlan)、
プロファイルは[WLAN profile schema](https://learn.microsoft.com/en-us/windows/win32/nativewifi/wlan-profileschema-schema)を参照。

##### Linux

今回の実装対象外。以下は将来の検討用。

NetworkManagerを使う環境では
[`nmcli`](https://networkmanager.pages.freedesktop.org/NetworkManager/NetworkManager/nmcli.html)
が候補。NetworkManagerがない環境や管理対象外のインターフェースは別途対応が必要。

| 機能 | コマンド・候補と注意点 |
|---|---|
| インターフェース・状態 | `nmcli device status`、`nmcli device show <インターフェース>`、`nmcli radio wifi`。インターフェース名を `wlan` で始まるものと決めつけない。 |
| スキャン・一覧 | `nmcli device wifi rescan ifname <インターフェース>` で再スキャンを要求し、`nmcli device wifi list ifname <インターフェース>` で一覧を取得する。`list --rescan yes` も候補。SSID・BSSIDを取得し、完了・一覧の鮮度を確認する。現行のLinux版 `wifi-control` のスキャン実装はMACを一覧に設定していない。 |
| 接続 | 新規接続は `nmcli device wifi connect <SSID> ifname <インターフェース>` が候補。認証やプロファイルが必要な場合は別途準備する。既存プロファイルは `nmcli connection up uuid <UUID> ifname <インターフェース>` で再利用できる。 |
| 切断 | `nmcli device disconnect <インターフェース>` は対象を切断し、自動接続も抑制するため、復帰時の挙動を確認する。現行の `nmcli networking off/on` は他の管理対象インターフェースにも影響するため、同等のリセットではない。 |
| 復帰 | 元の接続プロファイルのUUIDとインターフェースを記録し、`nmcli connection up` で戻す方法を検討する。SSIDとプロファイル名は同一とは限らない。 |

解析には `--terse`・`--fields` を使えるが、区切り文字とバックスラッシュのエスケープ、
ロケール、SSIDの文字コードを検証する。プロファイルの作成・変更や認証には権限が必要な
場合がある。パスワードをコマンドライン引数で渡すとプロセス情報から見える可能性があるため、
シークレットエージェントや `passwd-file` などの扱いを検討する。

##### macOS

今回の実装対象外。以下は将来の検討用。

| 機能 | コマンド・候補と注意点 |
|---|---|
| インターフェース・状態 | `networksetup -listallhardwareports`、`networksetup -getairportnetwork <デバイス>`、`networksetup -getairportpower <デバイス>` が候補。出力形式、位置情報などの権限、接続途中の状態を取得できるか確認する。 |
| スキャン・一覧 | 現行の依存モジュールは非公開の `airport -s` を使うが、[systeminformationの資料](https://systeminformation.io/wifi.html)ではmacOS 14.4以降の一覧取得は利用不可とされている。現行macOSで使えるコマンドは未確定。代替として[CoreWLANのスキャンAPI](https://developer.apple.com/documentation/corewlan/cwinterface/scanfornetworks(withssid:))を検討する。Node.jsとの連携、SSID・BSSID取得、位置情報権限と配布方法は未検証。 |
| 接続 | `networksetup -setairportnetwork <デバイス> <SSID> [パスワード]` が候補。保存済み認証情報の再利用、実行権限、接続成否を確認する。パスワードは引数に直接渡さず、標準入力を使う方法などを検討する。 |
| 切断 | 現行の `networksetup -setairportpower <デバイス> off` / `on` はWi-Fi全体に影響する。[CoreWLANのdisassociate](https://developer.apple.com/documentation/corewlan/cwinterface/disassociate()) は切断の候補だが、管理者認証が必要な場合がある。コマンドだけでの切断方法は未確定。 |
| 復帰 | 元のSSIDとデバイスを記録し、`networksetup -setairportnetwork` と保存済み認証情報で復帰できるか検証する。権限や自動接続の影響も確認する。 |

`networksetup` の書式は[macOSのmanページ](https://manp.gs/mac/8/networksetup)を参照。
対象macOSのバージョンで利用可能な機能と権限を確認する。

##### 共通の検証事項

- `process.platform` などで実行OSを判定し、Windows以外ではWi-Fi操作が失敗して
  未対応を通知することを確認する。Windowsでは既存の `jtWiFi` の返り値・イベントと
  監視動作を維持できるか確認する。`jtShell` は `chcp` やWindowsの一時ディレクトリを
  前提としている。
- 日本語・空白・区切り文字を含むSSID、同じSSIDの複数BSSID、複数アダプター、
  未接続、アダプターなし、権限拒否、接続失敗やタイムアウトを確認する。
- 接続要求の完了だけを成功とせず、対象SSIDへの接続とARP・pingによる機器検出、
  切断イベント、元のAPへの復帰を確認する。Tello実機でも別途検証する。
- シェル文字列にSSID等を連結せず、引数の受け渡しを安全に扱う。既存のプロファイルを
  無断で削除・上書きしない。必要な場合の一時ファイルの保護・後始末と失敗時の復旧を検討する。
- 認証情報はログやエラーに出さず、プロセス引数や一時ファイルからの漏えいにも注意する。
- Wi-Fiの切り替えは通信に影響するため、実機で操作する前に内容と副作用を説明して承認を得る。
  Windows Node.js・Electronでの模擬テストと実環境検証を分ける。

### ビルドと起動

[build.command](../../repos/s3h/scripts/build.command) は既存のWindows版Desktop配布物を読み取り、
jtS3Hの配布物にコピーする。[startup.js](../../repos/s3h/src/startup.js) はScratch Desktopの
実行ファイルの場所を決め打ちしている。2026年12月9日に、`jtScratch build dist` の配布物で、
`jtS3H.exe` からDesktopが起動すること、jtV2micro:bitでV1・V2の実機を操作できること、
Desktopを閉じるとjtS3Hも終了しプロセスが残らないことを確認した。

#### 現行版のビルド検証

調査日: 2026年12月3日。s3h `8baa5b9` の追跡ファイルをWindowsの一時ディレクトリに
コピーし、Windows Node.js `24.22.2`、npm `11.19.1` で依存関係をインストールした。
インストールは `--foreground-scripts` を指定した。元のs3hやDesktopのソース・依存関係は
変更していない。

- 現行の依存関係では、Bluetooth関連のネイティブモジュールのビルド時にWindows用Pythonが
  見つからずインストールに失敗した。現行の `npm run dist` は旧scratch-vm・scratch-gui
  とDesktopを変更するため、実行していない。
- Bluetoothを維持する場合はWindows用Pythonと必要なC++ビルドツールを準備して再検証する。
  Pythonの準備だけで解決するか、Node.jsやElectronとの互換性を含めて確認する必要がある。
- 別の一時コピーでユーザーの許可により `@abandonware/noble` を依存関係から外し、
  パッケージのバージョンを `2.99.1` に変更したところ、インストールとElectron `8.5.5`・
  electron-packager `15.2.0` によるWindows x64パッケージ生成が成功した。これは現行版
  そのままのビルド成功ではなく、Bluetoothを含まない試作である。
- 既存のDesktop配布物を試作へコピーし、ユーザーの許可を得て起動した。Scratchの
  ウィンドウが表示され応答中であることと、jtS3HがTCPポート5963で待ち受けることを確認し、
  検証用プロセスを終了した。WebSocketの要求・応答、画面の内容、jtMesh・jtTelloや
  実機との通信、Wi-Fi機能は検証していない。
- 終了時のログにはWi-Fiインターフェースのリセットと接続状態取得のエラーが記録された。
  ユーザーによると検証機にはWi-Fiアダプターがなく、これが原因の可能性がある。
  アダプターがない場合の適切な処理を後日追加する。終了処理はWi-Fi切断を試みるため、
  アダプターがある環境での影響範囲とエラーの原因も確認する。
- npmは24件の脆弱性を報告し、パッケージャーはWindows用アイコンを設定できなかったと
  警告した。古いElectronを含む試作であり、正式配布に適すると判断したものではない。

#### Bluetoothを含まない2.99.1のビルド

- `@abandonware/noble` を依存関係から外した。BLE関連のソースは残すが、この構成では
  Bluetooth・micro:bit BLEを利用できない。復旧する場合は依存関係と実機通信を検証する。
  （その後、`@stoprocent/noble` を導入して復旧した。「Bluetooth」節を参照。）
- `jtScratch build` が作成したDesktop配布物を使い、Windows npmの `npm run dist` で
  jtS3HとDesktopをまとめる。Desktopを再ビルドせず、既存の出力先は上書きしない。
  Windows実行ファイルにはElectronの既定アイコンが使われる。
- ユーザーは `s3h/jtS3H-win32-x64` 内を手動変更しない方針で、再ビルドのためにこの
  出力先を削除して再作成することを許可した。現在のビルド手順自体は自動削除しない。
- Windows上の一時コピーで `npm install --foreground-scripts` と `npm ci
  --foreground-scripts`、`npm run dist` が成功した。配布物のバージョン、Bluetooth依存が
  含まれないこと、Desktop実行ファイルの一致、既存出力の上書き拒否を確認した。
- ユーザーの許可を得て、実リポジトリでもWindows npmの `npm ci --foreground-scripts` と
  `npm run dist` を実行し、生成したjtS3Hを起動した。TCPポート5963の待受と、
  応答中のScratchウィンドウを確認した。ウィンドウの表示には15秒以上かかった。
  WebSocketの要求・応答、実機通信と正式配布の安全性は未検証。
- 2026年12月4日にアイコン画像を黒く縁取り、前回の出力を削除して再ビルドした。
  配布物のアイコンが更新画像と一致すること、Scratchのウィンドウとポート5963の待受を確認した。

#### scratch-editorの変更をscratch-desktopに反映する手順の分析

調査日: 2026年12月3日。scratch-editor `7ad5c04bd`、scratch-desktop `6fd9987`、
s3h `1607130` を対象に、設定と依存関係を読み取った。以下は調査時の候補手順であり、
その後のコマンドによる実施結果は末尾に記す。実施する前に、外部リポジトリの生成物や
依存関係が変更されることを確認する。

旧 `build.command` は独立したscratch-vmをscratch-guiに、
scratch-guiをscratch-desktopに `npm link` していた。現在は構成が異なる。

- scratch-editorはnpm workspacesで、`packages/scratch-vm` と `packages/scratch-gui` などを
  同じリポジトリで管理する。現在のインストールでは、monorepo内の
  `node_modules/@scratch/scratch-vm` はworkspaceへのリンクになっている。Windowsからも
  Junctionとして確認できた。従ってVMをGUIへ別途 `npm link` する前に、workspaceの依存関係が
  正しく準備されているか確認する。
- GUIのWebpackはVMを依存として読み込み、GUIの配布用ビルドを作る。また、GUIの
  [webpack.config.js](../../repos/scratch-editor/packages/scratch-gui/webpack.config.js) は
  VM・storageのworkerや各種静的ファイルも取り込む。そのためGUIのソースだけをDesktopに
  リンクしても十分ではなく、対応する成果物の準備とGUIの再ビルドが必要。
- scratch-desktopは `@scratch/scratch-gui` の配布用エントリー `dist/scratch-gui.js` を使い、
  同じ `dist` 内の `static`、`extension-worker.js`、`libraries`、`chunks` もコピーする。
  メディア取得はGUIが公開するライブラリーJSONを使う。GUIのビルドとリンクは
  `jtScratch build` のメディア取得より先に行う。
- 現在Desktopの `package.json` はGUI `13.7.4-svg` を指定し、実際にもDesktopの
  `node_modules` に同バージョンの別ディレクトリがある。scratch-editorのGUIは `15.4.0`。
  [scripts/build](../../scripts/build) はDesktopのclean・fetch・compile・packageのみ実行し、
  scratch-editorのビルドやリンクは行わない。現状の `jtScratch start` も同様に
  Desktopの依存先を使うため、editorの修正が自動的に反映されるわけではない。

**Windowsでの候補手順:** 以下はWindows Node.js/npmを使うPowerShellで実行する想定。
`C:\path\to\...` はWindowsから見える実際のクローン先に置き換える。各段階で失敗した場合は
以降を実行しない。

1. `scratch-editor/.nvmrc` のNode.jsバージョンをWindows側で用意・有効化し、`node --version` と
   `npm --version` を確認する。調査時の指定は `24.23.0` だが、現在のWindows Node.jsは
   `24.22.2`。既存のWindows向け依存関係を新しいlockfileに合わせて準備する。
   `jtScratch install` は環境・両リポジトリの依存関係に変更を加え、ネットワーク通信や
   管理者権限を必要とする場合がある。インストール後にリンクを設定する。
2. scratch-editorでworkspaceリンクを確認し、必要なパッケージを依存順にビルドする候補:

   ```powershell
   Set-Location 'C:\path\to\scratch-editor'
   Get-Item node_modules\@scratch\scratch-vm | Select-Object FullName, LinkType, Target
   $packages = @(
       '@scratch/task-herder', '@scratch/scratch-storage', '@scratch/scratch-svg-renderer',
       '@scratch/scratch-paint', '@scratch/scratch-render', '@scratch/scratch-vm'
   )
   foreach ($package in $packages) {
       npm.cmd run build --workspace $package
       if ($LASTEXITCODE -ne 0) { throw "Build failed: $package" }
   }
   npm.cmd run clean --workspace @scratch/scratch-gui
   if ($LASTEXITCODE -ne 0) { throw 'GUI clean failed' }
   npm.cmd run build:dist --workspace @scratch/scratch-gui
   if ($LASTEXITCODE -ne 0) { throw 'GUI build failed' }
   ```

   各パッケージのビルドは `dist` 等を更新し、一部は既存成果物を削除する。
   GUIの通常の `npm run build` は `build:dev` を含み、そのコマンドは
   `BUILD_TYPE=dev webpack` というWindowsの標準 `cmd.exe` では使えない構文を含む。
   上記ではDesktop向けの `build:dist` を選んでいるが、この一連のビルドが実際に成功し、
   必要な成果物をすべて生成することは未確認。特にGUIの `dist` 内の
   `scratch-gui.js`、`static`、`extension-worker.js`、`libraries`、`chunks` を確認する。
3. [npm linkの仕様](https://docs.npmjs.com/cli/v11/commands/npm-link/)に従い、
   monorepoのGUI workspaceをグローバル登録し、Desktop側からスコープ付き名前でリンクする候補:

   ```powershell
   # scratch-editorのルートで実行
   npm.cmd link --workspace @scratch/scratch-gui
   if ($LASTEXITCODE -ne 0) { throw 'GUI global link failed' }
   Set-Location 'C:\path\to\scratch-desktop'
   npm.cmd link @scratch/scratch-gui --no-save
   if ($LASTEXITCODE -ne 0) { throw 'Desktop GUI link failed' }
   Get-Item node_modules\@scratch\scratch-gui | Select-Object FullName, LinkType, Target
   node.exe -p "require.resolve('@scratch/scratch-gui')"
   ```

   これはグローバルnpm領域とDesktopの `node_modules` を変更する。`--no-save` は
   Desktopの依存指定・lockfileを書き換えないため、リンクが外れれば旧バージョンに戻り得る。
   npmのバージョン・prefix・Windowsのリンク権限を確認し、同じWindows Node.js/npmを使う。
   GUIには外部からmicro:bit用ファイルを取得する `prepare` スクリプトがあり、npm操作で
   ライフサイクルスクリプトが走る場合は通信と生成ファイルの更新が発生する。
   リンク後に依存関係を再インストールするとリンクが置き換わる可能性があるため、再確認する。
4. リンク先が `scratch-editor/packages/scratch-gui`、解決先がその `dist/scratch-gui.js` と
   確認できた後、通常の `jtScratch build`、`jtScratch start` で検証する。Desktopビルドは
   既存の `dist` を消して作り直し、メディアを取得し、不要な取得済みメディアを整理する。
   外部通信と成果物の更新が発生する。GUIまたはVMを変更した場合は少なくともGUIの配布用
   成果物を再ビルドし、worker等への影響に応じて対応パッケージも再ビルドする。リンクだけで
   既に生成されたGUIバンドルは更新されない。
5. Scratchでjt拡張の表示・ブロック動作、プロジェクトの読み込み・保存、メディア、
   worker、コンソール出力を確認する。jtS3Hや実機を使う通信は別途環境を準備して検証する。

**未解決:** GUI `13.7.4-svg` から `15.4.0` への置換にはDesktopとのAPI・実行時互換性の検証が
必要。Desktopが使う主なGUIの名前付きエクスポートは新GUIのソースにも存在するが、それだけでは
動作互換性を保証できない。React/Redux、プロジェクト保存、アセット、worker、拡張などを
実際に検証する。`npm link` は開発用のローカル設定であり、他の環境や配布時に再現するには
依存関係・lockfile・ビルド手順の別途設計が必要。リンクの解除や通常の依存関係への復元も、
既存の `node_modules` を消さずに手順と副作用を確認してから行う。

**実施結果:** 当時の `jtScratch build-linked` を使用し、Windows Node.js `24.22.2` で上記の
workspaceビルド・GUIリンク・Desktopパッケージ作成が成功した。Desktopのrendererの分割
バンドルに `jtmesh`、`jttello`、`jtv2microbit`、`jtS3H` が含まれることも確認した。
Windows npmはDesktopのリンク時に依存関係を再整理し、脆弱性の警告を出した。
GUIの互換性やScratch起動後の動作は未検証であり、実際に起動して確認する必要がある。
GUIリンクは残るため、以後の `jtScratch start` とDesktopビルドにもローカルGUIが使われる。
（その後、2026-12-09に配布版のDesktopで、jt拡張の追加とmicro:bit V1・V2の実機操作を確認した。
プロジェクトの保存・読み込み、メディア、workerなどを含む網羅的な互換性の検証は未実施。）

**現行コマンド:** `jtScratch build desktop` に上記手順を統合し、Desktopのコンパイルを
productionモードに変更した。`build-linked` は削除した。
`jtScratch start` は開発サーバー自身のコンパイルでGUIを更新する。
production設定のWindows向けビルドは成功し、パッケージ内のmainがローカルのrendererを
参照することと、jt拡張のコードを含むことを確認した。配布物の単独起動は
ユーザーがWindows上で確認した。

### テスト

[package.json](../../repos/s3h/package.json) の `npm test` は未実装だが、個別の模擬テストと
Windowsでの起動・WebSocket・Wi-Fi操作を検証した。2026年12月7日の修正後は、
s3hのWebSocket・Wi-Fi・ping・jtShell関連50テストと、Scratch VMのhelper・Tello関連
68 assertionsが成功した。ブラウザ自動起動の撤去ではjtScratchの回帰テスト48件と
Bash・PowerShellの構文検証も成功した。

ユーザーによるTello実機試験では、接続・コマンド応答・バッテリー取得、
電源OFF中の失敗判定、電源再投入後の再接続と元のAPへの復帰が成功し、実映像も確認できた。
これらは既存環境での確認であり、新規クローンからのインストール・ビルドの再現性、
今回の修正後の配布物でのTello実機動作、別端末とのMesh通信は未検証。
Bluetoothを利用する場合は依存関係と実機テストも必要。

2026年12月8〜9日のmicro:bit対応では、s3hのJavaScriptテスト103件、VMのjtV2micro:bitの
ユニットテストと統合テスト、jtScratchの回帰テスト（最終的に49件）が成功し、
`jtScratch start` と配布版の両方で、V1・V2の実機でScratch拡張を確認した。
VMの統合テストはs3hを停止した状態で実行する。

## 推奨する進め方

1. 維持する機能を確定する。micro:bit/Bluetoothは維持することとし、jtV2micro:bitで利用できるようにした。
2. Windowsでの起動とWebSocket通信の回帰テストを整備する。
3. Electron、`ws`、`uuid`を見直し、既存の通信と起動を確認する。Electronと`ws`は更新済みで、`uuid`は標準機能に置換済み。
4. Wi-Fi・ネットワーク処理を更新し、日本語Windowsで確認する。Tello実機の接続・電源OFF中の失敗判定・電源再投入後の再接続は確認済み。日本語SSIDなどの未検証項目は残る。
5. Bluetoothの依存関係を更新し、Electron向けのビルドと実機通信を検証する。`@stoprocent/noble` に置き換え、ソース実行と配布版でmicro:bit V1・V2の実機通信を確認した。
6. パッケージング、ドキュメント、lockfileを更新する。electron-builderへの移行と実行ファイルのGit同梱撤去は対応済み。次は別のクローン先で手修正なしのインストール・ビルドを確認し、今回の修正後の配布物でもTello実機試験を行う。

依存関係の脆弱性は別途内容を調査する。破壊的な変更を伴う可能性があるため、内容を確認せず `npm audit fix --force` を実行しない。

# 移行段階から開発段階への引き継ぎ事項

2026年12月9日時点で、この文書の中で未検証・未実施・未対応とされている事項をまとめる。
詳細と経緯は括弧内の節を参照する。ここに挙げた事項は、開発段階で対応の要否と優先度を決める。

## Bluetooth・micro:bit

- Bluetoothアダプターが無効な場合・ない場合の動作（「提案と検証順序」の対応結果）
- Windowsの他のBluetooth機器の利用への影響（同上）
- No Pairing Requiredでは近くの第三者も接続できるため、授業などで使う際の運用上の注意（同上）
- BLEのLinux対応（同上）
- 旧mBlock/RESTクライアント向けBLE/RESTの復旧。`mblock_mod` は `false` のままで、
  [jtDevREST.js](../../repos/s3h/src/jtDevice/jtDevREST.js) は使われていない（「s3h本体への組み込み」「現状と残る課題」）
- 値の解釈をScratch側からs3h側へ移すかの検討（readme_jtDevice.mdの構想。「s3h本体への組み込み」「現状と残る課題」）
- s3hからScratchへの通知（push）。現在は拡張がポーリングしており、100msより短いボタンの押下を
  取りこぼす場合がある（「Scratch拡張jtV2micro:bitの実装」「現状と残る課題」）
- `magnetometerData`・`magnetometerBearing` の通知が頻繁に流れる件の、購読対象の絞り込みや間引き（「s3h本体への組み込み」）
- V2の未校正の判定（値だけでは判定できない）と、校正状態の扱いの設計（「磁力計キャリブレーションの隔離実機検証」）
- 加速度、温度、端子などの第2段階のブロック（今回は取り下げ。「現状と残る課題」）
- `writeWithoutResponse`、長いペイロードの分割、`writeWithoutResponse` を含む他のGATT操作の処理中の切断、
  `magneto.cjs` の模擬テスト（「GATT書き込みの隔離実機検証」「磁力計キャリブレーションの隔離実機検証」）
- 隔離検証で1回だけ起きた、終了時の消灯書き込みのタイムアウトの原因（「GATT書き込みの隔離実機検証」）

## Tello・Wi-Fi・ネットワーク

- 今回の修正後の配布物でのTello実機試験と、飛行操作の試験（「残る問題と検証」「テスト」「推奨する進め方」）
- s3hでTelloの `error` 応答を判定した後に `result = true` を設定する経路の見直し（「残る問題と検証」）
- Wi-Fi接続時のDNS登録解除の遅延の内部原因と、古い接続情報による成功誤判定・接続待ち・
  WebSocket切断処理の修正（「接続遅延とDNS登録の比較試験」）
- 日本語SSIDと明示的な切断の確認（「直接依存関係」のwifi-control）
- Wi-Fiアダプターがない場合の適切な処理と、終了時のWi-Fi切断がアダプターのある環境へ与える影響
  （「現行版のビルド検証」）
- 「共通の検証事項」のうち、空白・区切り文字を含むSSID、同じSSIDの複数BSSID、複数アダプター、
  未接続、権限拒否、接続失敗やタイムアウトなどの確認
- Windows以外のWi-Fi操作（現在は未対応を通知する。Linux・macOSの調査は将来の検討用）
- [jtShell.js](../../repos/s3h/src/jtShell.js) の親コンソールへの影響、`spawn()` の分割文字や引数の扱い、
  `sync-exec` から `spawnSync` への置き換えによる従来の戻り値との互換性（「実装と検証の記録」「直接依存関係」）
- `arp-lookup` の `type` 欄が日本語Windowsで文字化けする件（現在の検索には影響しないが、
  将来 `type` を参照する場合は文字コード対応が必要。「直接依存関係」）
- `ping` の出力形式・ロケールの違いと、他OSでの動作（「直接依存関係」）

## Mesh・helper・VM

- 別の端末とのMesh通信（「残る問題と検証」「テスト」）
- s3hのMesh受信で、TCPの分割・連結受信や空白を含む値の扱い（「残る問題と検証」）
- helperの要求の期限（既定の1ms・10秒と拡張側の1000ms）が、s3hのキュー待ちやデバイスの応答に適切か（「残る問題と検証」）
- helperの不正なJSON、複数要求・順不同の応答、遅延応答、切断・再接続、複数VMの独立性の確認（「残る問題と検証」）
- 既存helperのlintエラーの段階的な修正（「残る問題と検証」）
- jtMesh・jtV2micro:bitの `categoryName` の英語翻訳不足と、実際のGUIでの翻訳表示（「残る問題と検証」）
- VMをcentral-dispatchの `vm` サービスへ登録した処理（`VM_CALL`）の本来の目的・外部からの利用有無と、
  複数VMでの上書きの影響（「残る問題と検証」）
- helperの接続開始・終了のタイミング（Runtime生成時に接続を試み、`dispose()` では閉じない。「残る問題と検証」）
- 変数通知で、後からTargetに配置する変数、外部コードが生成・配置する変数の扱いと、
  helperの受信処理がcentral-dispatchのRuntimeを参照する問題（「変数通知の移植に向けた調査」）
- jtHTTPの実際のHTTP通信と旧版との互換性（「残る問題と検証」）
- 調査時に推奨した、複数クライアントでの接続状態・通知先の管理、命令の重複排除・取消、
  ログに認証情報を出さないための見直し（「通信形式と処理」の推奨する方向）

## ビルド・配布・依存関係

- 新規クローンから手修正なしでインストール・ビルドを再現する確認（「wifi-controlからWindows向け実装への移行」「テスト」「推奨する進め方」）
- GUI 15.4.0とDesktopの互換性の網羅的な検証（プロジェクトの保存・読み込み、メディア、workerなど）。
  配布版のDesktopでjt拡張と実機の操作は確認したが、網羅的には検証していない
  （「scratch-editorの変更をscratch-desktopに反映する手順の分析」）
- GUIの `npm link` によるローカル設定を、他の環境や配布時に再現するための依存関係・lockfile・
  ビルド手順の設計（同上）
- 依存関係の脆弱性の調査（`npm audit fix --force` は内容を確認せずに実行しない。「推奨する進め方」）
- s3hの `npm test` は未実装（個別の模擬テストはある。「テスト」）
- 他者への再配布時の、依存物・外部アプリ（WiFiManager、ffplay）のライセンスと対応ソースの条件
  （「提案と検証順序」の対応結果、Wi-Fiの節）
