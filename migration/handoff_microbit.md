# micro:bit対応の引き継ぎメモ（2026-12-09）

別のマシン・新しいセッションでmicro:bit対応を続けるためのメモです。
経緯と検証の詳細は [s3h_migration_issue.md](s3h_migration_issue.md) の
「Bluetooth」節（特に「s3h本体への組み込み」「Scratch拡張jtV2micro:bitの実装」）を参照してください。

## 現在の状態

| リポジトリ | ブランチ | 最新の関連コミット |
|---|---|---|
| s3h | `dev_3.0` | `cecfa6e` feat: add micro:bit forget command and quiet polling logs |
| scratch-editor | `jtScratch-desktop` | `2a04a0750` fix(vm): call the micro:bit compass "コンパス" in jtV2micro:bit |
| jtScratch | `main` | install・文書の改善と、V1の確認結果を記録したこのメモ |

pushの状況は各リポジトリの `git status` で確認してください。

- s3hはBLEを `utilityProcess` のBLEホスト（`jtDevBLE.js`）で動かし、監視役（`jtDevBLEHost.js`）が
  再起動を担います。nobleが落ちてもs3h本体は落ちません。WSRの `microbit` ターゲットで
  `scan`・`connect`・`disconnect`・`status`・`read`・`write`・`notified`・`forget` を受け付け、
  GATTの値は16進文字列のまま中継します。
- Scratch拡張jtV2micro:bitは、接続（5文字の名前）、切断、接続状態、ボタンのハット（イベント型）と
  真偽値、文字・LED表示、消去、方角、コンパスの校正（V2のみ）、返答のブロックを持ちます。
  値の解釈は拡張側で行う暫定の分担です。
- V2の実機で、上記のブロックをすべて確認済みです。
- V1の実機でも確認済みです（2026-12-09、下記「V1の確認結果」）。

## 残りの作業（推奨順）

1. **`start editor` 実行中のVMの変更の反映**（次に行う作業）：GUIのwebpack設定が
   `resolve.symlinks: false` のため、VMは `node_modules/@scratch/scratch-vm/src/...` 経由で読み込まれ、
   webpack 5の `snapshot.managedPaths`（既定で `node_modules`）として扱われているとみられます。
   VMや拡張を編集しても、`jtScratch start editor` を起動し直すまで反映されませんでした。
   GUIのwebpack設定で `@scratch` のworkspaceを管理対象から外して反映を確認し、
   AGENTS.mdの検証記録（一時コピーでの検証）を実態に合わせて直します（AGENTS.mdは事前に方針を確認）。
2. **配布版とソース変更時の自動再起動の確認**：`jtScratch build dist` の配布物で拡張を使う確認と、
   `jtScratch start s3h` 実行中にs3hのソースを変更したときの自動再起動（実環境では未検証）。
3. **第2段階のブロック**：加速度、温度、端子など。
4. **s3hからScratchへの通知（push）**：現在は拡張がボタンを100msごとにポーリングしており、
   短い押下を取りこぼす場合があります。磁力計の通知が頻繁に流れる件（購読の絞り込み・間引き）も未対応です。
5. **コンパスの校正状態の真偽値ブロック（候補）**：方角は数値として使うため、未校正でも案内の文は返さず、
   空の値のままとします。切り分け用に「コンパスが校正されている」のようなブロックを第2段階で検討します。
   V1は方角が空かどうかで判定できますが、V2は未校正でも0を返すため別の判定方法が必要です。

## V1の確認結果

V1はボタン・LED・磁力計の3サービスを開始するとメモリ不足（エラー020）で起動しないため、
2つのプログラムに分けて確認しました（2026-12-09）。

1. ボタン・磁力計のプログラム: 接続（返答が「…(V1) に接続しました。」）、ボタン、方角、
   「コンパスを校正する」、切断を確認しました。未校正の方角は空の値で、校正を促す案内は
   「micro:bitからの返答」に出ます。校正ブロックはV1へ書き込まず、本体で校正するよう案内します。
   LEDサービスがないため、文字・LED表示ではサービスが有効でないことを伝える案内が出ます。
2. ボタン・LEDのプログラム: V1で起動し、文字表示、LEDマトリクス表示、消去を確認しました。

## 作業上の注意

- 開発環境の準備は `jtScratch install` に一本化しています。nobleのHCI用のoptional依存関係は使いません
  （s3hは `--omit=optional` でインストールされます）。
- 学内ネットワークのUTMがHTTPSを検査するため、WSLでは `nvm install` などが証明書エラーになる場合があります。
  WindowsにあるUTMのルート証明書（SHA-1 `D1E88C04E83772A7E82C5C47D5F0527B05A07B18`）をPEMで書き出し、
  `/usr/local/share/ca-certificates/` に置いて `sudo update-ca-certificates` を実行すると解消します。
- 依存関係はWindowsのnpmで導入されているため、VM・s3hのテストとESLintはWindows側のNode.jsで実行します。
  例（WSLから、scratch-vmのディレクトリで）:
  `cmd.exe /c "node ..\..\node_modules\tap\dist\esm\run.mjs --disable-coverage test\unit\test_extension_jtv2microbit.js test\integration\internal-extension.js"`
  s3hのテストは [s3hのREADME](../repos/s3h/README.md) にある `node --test` のコマンドをWindows側で実行します。
- VMの統合テストは、s3hが起動中だとポート5963に接続して終了せずタイムアウトします。s3hを止めてから実行します。
- `jtScratch start editor` の実行中にVM（拡張を含む）を変更した場合は、現状では起動し直すまで反映されません。
- `jtScratch start` をエージェントのバックグラウンドで起動して止めると、Ctrl+Cの処理が走らず
  Windows側のプロセスが残ります。editorとs3hは、ユーザーのターミナルで起動してもらうのが確実です。
  残った場合は、コマンドラインの `jtScratch-start-…` のトークンを指定して `scripts/windows-stop.ps1` で止めます。
- 作業の進め方は [AGENTS.md](../AGENTS.md) に従います。jtDevice配下の未実装の仕組み（`jtDevREST.js` など）は変更しません。
