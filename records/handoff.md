# 引き継ぎ（2026-12-25）

## 次に行うこと

- backlogの「実現に向けた進め方」の手順1（MakeCodeの拡張機能 `pxt-jtscratch`）に取りかかる。
  最初にリポジトリ `jtLabHIU/pxt-jtscratch` を作る必要があり、MakeCodeにログインして「GitHubリポジトリを作成する」を押すのはユーザー。
  取りかかるときに、エージェントからユーザーに頼む。
- 手順1では、Bluetoothの送り出しを通知で送る独自のサービス（C++）にするかも決める
  （backlogのmicro:bit拡張機能の見出しにある既知の問題）。

## 未コミット・未pushの変更

- jtScratch：`AGENTS.md`・`records/backlog.md`・`records/worklog.md` と、この `records/handoff.md` が未コミット（この引き継ぎでコミットする予定）。
  未pushのコミットは `b0a6652`・`5754dd0`。
- s3h：`4335ad3`・`f5f68d7`・`d2d7321`・`3db31f4` が未push。作業ツリーに変更はない。
- scratch-editor：`e502b09c0`・`bcb4eac5a` が未push。作業ツリーに変更はない。

## 機材と環境

- micro:bit V2は、pogot・zozugの2台を使った。zozugには最後にUART版の `jtscratch-uart-v2.hex` を書き込み、校正を済ませてある。
  pogotは電池ボックスを外してUSB給電に切り替えた。
- `jtScratch start s3h` と `jtScratch start editor` は、どちらもCtrl+Cで止めてある。
- このマシンにだけあるもの：UART版の送り出しの停止を切り分けた試験用のスクリプトの写しが、Windowsの `%TEMP%\jtuartprobe` にある
  （`uartprobe.js`・`eventprobe.js`・`hiprobe.js`・`reconnectprobe.js`。s3hにWebSocketで直接命令を送る。リポジトリには入れていない）。
  WSL側の一時フォルダーの元のファイルは、再起動で消えている場合がある。
