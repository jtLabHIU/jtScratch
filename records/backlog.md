# jtScratch バックログ

未検証の事項、未実装の要素、見直しの候補など、これから実施することを記録します。
対応した事項は [worklog.md](worklog.md) に対処の内容を記録し、この一覧から外します。

移行段階（旧版から現行版への移行）で未検証・未実施のまま残った事項は、アーカイブ
[s3h_migration_issue.md](migration/s3h_migration_issue.md) の末尾
「移行段階から開発段階への引き継ぎ事項」から、2026-12-09にすべてこの一覧へ移しました。
アーカイブは更新しないため、以後はこの一覧で管理します。移した項目の括弧内の「…」は、
アーカイブの節名です。詳細と経緯はアーカイブの該当の節を参照します。

## jtScratch（環境・コマンド）

- **installのパーミッション復元の実環境での確認**：npmが変えた `package.json`・`package-lock.json` の
  パーミッションを戻す処理（jtScratch `e77f5a6`）は、模擬テストでしか確認していません。次に実環境で
  `jtScratch install` を実行したときに `Restored the file mode of ... changed by npm.` が表示され、
  installの後に各リポジトリの `git status --short` が空になることを確認します。
- **別のマシンでの開発サーバーの変更検出の確認**：`start editor` の実行中にVMを編集して反映されること
  （scratch-editor `66b2139b7`）は、1台のWindowsでしか確認していません。
- **開発上の注意の置き場所**：[worklog.md](worklog.md) に残した開発上の注意（UTMの証明書、
  Windows側でのテスト実行など）を、AGENTS.mdやREADME.mdへ移すかを検討します。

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

## Bluetooth・micro:bit（s3h・jtV2micro:bit）

- Bluetoothアダプターが無効な場合・ない場合の動作（「提案と検証順序」の対応結果）
- Windowsの他のBluetooth機器の利用への影響（同上）
- No Pairing Requiredでは近くの第三者も接続できるため、授業などで使う際の運用上の注意（同上）
- BLEのLinux対応（同上）
- 旧mBlock/RESTクライアント向けBLE/RESTの復旧。`mblock_mod` は `false` のままで、
  [jtDevREST.js](../repos/s3h/src/jtDevice/jtDevREST.js) は使われていない（「s3h本体への組み込み」「現状と残る課題」）
- 値の解釈をScratch側からs3h側へ移すかの検討（readme_jtDevice.mdの構想。「s3h本体への組み込み」「現状と残る課題」）
- s3hからScratchへの通知（push）。現在は拡張がポーリングしており、100msより短いボタンの押下を
  取りこぼす場合がある（「Scratch拡張jtV2micro:bitの実装」「現状と残る課題」）
- `magnetometerData`・`magnetometerBearing` の通知が頻繁に流れる件の、購読対象の絞り込みや間引き（「s3h本体への組み込み」）
- V2の未校正の判定（値だけでは判定できない）と、校正状態の扱いの設計（「磁力計キャリブレーションの隔離実機検証」）
- `writeWithoutResponse`、長いペイロードの分割、`writeWithoutResponse` を含む他のGATT操作の処理中の切断、
  `magneto.cjs` の模擬テスト（「GATT書き込みの隔離実機検証」「磁力計キャリブレーションの隔離実機検証」）
- 隔離検証で1回だけ起きた、終了時の消灯書き込みのタイムアウトの原因（「GATT書き込みの隔離実機検証」）
- **コンパスの校正状態の真偽値ブロック（候補）**：方角は数値として使うため、未校正でも案内の文は返さず、
  空の値のままとし、案内は「micro:bitからの返答」に出します。切り分け用に「コンパスが校正されている」の
  ようなブロックを検討します。V1は方角が空かどうかで判定できますが、V2は未校正でも0を返すため
  別の判定方法が必要です。
- **第2段階のブロック**（加速度、温度、端子など）：移行段階では取り下げました。開発段階で改めて要否を決めます（「現状と残る課題」）。
- **s3hの `addDeviceInfo` の上書き**：[jtWebSockRepeater.js](../repos/s3h/src/jtWebSockRepeater.js) の
  `addDeviceInfo` で上書きを指定すると、`removeDeviceInfo` を `this.` なしで呼んでいるためエラーになるはずです。
  現在の呼び出しは上書きを指定していないため、影響は出ていません。実装が中途半端な状態です。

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
- [jtShell.js](../repos/s3h/src/jtShell.js) の親コンソールへの影響、`spawn()` の分割文字や引数の扱い、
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
