# jtScratch 作業記録

対応した事項について、何が問題で、どのように対処し、どう確認したかを記録します。
これから実施する事項は [backlog.md](backlog.md) にあります。
移行段階（2026年12月9日まで）の詳しい経緯は、アーカイブ
[s3h_migration_issue.md](migration/s3h_migration_issue.md) にあります。

## 2026-12-09

### micro:bit対応（jtV2micro:bit）の完了

- s3hはBLEを `utilityProcess` のBLEホスト（`jtDevBLE.js`）で動かし、監視役（`jtDevBLEHost.js`）が
  再起動を担います。nobleが落ちてもs3h本体は落ちません。WSRの `microbit` ターゲットで
  `scan`・`connect`・`disconnect`・`status`・`read`・`write`・`notified`・`forget` を受け付け、
  GATTの値は16進文字列のまま中継します（s3h `cecfa6e` まで）。
- Scratch拡張jtV2micro:bitは、接続（5文字の名前）、切断、接続状態、ボタンのハット（イベント型）と
  真偽値、文字・LED表示、消去、方角、コンパスの校正（V2のみ）、返答のブロックを持ちます。
  値の解釈は拡張側で行う暫定の分担です（scratch-editor `70158f9a8`）。
- V2の実機で、上記のブロックをすべて確認しました（2026-12-08〜09、前のPCでの作業）。
- **V1の確認**：V1はボタン・LED・磁力計の3サービスを開始するとメモリ不足（エラー020）で起動しないため、
  2つのプログラムに分けて確認しました。
  1. ボタン・磁力計：接続（返答が「…(V1) に接続しました。」）、ボタン、方角、「コンパスを校正する」、
     切断を確認しました。未校正の方角は空の値で、校正を促す案内は「micro:bitからの返答」に出ます。
     校正ブロックはV1へ書き込まず、本体で校正するよう案内します。LEDサービスがないため、
     文字・LED表示ではサービスが有効でないことを伝える案内が出ます。
  2. ボタン・LED：V1で起動し、文字表示、LEDマトリクス表示、消去を確認しました。
- **配布版の確認**：`jtScratch build dist` の配布物の `jtS3H.exe` からDesktopが起動し、V1・V2の実機を
  操作できること、Desktopを閉じるとjtS3Hも終了しプロセスが残らないことを確認しました。
- **表記の統一**：ブロックと返答の「方位磁針」を「コンパス」に統一しました（scratch-editor `2a04a0750`）。
- 引継ぎメモの手順に「ボタン・LED・磁力計のサービスを開始する」とあり、V1では `020` になる誤りがありました。
  このメモ（handoff_microbit.md）は、このworklog.mdと [backlog.md](backlog.md) に整理して廃止しました。

### install時のメッセージ（jtScratch `512bef8`）

- **問題**：Windows npmのインストールで、`Prepare script complete` の表示のあと長く止まったように見え、
  何をしているのか分かりませんでした。npmは最後のスクリプトのあと、何も表示せずに監査と仕上げを行います。
- **対処**：npmの実行前に、しばらく表示が止まる場合があることを案内し、完了時にリポジトリごとに
  完了を表示するようにしました。README.mdにも追記しました（jtScratch `0123860`）。

### npmが変えるパッケージファイルのパーミッション（jtScratch `e77f5a6`）

- **問題**：Windows npmが `package.json`・`package-lock.json` を書き直すと、中身が同じでも
  WSLから実行可能（`100755`）に見え、Gitで変更扱いになりました（scratch-editor、scratch-desktop）。
- **対処**：npm installの前後で、中身が同じでパーミッションだけが変わったファイルを調べ、
  npmの実行で新たに変わったものだけをGitに記録されたパーミッションに戻すようにしました。
  install前からの変更と中身の変更には触れません。回帰テストを追加しました。

### 開発サーバーがVMの変更を反映しない問題（scratch-editor `66b2139b7`、jtScratch `10f7609`）

- **問題**：`jtScratch start editor` の実行中にVM（拡張を含む）を変更しても、開発サーバーを起動し直すまで
  反映されませんでした。GUIのwebpack設定が `resolve.symlinks: false` のため、VMは
  `node_modules/@scratch/scratch-vm/src/...` 経由で読み込まれ、webpack 5は `node_modules` を
  `snapshot.managedPaths` として扱って個々のファイルの変更を確認しませんでした。
