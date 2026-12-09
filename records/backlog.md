# jtScratch バックログ

未検証の事項、未実装の要素、見直しの候補など、これから実施することを記録します。
対応した事項は [worklog.md](worklog.md) に対処の内容を記録し、この一覧から外します。

移行段階（旧版から現行版への移行）で未検証・未実施のまま残った事項は、アーカイブ
[s3h_migration_issue.md](migration/s3h_migration_issue.md) の末尾
「移行段階から開発段階への引き継ぎ事項」に一覧があります。アーカイブは更新しないため、
そこに挙げた事項に着手するときは、この一覧に移してから進めます。

## jtScratch（環境・コマンド）

- **有効化時にs3hを必須としない制限の見直し**：[AGENTS.md](../AGENTS.md) のインストール仕様と
  [README.md](../README.md) では、有効化時にs3hを必須としていません。移行段階でs3hのインストールが
  Bluetooth関連のネイティブモジュールのビルドで失敗していたことが理由です。現在はs3hを
  `--omit=optional` で問題なくインストールできるため、この制限をなくしてよいかもしれません。
  変更する場合は、`scripts/activate`・`scripts/install`、README.md、AGENTS.md、回帰テストをあわせて見直します。
- **npm 11の `allowScripts` の警告**：Windows npmでのインストール時に、`canvas`、`esbuild`、
  `@parcel/watcher`、`playwright-chromium` などについて
  `install scripts not yet covered by allowScripts` の警告が出ます。警告だけで済んでいるのか、
  スクリプトが実行されていないのかは未確認です。
- **npmの監査（audit）による待ち時間**：インストールの最後にnpmが何も表示しないまま監査を行うため、
  止まったように見えます（メッセージで案内するよう対処済み）。`--no-audit` で監査を省く案もありますが、
  脆弱性の報告が出なくなるため採用していません。
- **installのパーミッション復元の実環境での確認**：npmが変えた `package.json`・`package-lock.json` の
  パーミッションを戻す処理（jtScratch `e77f5a6`）は、模擬テストでしか確認していません。次に実環境で
  `jtScratch install` を実行したときに `Restored the file mode of ... changed by npm.` が表示され、
  installの後に各リポジトリの `git status --short` が空になることを確認します。
- **別のマシンでの開発サーバーの変更検出の確認**：`start editor` の実行中にVMを編集して反映されること
  （scratch-editor `66b2139b7`）は、1台のWindowsでしか確認していません。
- **開発上の注意の置き場所**：[worklog.md](worklog.md) に残した開発上の注意（UTMの証明書、
  Windows側でのテスト実行など）を、AGENTS.mdやREADME.mdへ移すかを検討します。

## micro:bit（s3h・jtV2micro:bit）

次の事項は、アーカイブの引き継ぎ事項にも含まれます（push、通知の間引き、V2の未校正の判定、
第2段階のブロック、値の解釈の分担）。ここでは、検討の材料を補足します。

- **コンパスの校正状態の真偽値ブロック（候補）**：方角は数値として使うため、未校正でも案内の文は返さず、
  空の値のままとし、案内は「micro:bitからの返答」に出します。切り分け用に「コンパスが校正されている」の
  ようなブロックを検討します。V1は方角が空かどうかで判定できますが、V2は未校正でも0を返すため
  別の判定方法が必要です。
- **第2段階のブロック**（加速度、温度、端子など）：移行段階では取り下げました。開発段階で改めて要否を決めます。
- **s3hの `addDeviceInfo` の上書き**：[jtWebSockRepeater.js](../repos/s3h/src/jtWebSockRepeater.js) の
  `addDeviceInfo` で上書きを指定すると、`removeDeviceInfo` を `this.` なしで呼んでいるためエラーになるはずです。
  現在の呼び出しは上書きを指定していないため、影響は出ていません。実装が中途半端な状態です。
