# 次のセッションへの引き継ぎ（2026-12-16、2026-12-21に更新）

読み終えたら、AGENTS.mdの「セッションの引き継ぎ」に従ってこのファイルを削除してください。

## 次に行うこと

`records/backlog.md` の「micro:bit (GATT)で追加したブロックの実機確認」を進めます。
pogot（V2）から始め、V1のgepitは後にします。

1. 確認用のMakeCodeプログラム（必要なBluetoothサービスと、イベントの送受信を入れたもの）と、
   Scratchでの確認手順の表を用意します。必要なサービスはs3hのREADMEの表にあります。プログラムはまだ作っていません。
2. 確認は、ユーザーがMakeCodeでhexを作って書き込み、Scratchのブロックを実行して行います。

あわせて、s3hのREADMEの記述を直します。コンパスの校正が「reflashing」の後も残るとありますが、2026-12-16の
V1の確認では残りませんでした（worklogに記録あり）。V2でも確かめてから直します。

## 状態

- 未コミット・未pushの変更はありません（scratch-editor、s3h、jtScratch）。
- 2026-12-21はTelloのbacklogを進め、この引き継ぎは後回しにしました（worklogに記録あり）。
- pogotとgepitには、UART版のhex（`jtscratch-uart-v2.hex`、`jtscratch-uart-v1.hex`）が入っています。
- s3hとeditorは、ユーザーが自分のターミナルで起動します。

## このセッションを行ったマシンだけにあるもの

- s3hに直接命令を送る確認用スクリプト（`seq.js`、`alt.js`、`drop.js` など）が、Windowsの
  `%LOCALAPPDATA%\Temp\jtscratch-check` にあります。使い方は各ファイルの先頭にあります。
  micro:bitの確認がすべて終わったら、このフォルダーを削除します（ユーザーと約束済み）。別のマシンで始めた場合は、
  この項目を `records/backlog.md` に移します。
