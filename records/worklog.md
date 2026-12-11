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
  GATTの値は16進文字列のまま中継します（s3h `0d2352c` まで）。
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

### 開発サーバーで作るページの絞り込みの見送り

- `start editor` の開発サーバーがコンパイルするページを `gui` だけに絞る案は、ヒープ上限の引き上げ（4096MB）後の動作が
  安定しているため、見送りました。遅さやメモリ不足が再び問題になった場合に、改めて検討します
  （scratch-editorのwebpack設定の変更になります）。

### 時間に左右される回帰テストの扱い

- 原因不明で1件だけ失敗した件（2026-12-09）は、個別の課題ではなく方針として扱うことにし、失敗時の対応を
  [AGENTS.md](../AGENTS.md) の「ビルドと検証」に記載して、backlog.mdから外しました。

### 開発上の注意の振り分け

- この記録の末尾にあった「開発上の注意（2026-12-09時点）」を、主に誰の操作に関わるかで振り分けました。
  - ユーザーの操作（学内ネットワークのUTMの証明書）は、[README.md](../README.md) へ移しました。
  - エージェントの操作（Windows側でのテスト、コミットの手順など）は、[AGENTS.md](../AGENTS.md) の
    「エージェントが作業するときの注意」へ移しました。

### 新規クローンからの再現の確認

- `repos switch` で新しくクローンした場所（`F:`）で、手修正なしにインストール、editor・s3h・Desktopの起動、
  `jtScratch build dist` が通り、配布物の `jtS3H.exe` からDesktopが起動することを確認しました。

### 配布物へのビルド用一時フォルダーの混入（s3h `946c2e3`）

- **問題**：s3hの配布物の `resources/app` に、ビルド用の一時フォルダー `.jts3h-build-…`（358MB、Electronの写し）が
  混入していました。electron-builderの `files` が、出力先の `jtS3H-win32-x64` だけを除外していたためです。
- **対処**：s3hの `package.json` の `files` に `.jts3h-build-*` の除外を加えました。
- **確認**：`jtScratch build s3h` が成功し、`resources/app` に一時フォルダーが入らないことを確認しました。

### `repos switch --force-clean` の実環境での確認

- ユーザーが実際の格納先で実行し、問題なく動作することを確認しました。

### 配布物の起動中のビルドの中止（jtScratch・s3h `6b6e8ee`）

- **問題**：配布物の起動中に `jtScratch build s3h`・`build dist` を実行すると、使用中のファイルで止まる前に
  古い配布物の一部が削除され、配布物が壊れました。
- **対処**：s3hの `scripts/package-windows.ps1` で、配布物内の実行ファイルが使用中かどうかを、パッケージの生成前と
  古い配布物の削除の直前に調べ、使用中なら配布物に触れずに中止するようにしました。実行中の実行ファイルは
  書き込み用に開けないことで判定します。`build dist` では、時間のかかるDesktopのビルドの前にも
  `-CheckRunning` で調べます。
- **確認**：s3hとjtScratchの回帰テストを追加し、通ることを確認しました。s3hのテストでは実際のWindowsプロセスを使い、
  確認の処理を外すと失敗することも確かめました。実際の配布物は、起動していない状態で中止されないことを
  確認し、起動中に中止されることは、ユーザーが `jtScratch build s3h` で確認しました。

### s3hのビルド開始直後に長く止まる問題（s3h `6b6e8ee`）

- **問題**：`jtScratch build s3h` が、最初の表示のあと2分ほど止まったように見えました。`scripts/build.command` が
  外部アプリの一致を `cmp` で確認しており、WSLからWindowsのドライブへのアクセスでは非常に遅いためでした
  （112MBの `ffplay.exe` で約90秒）。同じ確認はパッケージの生成後にもあります。
- **対処**：`cmp` をSHA-256の比較に置き換えました。確認する内容は変わりません。
- **確認**：s3hのビルドの回帰テストが通ることと、実際のファイルの比較が約4秒で終わることを確認しました。