- **対処**：GUIのwebpack設定（開発サーバー用）で、`@scratch` のworkspaceを `managedPaths` から外しました。
- **確認**：起動し直さずに、エディターでの編集と `sed -i` による置き換えの両方が、配信される `gui.js` に
  反映されることを確認しました。AGENTS.mdの検証記録も実態に合わせて直しました。

### プロセスの停止順（jtScratch `2adbab8`）

- **問題**：`start s3h` の自動再起動時に、古いElectronが `Network service crashed` や
  `GPU process exited unexpectedly` のERRORを出していました。停止処理が子プロセスから止めていたため、
  Electronが子プロセスの異常終了とみなし、起こし直そうとしていました。
- **対処**：プロセスツリーを親から子の順に止めるようにしました。親と一緒に終了した子プロセスの
  PIDが別のプロセスに再利用されていた場合は、エラーにせず飛ばします。
- **確認**：Windowsで `start s3h` の自動再起動でERRORが出ないこと、`start s3h`・`start editor`・
  `start desktop` のCtrl+C後にプロセスが残らないことを確認しました。

### ロックのエラー文（jtScratch `a7e85b6`）

- **問題**：`start s3h` の実行中に `build dist` を実行すると
  `s3h is already being built or run by another jtScratch command.` と出て、どうすればよいかが分かりにくい状態でした。
- **対処**：Ctrl+Cで止めるか、ビルドの完了を待ってから再実行するよう案内する行を加えました。

### 文書と記録の整理

- CLAUDE.mdを追加し、AGENTS.mdを参照するようにしました（jtScratch `b52afe4`）。
- AGENTS.mdで、`repos/` のリンク先のリポジトリも作業対象とし、各リポジトリの責務を明記しました。
  scratch-desktopは原則として変更しません（jtScratch `0123860`）。
- `migration/` を `records/migration/` に移し、移行段階の記録（s3h_migration_issue.md）をアーカイブにしました。
  未検証・未実施の事項は、アーカイブの末尾「移行段階から開発段階への引き継ぎ事項」にまとめました。

### 有効化時にs3hも必須とする

- **問題**：移行段階でs3hのインストールがBluetooth関連のネイティブモジュールのビルドで失敗していたため、
  有効化時はs3hを必須としていませんでした。現在はs3hを `--omit=optional` で問題なくインストールできます。
- **対処**：`scripts/activate` のリポジトリの確認にs3hを加え、scratch-editor・scratch-desktopと同様に、
  不足していればinstall（managed activationでは `--no-clone`）を呼び出すようにしました。
  あわせて、この確認を `--no-clone` 時だけでなく直接の `jtScratch activate` でも行うようにしました
  （従来は直接呼び出しでscratch-desktopが欠けていてもinstallを呼びませんでした）。
  `scripts/install` はもともとs3hの不足を未完了（終了コード10）として扱っていたため、変更していません。
  README.md・AGENTS.mdの記載と回帰テストも合わせました。
- **確認**：回帰テスト（模擬環境）のみ。実環境での有効化は未確認です。

### npm 11の `allowScripts` の警告の調査

- **問題**：Windows npmでのインストール時に `install scripts not yet covered by allowScripts` の警告が出ており、
  警告だけで済んでいるのか、スクリプトが実行されていないのかが分かりませんでした。
- **調査**：helper（`scripts/windows-npm.ps1`）が使うnvm-windowsのnpmは11.21.3で、`strict-allow-scripts`・
  `ignore-scripts` は `false`、各リポジトリに `allowScripts` の指定はありません。npm 11.21.3のソースでは、
  `allowScripts` で明示的に `false` とされたパッケージだけがスキップされ、未承認のものは警告を出して実行されます
  （`strict-allow-scripts` が `true` のときだけエラー）。WSL側の同じnpm 11.21.3で、postinstallでファイルを作る
  ローカルの依存パッケージをインストールし、警告が出たうえでスクリプトが実行されることを確かめました。
  この警告は、新たに導入したパッケージだけでなく、依存関係ツリー内の未承認のパッケージをすべて列挙します
  （「up to date」のときにも出ます）。
- **成果物の確認**：canvas（`canvas.node`）、playwright-chromium（`%LOCALAPPDATA%\ms-playwright` のChromium）、
  esbuild・@parcel/watcher・unrs-resolver（Windows向けのパッケージ）、electron-winstaller（7z）、
  s3hのnoble（`prebuilds/win32-x64`）が揃っていました。
