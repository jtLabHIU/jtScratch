# micro:bit対応の引き継ぎメモ（2026-12-09）

別のマシン・新しいセッションでmicro:bit対応を続けるためのメモです。
経緯と検証の詳細は [s3h_migration_issue.md](s3h_migration_issue.md) の
「Bluetooth」節（特に「s3h本体への組み込み」「Scratch拡張jtV2micro:bitの実装」）を参照してください。

## 現在の状態

すべてコミット・push済みです。

| リポジトリ | ブランチ | 最新の関連コミット |
|---|---|---|
| s3h | `dev_3.0` | `cecfa6e` feat: add micro:bit forget command and quiet polling logs |
| scratch-editor | `jtScratch-desktop` | `70158f9a8` feat(vm): add micro:bit blocks to jtV2micro:bit through jtS3H |
| jtScratch | `main` | `51e8244` fix: stop s3h Electron on Ctrl+C of start s3h、およびこのメモ |

- s3hはBLEを `utilityProcess` のBLEホスト（`jtDevBLE.js`）で動かし、監視役（`jtDevBLEHost.js`）が
  再起動を担います。nobleが落ちてもs3h本体は落ちません。WSRの `microbit` ターゲットで
  `scan`・`connect`・`disconnect`・`status`・`read`・`write`・`notified`・`forget` を受け付け、
  GATTの値は16進文字列のまま中継します。
- Scratch拡張jtV2micro:bitは、接続（5文字の名前）、切断、接続状態、ボタンのハット（イベント型）と
  真偽値、文字・LED表示、消去、方角、方位磁針の校正（V2のみ）、返答のブロックを持ちます。
  値の解釈は拡張側で行う暫定の分担です。
- V2の実機で、上記のブロックをすべて確認済みです。

## 残りの作業（推奨順）

1. **V1での拡張の確認**（次に行う作業）
2. **配布版とソース変更時の自動再起動の確認**：`jtScratch build dist` の配布物で拡張を使う確認と、
   `jtScratch start s3h` 実行中にs3hのソースを変更したときの自動再起動（実環境では未検証）。
3. **第2段階のブロック**：加速度、温度、端子など。
4. **s3hからScratchへの通知（push）**：現在は拡張がボタンを100msごとにポーリングしており、
   短い押下を取りこぼす場合があります。磁力計の通知が頻繁に流れる件（購読の絞り込み・間引き）も未対応です。

## V1の確認手順

1. MakeCodeで、ボタン・LED・磁力計のBluetoothサービスを開始するプログラムをV1に書き込みます。
   V1はサービスを3つ開始するとメモリ不足（エラー020）になるため、必要なサービスに絞ります。
2. ターミナルを2つ開き、`jtScratch start s3h` と `jtScratch start editor` をそれぞれ実行します。
3. ブラウザで http://localhost:8601/ を開き、拡張機能「jtV2micro:bit」を追加します。
4. 「micro:bit [名前] に接続する」を実行し、返答が「…(V1) に接続しました。」になることを確認します。
5. ボタン、文字・LED表示、方角を確認します。V1は未校正だと方角が空の値になり、校正を促す案内が出ます。
6. 「方位磁針を校正する」は、V1では書き込みを行わず、本体で校正するよう案内することを確認します
   （V1はBluetoothからの校正要求でハングするため）。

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
- `jtScratch start` をエージェントのバックグラウンドで起動して止めると、Ctrl+Cの処理が走らず
  Windows側のプロセスが残ります。editorとs3hは、ユーザーのターミナルで起動してもらうのが確実です。
  残った場合は、コマンドラインの `jtScratch-start-…` のトークンを指定して `scripts/windows-stop.ps1` で止めます。
- 作業の進め方は [AGENTS.md](../AGENTS.md) に従います。jtDevice配下の未実装の仕組み（`jtDevREST.js` など）は変更しません。