### 中断した `repos delete` のやり直し

- **問題**：`jtScratch repos delete` を途中で止めると `.git` がなくなったフォルダーが残り、次の実行では
  Gitリポジトリではないというエラーになって、残りを削除できませんでした。
- **対処**：Gitリポジトリとして使えないフォルダーも、確認のうえで削除するようにしました。未保存の作業の有無は
  調べられないため、y/Nの確認で警告を表示します。シンボリックリンクや、別のリポジトリのworktreeは、これまでどおり
  エラーにします。また、削除の最初に `.git/HEAD` を消し、どこで止めても途中のファイルの欠けが未コミットの変更と
  判定されずに、やり直せるようにしました。
- **確認**：回帰テストを追加し、通ることを確認しました。

### 作り直した配布物の起動確認

- 一時フォルダーの混入を直した後の配布物（s3h `946c2e3`）で、ユーザーが `jtS3H.exe` を起動し、
  Desktopも起動することを確認しました。

### 削除した格納先を指すグローバルリンク（jtScratch）

- **問題**：Windows npmのグローバルリンクはNode.jsのバージョンごとにあり、使用中でないバージョンに、削除済みの
  格納先を指すリンクが残る場合があります。そのバージョンに切り替えると、行き先を解決できず、`build desktop` の
  `gui-register` や `repos switch` の `gui-unregister` がエラーになります。
- **対処**：行き先が存在しないリンクだけを外して、処理を続けるようにしました。行き先が実在する別の格納先の場合は、
  これまでどおりエラーにします。
- **確認**：回帰テストを追加し、通ることを確認しました。実環境での再現は難しいため、確認しないことにしました。

### 古い格納先の削除

- ユーザーが `jtScratch repos delete` で `/mnt/c/Users/jt/jtScratchRepos` と `/mnt/f/jtScratchRepos2` を
  削除しました。前者は削除を途中で止めた状態からのやり直しで、最後まで削除できました。

### 配布物の重複ファイルの削減（s3h `6b6e8ee`）

- **問題**：配布物（1790MB）に、`packages`（334MB）と `asset`（112MB）が最上位と `resources/app` の両方に
  入っていました。実行時に使うのは `resources/app/asset` と、最上位の `asset/icon.png` だけでした。
- **対処**：`resources/app/packages` をelectron-builderの対象から除きました。最上位の `packages` は、外部アプリの
  ライセンスと文書だけにしました。最上位の `asset` は作らず、アイコンは起動時のフォルダーではなく、アプリの場所を
  基準に読むようにしました（`src/startup.js`）。
- **確認**：s3hのビルドの回帰テストと、実際の `jtScratch build s3h` が成功し、配布物が1012MBになったことを
  確認しました。この配布物で、起動、トレイのアイコンの表示、Wi-Fiの処理、Telloの映像表示が正常なことを、
  ユーザーが確認しました。

### GUI 15.4.0とDesktopの互換性の検証

- **範囲**：ブラウザ版と同じGUI・VMを使う部分は除き、Desktopでしか壊れない部分に絞りました。インターネットが必要な
  拡張、使わない機器の拡張、素材を読むworker（Desktopでは元々動かない）は対象外としました。
- **静的な確認**：ライブラリーの素材1,347個が配布物に揃い、MD5も一致すること、Desktopが使うGUIの機能・設定の
  名前が15.4.0に残っていることを確認しました。
- **実際の操作での確認**：配布版の `jtS3H.exe` で、次の8項目が問題ないことをユーザーが確認しました。
  1. スプライト・背景・音・絵・変数・jt拡張のブロックを含むプロジェクトの保存
  2. Desktopを起動し直しての、1のプロジェクトの読み込み
  3. ブラウザ版のeditorとの、プロジェクトの相互の読み込み
  4. 以前のjtScratchで作った `.sb3` の読み込み
  5. ネットワークを切った状態での、スプライト・背景・音の追加
  6. 録音と、拡張機能「ビデオモーションセンサー」でのカメラの使用
  7. 音楽・ペンのブロックと、チュートリアルの表示
  8. 変更を保存せずに閉じるときの確認