- **結論**：現在は警告だけで、スクリプトは実行されています。対処は行いません。
  npmの更新時に警告の扱いを確認する決まりを、AGENTS.mdの「今後の開発方針」に加えました。
- **参考**：Windowsの `%APPDATA%\npm` に古いnpm 11.1.0がグローバル導入されており、PATHではnvm-windowsのnpmより
  先にあります。helperはnvm-windowsのnpmを優先するため影響はありませんが、手作業で `npm` を実行すると11.1.0が使われます。
  scratch-desktopの `node_modules` にはlockfileにあるesbuild（scratch-l10n→tsx経由）がありませんが、
  ローカルのGUIをリンクした際に元のGUI経由の依存関係が外れたためとみられ、この警告とは関係ありません。

### npmの監査（audit）による待ち時間

- **問題**：インストールの最後に、npmが何も表示しないまま監査を行うため、止まったように見えます。
- **結論**：npm自身の動作のため、jtScratch側では待ち時間を縮めません。installがリポジトリごとに依存関係の
  インストール完了を表示し、README.mdにも説明があるため、案内はこれで足ります。`--no-audit` で監査を省くと
  脆弱性の報告が出なくなるため、採用しないことに決めました。

### 引き継ぎ事項のbacklogへの移動

- アーカイブ [s3h_migration_issue.md](migration/s3h_migration_issue.md) の末尾「移行段階から開発段階への
  引き継ぎ事項」を、すべて [backlog.md](backlog.md) へ移しました。分類はアーカイブに合わせ、Bluetoothの節は
  既存のmicro:bitの節とまとめ、重複していた第2段階のブロックは1項目にしました。アーカイブは更新していません。

### installのパーミッション復元の実環境での確認（jtScratch `e77f5a6`）

- **準備**：scratch-desktopの `package-lock.json` に、復元処理を入れる前のinstall（2026-12-08）でついた
  パーミッションだけの変更（`100644 → 100755`）が残っていました。npmの実行前からある変更は復元しない仕様のため、
  確認の前に `chmod 644` で戻し、3つのリポジトリの `git status --short` が空であることを確かめました。
- **確認**：Windowsで `jtScratch install --no-clone` を実行し、scratch-editorとscratch-desktopで
  `Restored the file mode of package-lock.json changed by npm.` が表示され、install後に3つのリポジトリの
  `git status --short` が空であることを確認しました。s3hではnpmがパーミッションを変えず、メッセージは出ませんでした。
- **あわせて分かったこと**：scratch-desktopのinstallで、esbuildなどのpostinstallが `allowScripts` の警告の対象のまま
  実行されることを実際の出力でも確かめました。また、installでDesktopのGUIリンクがレジストリ版に置き換わることが
  分かりました（次の項目で対処）。

### installでDesktopのGUIリンクを保つ

- **問題**：`build desktop` はscratch-desktopで `npm link @scratch/scratch-gui --no-save` を実行してローカルのGUIに
  リンクしますが、installの `npm install` は `package.json` のとおりレジストリ版のGUI（13.7.4-svg）に戻し、その依存関係
  （415パッケージ）を取得し直していました（約4分）。次の `build desktop` でそれらは再び外れます。
- **確認**：scratch-desktopで `npm link @scratch/scratch-gui --no-save` を2回実行しました。1回目は415パッケージを外して
  リンクし（72秒）、2回目は追加・削除なしで15秒で終わり、`package-lock.json` も変わりませんでした。
  `npm link` も `npm install` と同じく、lockfileに従って依存関係ツリー全体をインストールします。
- **対処**：helperに `desktop-install` を加え、installはscratch-desktopにこれを使うようにしました。DesktopのGUIリンクと
  Windows npmのグローバルリンクが同じGUIを指す場合だけ `npm link @scratch/scratch-gui --no-save --foreground-scripts` を、
  それ以外は従来どおり `npm install --foreground-scripts` を実行します。nvm-windowsのグローバル（`C:\nvm4w\nodejs`）は
  Node.jsのバージョンごとのディレクトリを指すため、Node.jsの更新後はグローバルリンクがなく、`npm link` がレジストリから
  取得しようとするのを避けるためです。README.md・AGENTS.mdにも記載し、ジャンクションを使った回帰テストを加えました。
