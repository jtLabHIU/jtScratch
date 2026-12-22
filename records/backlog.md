# jtScratch バックログ

未検証の事項、未実装の要素、見直しの候補など、これから実施することを記録します。
対応した事項は [worklog.md](worklog.md) に対処の内容を記録し、この一覧から外します。
新しい項目は内容に合う見出しの下に加えます。項目がなくなっても、見出しは残します。
合う見出しがない場合は、ユーザーに確認してから追加します。

移行段階（旧版から現行版への移行）で未検証・未実施のまま残った事項は、アーカイブ
[s3h_migration_issue.md](migration/s3h_migration_issue.md) の末尾
「移行段階から開発段階への引き継ぎ事項」から、2026-12-09にすべてこの一覧へ移しました。
アーカイブは更新しないため、以後はこの一覧で管理します。移した項目の括弧内の「…」は、
アーカイブの節名です。詳細と経緯はアーカイブの該当の節を参照します。

## jtScratch（環境・コマンド）

## ビルド・配布・依存関係

- s3hのテスト「the wait for a reply depends on the command and ends when the device is disconnected」が、時間に左右されて
  失敗することがある（2026-12-21に1回）。待ち時間をミリ秒単位で比べているため、幅を持たせて比べるように直す

## Bluetooth（s3h）

- Windowsの他のBluetooth機器の利用への影響のうち、マウス・イヤホンなどの普段使う機器と、Classicの機器（EV3、iPhoneのテザリングなど）との同時利用。別のアプリのBluetooth LEとの共存は確認済み（同上）
- BLEのLinux対応（同上）
- 旧mBlock/RESTクライアント向けBLE/RESTの復旧。`mblock_mod` は `false` のままで、
  [jtDevREST.js](../repos/s3h/src/jtDevice/jtDevREST.js) は使われていない（「s3h本体への組み込み」「現状と残る課題」）
- 値の解釈をScratch側からs3h側へ移すかの検討（readme_jtDevice.mdの構想。「s3h本体への組み込み」「現状と残る課題」）

## micro:bit拡張機能（micro:bit (GATT)・micro:bit (UART)）

- 「コンパスが校正されている」ブロックのV1での実機確認（未校正なら偽と案内、本体で校正済みなら真）。V2の校正済みは確認済み
- micro:bit (GATT)で追加したブロックの実機確認の残り。V2は、s3hの `microbit/jtscratch-gatt-check` のプログラムと
  `tests/jtV2microbit-gatt-check.sb3` で確かめる（MakeCodeの最新版でhexを作る）
  - V1で、LED・ボタン以外のサービスの組み合わせ（2つまで）での各ブロックの動作（加速度・ジェスチャー・温度・端子など）。
    LED・ボタンは土台のプログラム（`microbit/jtscratch-gatt`）で確認済み
- micro:bitの確認がすべて終わったら、確認に使ったWindowsの `%LOCALAPPDATA%\Temp\jtscratch-check`（s3hに直接命令を送る
  `seq.js` などのスクリプト。2026-12-16の作業のPCだけにある）を削除する（ユーザーと約束済み）
- micro:bit (UART)の確認用sb3を用意するか
- hexに含まれるNordicのSoftDevice（V1はS110、V2はS113）に付くライセンスの原文の確認。公開されているmicro:bitの
  ランタイムのリポジトリでは見つからず、THIRD_PARTY_NOTICES.mdではNordicのSDKのライセンスの条件に従うとした

## Tello・Wi-Fi・ネットワーク

- **Tello SDK 3.0への対応**：RoboMaster TT（`sdk?` に `30`）で使える、SDK 3.0で加わった命令（`motoron`・`motoroff`・`throwfly`・
  `reboot`、映像の `setfps`・`setbitrate`・`setresolution`、`hardware?`、拡張キットの `EXT` 命令など）と、状態の `mpry` は、
  jtTelloのブロックにない。ミッションパッドを指定した `go`・`curve` で使える `m-1`・`m-2` も、ブロックの選択肢にない
- **別のPCからs3hに接続する機能（将来の構想）**：現在は同じPCからの接続だけに制限しています。実装する場合は、接続元の確認方法（認証など）もあわせて検討します。
- Windows以外のWi-Fi操作（現在は未対応を通知する。Linux・macOSの調査は将来の検討用）
- **s3hのログを保存して集める機能（将来の構想）**：配布物のs3hは、ログを標準出力に書くだけでファイルに残しません。Telloの使用中はWi-FiがTelloにつながっていて、ログをすぐにネットワークで送れないため、次の形を考えています。
  - 各PCで、1行に1件のJSON（時刻、PCの識別名、起動ごとのID、種類、本文）で書きます。ファイルの大きさには上限を設け、パスワードは書き出す前に `***` に置き換えます。
  - 送り終えたところを記録しておき、まだ送っていない分を、元のネットワークに戻ったとき（`jtWiFi` で分かる）、起動したとき、時々の再試行で送ります。送れなくても授業中の動作には影響させません。
  - 送り先は、まずOneDriveなどで同期しているフォルダーか、教員PCの共有フォルダーにします。あとで、教員PCで受け取るプログラムに差し替えられるようにします。
  - 以前の、各PCがポート5964で待ち受けて相手に渡す仕組み（`jtDebugConsole.js` にコメントとして残っている）は使いません。台数分のファイアウォールの許可が必要で、外からの接続を受け付けることになるためです。

## Mesh・helper・VM