### 依存関係の脆弱性の調査

- **方法**：3つのリポジトリで `npm audit`（lockfileのみ、変更なし）を実行し、検出されたパッケージが配布物に
  入っているかをソースマップと配布物の中身で調べ、入っているものは使われ方を確認しました。
- **結果**：検出はs3h 15件、scratch-desktop 71件、scratch-editor 127件でした（影響を受けるパッケージ数）。
  s3hの配布物に入るものは0件です。scratch-desktopは全依存が開発用の扱いで、本番0件という表示は
  当てになりません。Desktopの画面に入るDOMPurify、hull.js、decode-uri-component、cookie、uuidなどは、
  問題のある使い方をしていないか、影響が小さいものでした。残りはビルド・テスト用です。
- **`npm audit fix`**：写しのlockfileで試すと、15→12件、71→64件、127→121件にしか減らず、関係のないパッケージも
  変わるため、実行しません。`--force` も、electron-builderを26から25へ下げるなどの提案を含むため、実行しません。
- **見つかった事項**：`npm audit` に出ないElectron 42系の更新終了、s3hのWebSocketの接続元の制限、SSIDを含む
  コマンドの組み立てを、backlog.mdに加えました。

### s3hのWebSocketの接続元の制限（s3h `3f39a52`）

- **問題**：ポート5963を全ネットワークで待ち受け、接続元も確認していなかったため、同じLANの端末や、ブラウザーで
  開いた他のWebサイトからもs3hを操作できる状態でした。
- **対処**：現在の用途に合わせ、127.0.0.1だけで待ち受けるようにしました。また、Originを確認し、Desktop（`file://`）、
  localhostなどで開いたeditor、ブラウザー以外（Originなし）だけを受け付けるようにしました。
- **確認**：s3hのテスト104件が通りました。Electronで `file://` のページから接続したときのOriginが `file://` で
  あることも、実際に動かして確かめました。Meshのポート42001は、他のPCとの通信が目的のため変更していません。
  `start editor` と配布版のDesktopの両方から、s3hを使うブロックが動くことを、ユーザーが確認しました。

### 開発サーバーの `/jtS3H` の中継の削除（scratch-editor `5952c2bae`・s3h `3f39a52`）

- **問題**：editorの開発サーバーは全ネットワークで待ち受け、`/jtS3H` をs3hに中継する設定があったため、`start editor` の
  実行中は、s3hの接続元の制限を避けられる可能性がありました。helperはs3hに直接接続するため、中継は使われていません。
- **対処**：scratch-editorの `packages/scratch-gui/webpack.config.js` から中継の設定を削除し、s3hのREADMEにあった
  中継を加える手順も削除しました。
- **確認**：webpackの設定が読み込め、中継がなくなったことを確認しました。

### jtS3Hの終了時にWi-Fiが切断される問題（s3h `3f39a52`）

- **問題**：jtS3Hを使っていると、気が付くとWi-Fiが切断されている場合がありました。終了処理の `stop()` が、Telloを
  使っていなくても `netsh wlan disconnect` を実行していたためです。Windowsの接続記録にも、ユーザーによる切断が
  残っていました。`start s3h` をCtrl+Cで止めた場合は、終了処理が走らないため起きません。また、Telloの切断ブロックでは、
  元のWi-Fiに戻す処理が「終了中」の印のために飛ばされる状態でした（コードからの推測）。
- **対処**：終了時は、s3hがつないだTelloに接続中の場合だけ切断し、つなぐ前のWi-Fiに戻すようにしました。切断ブロックの
  後も同じWi-Fiに戻します。戻す先は、起動後に最初に使ったWi-Fiではなく、Telloにつなぐ直前のものです。
  終了時は、この処理が終わるのを最大15秒待ちます。