- **確認**：実際のscratch-desktopで `desktop-install` を実行し、リンクを保つ処理が選ばれて12秒で終わり、
  scratch-editor・scratch-desktopの `git status --short` が空のままであることを確認しました。その後、Windowsで
  `jtScratch install --no-clone` 全体を実行し、scratch-desktopで `Keeping the Desktop link to the local GUI` が表示されて
  37秒で終わり（以前は約4分）、GUIがリンクのままで、3つのリポジトリの `git status --short` が空であることを確認しました。
  Node.js更新時の確認は [backlog.md](backlog.md) に残しました。

### リポジトリを更新するコマンド（`jtScratch repos pull|push`）

- **きっかけ**：別のマシンで開発サーバーの変更検出を確認しようとしたところ、scratch-editorが
  `origin/jtScratch-desktop` より2コミット遅れており、確認対象の修正（scratch-editor `66b2139b7`）が入っていませんでした。
  修正がないため、VMの変更は配信される `gui.js` に反映されませんでした（以前の問題の再現）。リポジトリを最新にするコマンドがありませんでした。
- **対処**：`scripts/repos` を加えました。`jtScratch repos pull|push [editor|desktop|s3h|jtScratch ...]` で、
  scratch-editor・scratch-desktop・s3hとjtScratch自体（`records/` を含む）を、追跡先とfast-forwardだけでpull・pushします。
  pullは `git pull --ff-only` で、scratch-editor・scratch-desktop・s3hでは `build`・`start` と同じロックを取ります。
  pushは追跡先をfetchし、追跡先が手元のブランチの祖先の場合だけpushします。jtScratchは最後に処理します。
  README.md・AGENTS.mdに記載し、bareリポジトリを使った回帰テストを加えました。
- **あわせて修正**：`.gitignore` の `repos`（リポジトリへのリンク用）が `scripts/repos` にも当てはまっていたため、`/repos` にしました。

### 別のマシンでの開発サーバーの変更検出の確認と、メモリ不足への対処

- **確認の準備**：このマシン（メモリ7.8GB）のscratch-editorには `66b2139b7` が入っていなかったため、
  `jtScratch repos pull` で最新にしてから確認しました。
- **問題**：`start editor` の実行中にVM（jtMesh）を編集すると、変更は検出されて再コンパイルが始まりましたが、
  出力の段階で `JavaScript heap out of memory`（ヒープ約1,976MB）となり、開発サーバーが終了コード134で異常終了しました。
  Node.jsのヒープ上限は搭載メモリに応じて決まり、8GBのマシンでは約2GBです。最初のコンパイルは収まりますが、
  再コンパイルでは前回の結果も抱えるため上限を超えます。前回の確認はメモリの多いマシンだったため表に出ませんでした。
- **対処**：`scripts/windows-npm.ps1` で、`start editor`（`workspace-start`）のときだけ、Windows側の `NODE_OPTIONS` が
  空なら `--max-old-space-size=4096` を設定するようにしました。README.mdの「Memory requirements」に記載し、回帰テストを加えました。
- **確認**：このマシンで `start editor` の実行中に、WSLからの `sed -i` でjtMeshに目印を加えると、起動し直さずに18秒で
  配信される `gui.js` に反映されました。目印を消すと5秒で反映され、2回の再コンパイルで開発サーバーは落ちませんでした。
  scratch-editorの作業ツリーは元に戻しました。

### このセッションの終了時の状態

- 移行段階を終え、記録を `records/` に整理したところでセッションを終えました。次の作業は別のマシンで行います。
- 第2段階のブロックは取り下げました。次に何をするかは、[backlog.md](backlog.md) とアーカイブの引き継ぎ事項から
  開発段階の計画として別途決めます。
- 別のマシンでは、各リポジトリを最新にしてから `jtScratch install --no-clone` を実行し、
  backlog.mdの「installのパーミッション復元の実環境での確認」もあわせて確認します。

## 2026-12-10

### クローン先を切り替えるコマンド（`jtScratch repos switch`）

- **きっかけ**：リポジトリの格納先を別の場所（別ドライブを含む）へ移せるようにしたいという要望がありました。
- **検討**：フォルダーの移動では、`node_modules/@scratch` とWindows npmのグローバルリンクにある絶対パスのジャンクションが切れます。
  また、WSLの `mv` でドライブをまたぐと、ジャンクションがWindowsから読めなくなるおそれがあります（未確認）。
  このため移動はせず、新しい場所に用意してから切り替える形にしました。
