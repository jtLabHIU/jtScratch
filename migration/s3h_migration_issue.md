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

### Scratch VMとs3hの通信

調査日: 2026年12月2日。[helper.js](../repos/scratch-editor/packages/scratch-vm/src/io/helper.js) と
[jtWebSockRepeater.js](../repos/s3h/src/jtWebSockRepeater.js) を照合した。s3hは上記の `1607130`、
helperはscratch-editorの `d903cd9ec` 時点。以下の「推奨」は検討案であり、実装や採用を決定した仕様ではない。
s3hは準備保留中のため、実サービスや実機を使った検証は行っていない。

#### 通信形式と処理

| 項目 | 現在の仕様・実装 | 推奨する方向 |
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

| API・項目 | 現在の仕様・問題 | 推奨する方向 |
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

- **覚書:** `request()` のタイムアウト処理の修正は、既存の動作への影響を避けるため現時点では見送る。後日、呼び出し側の失敗処理とあわせて対応し、APIの下位互換性を確認する。それまでは無応答時に待ち続ける問題が残る。
- `request()` のタイムアウトを単に1ms/10秒で有効化せず、s3hのキューとデバイス待ちを踏まえて値と失敗時APIを決める。拡張側の明示的な `1000ms` 指定も確認する。
- jtMesh・jtV2micro:bit・jtTelloの呼び出し側は、`request()` の戻り値そのものが `false` の場合を明示的に扱っていない。`false.message` や `false.result` は `undefined` になり、失敗理由が失われる。jtTelloの `connect()` は最初の要求結果を確認せず次の要求を送る。jtHTTPはhelperの `request()` を呼び出していない。
- jtHTTPは未導入の `nets` を読み込み、拡張機能の生成時に外部URLへテスト通信する。旧版での動作も未確認のためVMへの登録は見送り、依存関係と通信の扱いは後日検討する。GUIには項目が残っているが、現時点ではVMの組み込み拡張として利用できない。jtV2micro:bitは旧コードのままVMへ登録したが、カテゴリー名などを除きMesh関連のブロックと処理を持ち、micro:bit固有のBluetooth操作は含まれない。GUIの説明との相違は後日確認する。
- jtMesh・jtV2micro:bitはVMの組み込み拡張として登録し、模擬応答でコマンドを検証した。テスト時に両拡張の `categoryName` の英語翻訳不足の警告が出たため、実際のGUIでの翻訳表示も確認する。
- jtTelloをVMの組み込み拡張として登録し、接続・バッテリー取得・状態取得を模擬応答で検証した。実際のjtS3HやTelloとの接続・実機動作は未検証。
- 旧VMパッチに従い、VMをcentral-dispatchの `vm` サービスへ登録し、`VM_CALL` イベントの受信時にログを出力する処理を移植した。ログは旧パッチの `console.log` ではなく既存の `log.info` を使い、出力形式は異なる。今回の拡張・helper・s3h内には利用箇所が見つからず、追加された本来の目的や外部コードからの利用有無は未確認。登録するとdispatch参加WorkerからVMのメソッドを呼び出せるほか、同じdispatchに複数VMを生成すると最後に登録したVMで上書きされるため、影響範囲の確認が必要。
- VMパッチの `runtime.js` 部分を参考にhelperを登録した。拡張機能の使用有無にかかわらず、Runtime生成時にjtS3HへのWebSocket接続が試行される。Runtimeの `dispose()` はプロジェクトを初期状態に戻す処理であり、現在はhelperの接続を閉じない。接続開始・終了のタイミングは既存動作との互換性を考慮して検討する。
- VMパッチの `scratch3_event.js` 部分は、メッセージ送信と送信して待つ処理の先頭でMeshへ通知する。送信して待つ処理は待機中に繰り返し呼ばれるため、パッチをそのまま適用すると同じメッセージが複数回通知され得る。移植時は通知をブロック実行ごとに1回とし、Scratch側に対応するメッセージが見つからない場合もMeshへ通知する旧パッチの動作を維持した。
- VMパッチの `variable.js` 部分は、`value` の代入時にcentral-dispatchのRuntimeへ通知する。移植時は変数の所有Runtimeへ通知するよう変更した。`value` の列挙・JSON表現は維持したが、プロパティ記述子はデータプロパティからアクセサに変わる。プロジェクト読込や変数の複製時の代入も通知し、リストの `push` や `splice` などは通知しない旧パッチの動作を維持した。
- s3h側ではTelloの `error` 応答を判定した後に `result = true` を設定する経路がある。実際の成功・失敗判定を見直す。
- s3hのMesh受信はTCP受信データをそのまま1フレームとして解析し、空白区切りで値を分割する。分割・連結受信や空白を含む値を検証する。
- helperの不正JSON処理、複数要求・順不同応答、遅延応答、切断・再接続、複数VMの独立性を確認する。
- 既存helperにはlintエラーが残る。段階的に修正し、APIや通信の変更と書式変更を区別する。
- 単体テストでは模擬WebSocketを使用する。両端を組み合わせたテストと実機テストはs3hの環境準備後に実施する。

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