- **確認**：s3hのテスト113件が通りました。Electronでの実際の起動と終了でも、Telloを使わない場合はWi-Fiの切断が
  実行されず、終了処理の完了を待つことと、処理が終わらなくても15秒で終了することを確認しました。
  配布版の `jtS3H.exe` で、Telloを使わずに閉じてもWi-Fiが切れないことを、ユーザーが確認しました。
  Telloを使う場合の確認は、実機がないためbacklog.mdに残しています。

### SSIDによる任意のコマンドの実行（s3h `4a60cf2`）

- **問題**：`jtWiFi.js` がSSIDをそのまま `cmd.exe` のコマンドに埋め込んでいたため、細工されたSSIDのアクセスポイントに
  つなぐと、任意のコマンドが実行される状態でした。接続していない名前を使った無害な試験で、実際に実行されることを
  確認しました。
- **対処**：SSIDを含む `netsh` は、シェルを通さずに引数を直接渡して実行するようにしました
  （`jtShell.js` の `execFilePromise`）。保存済みのWi-Fiのパスワードを読み取る `getPassword` は、SSIDをコマンドに
  埋め込んでいたうえ、結果が使われていないため削除しました。
- **確認**：同じ細工をしたSSIDでもコマンドが実行されず、空白・日本語・記号を含む名前が `netsh` に正しく渡ることを、
  Windows上で確認しました。s3hのテスト116件も通りました。実際のWi-Fi接続は未確認です。

### デバッグ用ポート5964の廃止（s3h `fe3b5a8`）

- **問題**：s3hの `jtDebugConsole.js` がデバッグ用にポート5964を全ネットワークで待ち受けていました。LANの端末から
  ログを見られるうえ、接続がない間はログがメモリにたまり続けます。例外は `{}` としか表示されませんでした。
- **対処**：開発サーバーでログを見られるようになり不要になったため、待ち受けとログの蓄積をやめ、コンソールへの
  出力（`logger.log`）だけを残しました。例外などの内容も表示されるようにしました。
  元の待ち受けの実装は、参考のためコメントアウトで残しています。
- **確認**：このポートを使う処理が他にないことを、4つのリポジトリの検索で確認しました。s3hのテスト117件も通りました。

### Electronのバージョンの方針

- Electronは、大元のScratch（scratchfoundation/scratch-desktop）と同じバージョンを使う方針とし、
  [AGENTS.md](../AGENTS.md) に記載しました。2026-12-10時点の大元の `develop` は42.11.18で、現在のバージョンと
  同じため、更新は行わず、backlog.mdから外しました。

### DOMPurifyの更新の方針

- DOMPurifyの更新も、大元のScratch（scratchfoundation/scratch-editor）の対応に合わせることとし、backlog.mdから
  外しました。2026-12-10時点の大元の `develop` は3.5.1に更新済みのため、次に大元の変更を取り込むときに
  更新されます。現在のscratch-editorは3.4.17です。

### 壊れた `.sb3` をDesktopに直接渡したときの動作と、大元の不具合への方針

- **問題**：壊れた `.sb3` を `Scratch 3.exe` にドロップして起動すると、エラーが表示されず、ステージもスプライトも
  ない画面になります。正常な `.sb3` は開けます。`jtS3H.exe` からの起動では、この処理は通りません。
- **原因**：Desktopは起動時に、GUIのファイル読み込み中の状態（`LOADING_VM_FILE_UPLOAD`）を使って読み込みます。
  GUIの `sb-file-uploader-hoc.jsx` は、選択されたファイルがないため読み込みを取り消し、状態が食い違います。
  その結果、`ScratchDesktopGUIHOC.jsx` の `onLoadedProject` が例外で止まり、エラー表示に届きません。
  エラー表示の処理も、現在のElectronにはない `remote` を使っています。正常なファイルでも同じ例外は起きます。
- **対処**：scratch-editorとscratch-desktopにもともと存在する不具合は修正せず、大元の更新を待つ方針とし、
  [AGENTS.md](../AGENTS.md) に記載しました。この件も修正せず、backlog.mdから外しました。