- **対処**：`jtScratch install <別の場所>` を、エラーではなくy/Nの確認のうえで切り替えるようにし、
  `jtScratch repos switch <場所>` をその入口として加えました。
  - 旧クローン先に未コミットの変更、未pushのコミット、stash、途中のGit操作があれば、内容を表示してエラーにします。
    `build`・`start` の実行中、端末がない場合、`--no-clone` の場合もエラーです。
  - 新しい場所に既存のリポジトリがあれば、依存関係のインストール前に `git pull --ff-only` で更新し、できなければ
    エラーにします。古いソースや `.nvmrc` のまま準備するのを避けるためで、通常の `install` ではpullしません。
  - クローンと依存関係のインストールを終えてから、`node_modules/@scratch` のリンク先を確認し、旧GUIを指す
    グローバルリンクを外して（残っていると次の `build desktop` の `gui-register` がエラーになるため）、
    最後に `repos` を張り替えます。途中で失敗した場合、`repos` は旧クローン先のままです。
  - 切り替え後は続けて有効化し（インストールは繰り返しません）、有効化済みのシェルで終わります。
  - 旧クローン先は削除せず、生成物は引き継ぎません。
- **あわせて変更**：引数なしの `install` は、`repos` のリンクがあればそのリンク先を使うようにしました。
  従来は既定の場所を見るため、切り替え後に実行すると元の場所へ戻そうとしてしまうためです。
- **確認**：回帰テスト（切り替えは模擬環境、グローバルリンクの削除はWindowsの一時ディレクトリ）のみ。
  実環境での確認は下記のとおりです。

- **実環境での確認**：存在しない場所（`F:`）への切り替えと、editor・s3hの起動を確認しました。
- **`--force-clean` の追加**：11月の移行作業中の古いクローン先へ切り替えると、npmが書き換えたとみられる
  `package-lock.json` の変更のためpullできず、エラーになりました。ブランチも `develop` で、依存関係もLinux用だったため、
  pullできても使えない状態でした。このような場所を使い直せるよう、切り替え先の3つのリポジトリを、
  未コミットなどの有無を調べずに削除してクローンし直す `--force-clean` を加えました。確認は回帰テストのみです。

### 使っていないクローン先を削除するコマンド（`jtScratch repos delete`）

- **きっかけ**：切り替え後に残る旧クローン先を、安全に削除できるようにしたいという要望がありました。
- **対処**：`jtScratch repos delete <場所>` を加えました。`repos` のリンク先やその上位・配下、未コミットなどが残る場合、
  `build`・`start` の実行中はエラーにし、y/Nの確認のうえで3つのリポジトリだけを削除します。それ以外のファイルは
  残し、空になった場合だけその場所も削除します。未コミットなどの確認は切り替えと共通にし、
  `scripts/repository-checks.sh` に置きました。
- **確認**：回帰テストのみ。Windowsの一時ディレクトリでは、ジャンクションの先を消さずに削除できることを確認しました。
  実環境での確認は下記のとおりです。

- **実環境での確認**：`repos delete` のあとの `repos switch` が成功し、有効化時のビルドまで完了しました。
  その後、`jtScratch start desktop` でDesktopの起動も確認しました。

### Node.js更新時のDesktopのGUIリンクの確認

- **方法**：`repos switch` の後、Windows側でグローバルリンクとNode.js 24.23.0を削除して24.22.2に切り替え、
  `logs/node-update.state` を消して有効化し、Node.jsの更新が必要な状態を再現しました。
- **結果**：installは想定どおり `npm link` ではなく `npm install` を使い（`Keeping the Desktop link` が出ない）、
  その後の `build desktop --refresh` でDesktopのGUIがscratch-editorのGUIにリンクし直されました。
  更新の記録も残り、有効化は最後まで通りました。

## 開発上の注意（2026-12-09時点）

作業の中で分かった注意点と、その対処です。AGENTS.mdやREADME.mdへ移すかは [backlog.md](backlog.md) で検討します。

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
- etrobo環境の `git` は、etroboのPATHを外して実行するラッパーです。nvmのNode.jsもPATHから外れるため、
  scratch-editorのコミット時のフック（commitlint）がシステムのNode.js v12で動いて失敗します。
  nvmで `.nvmrc` のNode.jsを有効にし、`/usr/bin/git` でコミットします。
- jtDevice配下の未実装の仕組み（`jtDevREST.js` など）は変更しません。