- **確認**：ビルド済みの `Scratch 3.exe` に正常なファイルと壊れたファイルを渡し、上記の動作と例外を確認しました。

### GUIの `npm link` の再現方法

- **問題**：GUIの `npm link` によるローカル設定を、他の環境や配布時に再現する方法の設計が課題として残っていました。
- **判断**：その後の作業でほぼ解決しているため、追加の開発はせず、backlog.mdから外しました。
  - 他の環境では、`jtScratch install` と `build desktop`（または `build dist`）が、GUIのビルドからリンクまで
    自動で行います。新規クローンから手修正なしで動くことも確認済みです（「新規クローンからの再現の確認」）。
  - Node.jsの更新でグローバルリンクが外れても、次の `build desktop` でリンクし直されます（確認済み）。
  - 配布物には、ビルド時にGUIが取り込まれるため、配布先でのリンクは不要です。
  - 依存関係は、3つのリポジトリとも `package-lock.json` をGitで管理しています。
- **scratch-desktopの `package.json` は変更しません**：GUIの指定は `13.7.4-svg` で、実際に使う15.4.0と異なります。
  15.4.0に書き換えても、jtMeshなどを含む自前のGUIは公開版にないため、リンクは必要です。ローカルのパスを
  指定するとリンクの手順は減りますが、大元との差が増え、更新の取り込みで競合しやすくなります。
- **注意**：scratch-desktopで直接 `npm install` を実行すると、GUIは公開版に戻ります。次の `build desktop` で
  リンクし直されます。

### ライセンスの整理

- **前提**：配布物のフォルダーは渡さず、ビルドは各自で行うこととしました。公開するのはGitHub上のソースだけなので、
  Scratch・ffplayのソースの同梱や、Scratchの名前・アイコンの変更は行いません。WiFiManagerとffplayは、
  インストール時に各自のPCへ入手元から直接ダウンロードされます。
- **問題**：AGPLが求める、改変した旨と日付の表示がありませんでした。また、拡張機能などのソースには
  「MIT（'LICENSE' を参照）」とありますが、そのリポジトリの `LICENSE` はAGPLです。
- **対処**：
  - scratch-editorとscratch-desktopに、改変の表示とライセンスの説明を書いた `NOTICE.md` を追加しました。
    大元の取り込みで競合しないよう、READMEとは別のファイルにしました。
  - jtScratchとs3hのREADMEに「License」の節を加え、配布物は各自でビルドして使うことと、人に渡す場合は
    ライセンスなどの対応が必要なことを記載しました。
- **残る課題**：s3hの履歴に残る実行ファイルは、「s3hの履歴の書き換え」で対応しました。

## 2026-12-11

### s3hの履歴の書き換え

- **問題**：公開していたs3hの履歴に、削除済みの `asset/ffplay.exe`（GPL v3以降）、`asset/zadig-2.4.exe`、
  `asset/WlanScan.exe` が残り、cloneした人に渡っていました。
- **対処**：3つのファイルを履歴から取り除き、GitHubのs3hを作り直しました。強制pushだけでは、過去のプルリクエストの
  参照から古いコミットが残るためです。旧リポジトリは `s3h-archive` に改名し、非公開にしました。
  - 旧 `dev_3.0` を、新しいリポジトリの `main` にしました。他のブランチとタグ（`v1.00c`）は移していません。
  - `jtScratch install` で使うURLは変わりません。以前にcloneしたs3hは、cloneし直す必要があります。
    古いcloneからpushすると、取り除いた実行ファイルが戻ってしまいます。
  - 書き換え前のバックアップとコミット番号の対応表（`commit-map.txt`）は `F:\s3h-migration` にあります。
- **コミット番号**：2019年10月18日以降のコミットの番号が変わりました。この記録の番号は新しいものに直しました。
  更新しないアーカイブ（`migration/`）にある番号は、次のように読み替えます。

  | 旧 | 新 |
  |---|---|
  | `c4fa3ce` | `1deca1a` |
  | `a7516f9` | `e166780` |
  | `de52961` | `a5e0a0c` |
  | `1607130` | `bd79aa5` |
  | `208cca0` | `b344c48` |
  | `8baa5b9` | `f2a7efe` |
  | `97679d5` | `81e698a` |
  | `92b2dac` | `fa5827e` |

- **確認**：最新の内容は書き換え前と完全に同じで、過去の各コミットも、3つのファイル以外に違いはありません。
  容量は約28MBから約0.5MBになりました。GitHubの `main` が書き換えた内容と一致し、ログインなしで参照できることも
  確認しました。

### s3hの `npm test`

- **問題**：s3hの `npm test` は未実装で、必ず失敗していました。JavaScriptのテストはREADMEにファイル名を並べて
  実行しており、テストを増やしたときに書き忘れると実行されません。
- **対処**：`npm test` で `tests/test_*.js` をすべて実行するようにしました。パッケージ作成と外部アプリの取得の
  Pythonのテストは、WSLで実行する必要があるため含めていません。s3hのREADMEと [AGENTS.md](../AGENTS.md) の説明も
  直しました。
- **確認**：WSLから `cmd.exe /c "npm test"` を実行し、117件すべてが通りました。

### Telloの実機確認

- **Wi-Fi**：配布版の `jtS3H.exe` で、Telloの切断ブロックの後と、接続したまま閉じた後に、元のWi-Fiへ戻ることを
  確認しました。SSIDの渡し方を直した後のTelloへの接続も、同時に確認できました。
- **飛行**：命令を1つずつ実行した場合と、スクリプトで続けて実行した場合のどちらも、問題なく飛行しました。

### Telloの返答がずれる問題（s3h `c9e8583`・scratch-editor `c20d5fcf4`）

- **問題**：Telloのブロックの返答が、1つ前の命令のものになることがありました。また、Telloが `error` を返しても
  「コマンドが成功した」がtrueになりました。
- **原因**：Telloの返答には、どの命令への返答かを示す情報がなく、s3hは届いた順に割り当てます。地上で「着陸する」を
  実行すると、Telloは `error` の0.6〜0.7秒後に `ok` も返します（実機のログで確認）。この余分な返答が残り、
  以後の命令がずれていました。遅れて届いた返答と、再接続で命令の処理が二重に動く不具合も、ずれの原因になることを
  模擬したTelloで確認しました。
- **対処（s3h）**：
  - 命令を送る前、失敗した後、リセット時に、残っている返答を捨てます。失敗した後は0.3秒（着陸は1秒）待ってから捨てます。
  - 命令と合わない返答（「電池残量」に対する `ok` など）を読み飛ばします。
  - 命令の処理が二重に動かないようにしました。
  - 動作の命令は `ok` の場合だけ成功とします。Scratchへの応答に、返答の有無を示す `replied` を加えました。
  - Telloに未接続のときの状態取得で例外が起き、以後の命令が処理されなくなる不具合を直しました。
  - 調査のため、Telloの返答と、送信からの経過時間をログに出すようにしました。
- **対処（scratch-editor）**：エラーでも通信できているかを確認できるよう、「Telloから返答があった」ブロックを
  追加しました。「TELLOとの接続完了」を実行しても、直前の命令の結果が変わらないようにしました。
- **確認**：s3hのテスト125件がすべて通りました。VMの `io_helper.js` は、追加したテストは通り、変更前から失敗する2件が
  残っています（backlogに記載）。実機では、地上での着陸のエラーの後、切断・再接続の後、電源を切った場合のいずれも
  ずれませんでした。離陸・旋回・着陸を2回繰り返す飛行でも、すべての命令に正しい返答が返りました。
- **着陸の直後の離陸**：間を空けずに離陸させると、Telloが浮き上がる途中で前に傾き、安全装置でモーターが止まりました。
  Telloはプロペラが止まりきる前に着陸の `ok` を返すためと考えられます。着陸の後に5秒待つと、問題なく離陸しました。
  s3hは変更せず、s3hのREADMEに注意を書きました。
