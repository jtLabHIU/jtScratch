# jtScratch Development Guide

> Copyright (c) 2026 jtLab, Hokkaido Information University  
> Contextualized by TANAHASHI, Jiro(aka jtFuruhata) <jt@do-johodai.ac.jp>  
> See LICENSE

このファイルは、`addon/jtScratch` を対象とするAIエージェントおよび開発者向けの作業指針です。
`addon/jtScratch` 自体が独立したGitリポジトリです。作業対象を変更する場合は、
リポジトリの境界を確認し、外側のetroboリポジトリと混同しないでください。

## 概要

`jtScratch` は、etrobo環境に棚橋研究室版Scratch3関連のリポジトリとビルド環境を追加するアドオンです。

- `scripts/jtScratch` はサブコマンドのディスパッチャーです。
- `scripts/jtscratch` は `jtScratch` の小文字エイリアスです。
- `scripts/install` はリポジトリ、Node.js/nvm、OS依存パッケージを準備します。
- `scripts/activate` は `.nvmrc` に指定されたNode.jsを有効化し、対話シェルを起動します。
- `scripts/build` はeditor、s3h、Desktop、配布物を対象にビルドします。
- `scripts/build-editor.sh` はGUIと指定された関連workspaceをビルドし、必要に応じてDesktopにリンクします。
- `scripts/start` はeditor、s3h、Desktopを対象に開発用の実行を開始します。
- `scripts/repos` はscratch-editor、scratch-desktop、s3h、pxt-jtscratchとjtScratch自体を、それぞれの追跡先とfast-forwardだけでpull・pushします。クローン先の切り替え（`switch`）と、使っていないクローン先の削除（`delete`）も行います。
- `scripts/operation-locks.sh` は対象ごとの同時実行を制限します。
- Windows側の起動、変更監視、プロセス停止には `scripts/` 内のPowerShellを使用します。
- `repos/` は、クローン先の場所にかかわらず内部スクリプトが同じパスで外部リポジトリを参照できるようにするシンボリックリンクです。リポジトリ本体はこのディレクトリにコミットしません。
- `logs/` はインストールおよびビルドのログ配置先です。
- `records/` は開発記録の配置先です。`records/backlog.md` はこれから実施する事項、`records/worklog.md` は対応した事項の記録です。`records/handoff.md` は次のセッションへの引き継ぎで、ある場合だけ置かれます（「セッションの引き継ぎ」）。`records/migration/` は旧版から現行版への移行段階の記録（アーカイブ）と移行用の素材で、以後は更新しません。

内部スクリプトは、外部リポジトリを次の固定パスから参照します。実際のクローン先は `repos/` のリンク先です。

- `repos/scratch-editor`: https://github.com/jtLabHIU/scratch-editor.git
- `repos/scratch-desktop`: https://github.com/jtLabHIU/scratch-desktop.git
- `repos/s3h`: https://github.com/jtLabHIU/s3h.git
- `repos/pxt-jtscratch`: https://github.com/jtLabHIU/pxt-jtscratch.git

実際のクローン先は `jtScratch install` の引数、または既定の `$ETROBO_USERPROFILE/jtScratchRepos` で決まり、`jtScratch repos switch` で切り替えられます。Windows側からもリポジトリを使う処理があるため、Windows環境ではクローン先をWindowsファイルシステムからアクセスできる場所にします。

## 今後の開発方針

Windows側での実行を優先し、Ubuntu側での実行方法や依存関係の扱いは後で検討します。

- Windows側のNode.jsでの動作を基本とし、Ubuntu側での動作も将来的に可能にします。
- Scratch Desktopとs3hは、同じバージョンのElectronを使用します。バージョンは大元のScratch（scratchfoundation/scratch-desktop）に合わせ、独自には更新しません。依存関係の更新時には両方の指定と動作を確認します。
- Telloの実機の確認は、Tello（無印、SDK 1.3）とRoboMaster TT（SDK 3.0）で行います。Tello EDU（SDK 2.0）は手元にないため試験せず、
  未確認の事項として `records/backlog.md` にも残しません。
- scratch-editorとscratch-desktopにもともと存在する不具合は修正せず、大元（scratchfoundationの各リポジトリ）の更新を待ちます。
- s3hのパッケージャーはelectron-builderを使用し、Scratch Desktopと同じバージョンを使用します。s3hはASARを使用せず、従来どおり展開されたフォルダー形式で生成します。
- Node.js（npm）の更新時には、インストールのログで `allowScripts` の警告を確認します。npm 11.21.3では未承認のインストールスクリプトは警告を出して実行されますが、既定が厳格（エラーやスキップ）に変わった場合は、各リポジトリの `package.json` への `allowScripts` の設定やインストール手順を見直します。
- `build` と `start` は、対象を指定しない場合はeditorを対象とします。
- 基本的な処理は極力Bashで行い、Windows PowerShellは必要な場合に限って使用します。
- Ctrl+Cでは、その起動に属するWindows側のプロセスだけを停止します。Scratchのウィンドウは保存確認なしで閉じる場合があるため、事前にプロジェクトを保存します。Electronのプロセス出力はターミナルへ転送します。

```sh
# コマンド構成
jtScratch build [editor] [--rebuild|--refresh]
jtScratch build desktop [--refresh]
jtScratch build s3h
jtScratch build dist
jtScratch start [editor] [--rebuild|--refresh]
jtScratch start s3h
jtScratch start desktop
jtScratch repos pull|push [editor|desktop|s3h|pxt|jtScratch ...]
jtScratch repos switch [--force-clean] <absolute-path-to-jtScratchRepos>
jtScratch repos delete <absolute-path-to-jtScratchRepos>
```

## 作業前の確認

1. 変更対象がアドオン本体か、`repos/` のリンク先のリポジトリ（scratch-editor、scratch-desktop、s3h、pxt-jtscratch）かを確認する。リンク先のリポジトリも作業対象として変更してよいが、各リポジトリの責務を踏まえて変更を置くリポジトリを判断し、分担が不明な場合は変更前にユーザーに確認する。それ以外の、これらのリポジトリが管理する範囲外のファイルを変更する場合は、変更前に都度ユーザーに確認する。
2. `README.md`、対象スクリプト、および `jtScratch.code-workspace` の動作を確認する。
3. 不要な変更、生成物、各リポジトリの既存の未コミットの変更を上書きしない。
4. 作業前後で `git status --short` を確認する。
5. `records/handoff.md` があれば、最初に「セッションの引き継ぎ」の手順で引き継ぐ。
6. 作業前に `records/backlog.md` と `records/worklog.md` を読み、これから実施する事項と最近の対処を把握する。作業後は、対応した事項をworklog.mdに記録してbacklog.mdから外し、新たに見つかった未検証・未実装の事項をbacklog.mdに加える。

各リポジトリの責務は次のとおりです。

- jtScratch: 環境の準備・有効化と、build・startの制御。
- scratch-editor: GUI・VMと、拡張機能（jtMesh、jtTello、jtV2micro:bitなど）。デバイスから受け取った値の意味の解釈も、拡張機能で行います。
- scratch-desktop: Desktopアプリ。よほどのことがない限り変更せず、変更が必要と考える場合はまずユーザーに提案する。
- s3h: jtS3H本体（BLEなどのデバイス連携）、外部アプリの準備、ローカル実行用出力の検証と組み立て。デバイス連携では、値を解釈せずに中継し、行の区切りや命令と返答の対応付け、分割送信や送信の間隔など、通信の都合による処理だけを行います。
- pxt-jtscratch: 使う人のmicro:bitのプログラムに取り込むMakeCodeの拡張機能。micro:bit側での命令の実行と、Scratchとのメッセージのやりとりを行います。
  MakeCodeがGitHubから直接取り込むため、jtScratchの `build`・`start` の対象にはしません。

このAGENTS.mdは必要に応じて更新してよいが、更新する前に方針をユーザーに確認する。

## セッションの引き継ぎ

次のセッションへの引き継ぎは `records/handoff.md` に書きます。次のセッションは、別のマシンで始まる場合があります。

引き継ぎを残すとき（ユーザーがセッションを切り替えるとき）：

1. `records/handoff.md` に、日付、次に行うこと、未完了の作業と未コミット・未pushの変更、機材や環境の状態を書く。
   `records/backlog.md`・`records/worklog.md`・READMEに書くべきことは先にそちらへ書き、ここには重ねて書かない。
2. そのマシンにしかないもの（一時フォルダーのスクリプトなど）は、そのことが分かるように書く。
   ユーザー名やPC名などの個人情報は書かない。
3. 別のマシンでも読めるように、ユーザーに確認してからコミットし、pushする。文書だけの変更でも、引き継ぎはコミットする。

引き継ぎを受けるとき（セッションの開始時に `records/handoff.md` がある場合）：

1. ユーザーの最初の依頼に取りかかる前に全文を読み、引き継いだ内容と次に行うことをユーザーに短く伝える。
   ユーザーの依頼が引き継ぎと異なる場合は、依頼を優先する。
2. 日付と `git log` を見比べ、すでに済んだ内容でないかを確かめる。
3. まだ残っている注意点などで、記録に残すべきものは `records/backlog.md` などへ移す。
4. `records/handoff.md` を削除する（空のファイルとしては残さない。ファイルがあることが、引き継ぎがある印になる）。削除は次のコミットに含め、それまでに別のマシンへ移る場合はコミットとpushを確認する。

別のマシンで始めるときは、ユーザーが先に `jtScratch repos pull` を実行します。

## エージェントが作業するときの注意

作業の中で新しい注意点が分かった場合は、エージェントが次のように振り分けます。
`AGENTS.md` へ追記する場合は、`records/backlog.md` を経由せず、チャットでユーザーに確認してから記載します。

- 主にユーザーの操作に関わるもの: `README.md`
- 主にエージェントの操作に関わるもの: この節

現在の注意は次のとおりです。

- コミットは変更ごとに分け、コードの変更はコミットのたびにユーザーに確認します。文書だけの変更では、コミットも確認もせず次へ進み、
  次のコードの変更のコミットに含めます（引き継ぎの `records/handoff.md` は例外）。pushは、ユーザーに頼まれたときだけ行います。
  テストが通ったらコミットする、のような予定を述べていても承認とはせず、条件が満たされたら結果を示して改めて確認します。
- 確認して問題がなかった項目は `records/backlog.md` から外します。「問題が報告されたら見直す」のような項目は残しません。
- `records/backlog.md` と `records/worklog.md` には、`build dist` などでのビルドし直しを促す項目を書きません。
- 開発環境の準備は `jtScratch install` に一本化しています。nobleのHCI用のoptional依存関係は使いません。
- 依存関係はWindowsのnpmで導入されているため、VM・s3hのテストとESLintはWindows側のNode.jsで実行します。
  - VMの例（WSLから、scratch-vmのディレクトリで）:
    `cmd.exe /c "node ..\..\node_modules\tap\dist\esm\run.mjs --disable-coverage test\unit\test_extension_jtv2microbit.js test\integration\internal-extension.js"`
  - s3hのテストは、s3hを変更したらコミット前にWindows側で `npm test` を実行します。例（WSLから、s3hのディレクトリで）:
    `cmd.exe /c "npm test"`
    Pythonのテスト（[s3hのREADME](repos/s3h/README.md) を参照）は、パッケージ作成や外部アプリの処理を変えたときにWSLで実行します。
- scratch-editorのjtLabのファイル（`scratch3_jt*`・`jtmicrobit/`・`src/io/helper.js` と、それらのテスト）を変更するときは、
  そのファイルがESLintのエラーなしで通るようにします。変更した部分には警告を残さず、そのファイルにもともとある警告も、
  できる範囲で直します。`@license` は `MIT` と書き、`@version` はセマンティックバージョニングの形にして、
  日付の印を `+` のあとに残します（例：`0.2.0+261213a`）。ESLintは、WSLからscratch-vmのディレクトリで
  `cmd.exe /c "node ..\..\node_modules\eslint\bin\eslint.js <ファイル>"` のように実行します。
- VMの統合テストは、s3hが起動中だとポート5963に接続して終了せずタイムアウトします。s3hを止めてから実行します。
- VMの統合テストのように、ユーザーのターミナルで起動中のs3hやeditorを止める必要がある作業は、
  エージェントが自分で止めたり止めずに実行したりせず、Ctrl+Cで止めるようユーザーに頼み、止まったと聞いてから実行します。
- 実機などでの確認をユーザーに頼むときは、以前に示した手順を参照させず、準備から期待する結果までの手順を毎回すべて示します。
  確認の途中で修正などをはさんで続ける場合も、「前の手順の○から」とはせず、残りの項目をすべて書き直して示します。
- `jtScratch start` をバックグラウンドで起動して止めると、Ctrl+Cの処理が走らずWindows側のプロセスが残ります。
  editorとs3hは、ユーザーのターミナルで起動してもらうのが確実です。残った場合は、コマンドラインの
  `jtScratch-start-…` のトークンを指定して `scripts/windows-stop.ps1` で止めます。
- etrobo環境の `git` は、etroboのPATHを外して実行するラッパーです。nvmのNode.jsもPATHから外れるため、
  scratch-editorのコミット時のフック（commitlint）がシステムのNode.js v12で動いて失敗します。
  nvmで `.nvmrc` のNode.jsを有効にし、`/usr/bin/git` でコミットします。
- 旧mBlock向けのBLE/RESTの仕組み（jtDeviceの `jtDevREST.js` と `startup.js` の `mblock_mod` の分岐）は削除しました。
  必要になった場合は、ユーザーの依頼を受けて、今のBLEホストの上に改めて実装し直します。
- GUIの拡張機能の一覧（`scratch-gui/src/lib/libraries/extensions/index.jsx`）は、名前が `FormattedMessage` の項目を
  アイコン画像のURL（`iconURL`）で見分けます。同じ画像を使う項目が2つあると、どちらを選んでも先の項目が追加されます
  （ブラウザのConsoleに `Encountered two children with the same key` が出ます）。同じ画像を使う場合は、
  別のファイル名で複製して使います（例：`microbit/microbit-uart.png`）。
- `records/backlog.md` から項目を外して見出しの下が空になっても、見出しは消さずに残します。
  新しい見出しが必要な場合は、ユーザーに確認してから追加します。

## コマンド（現行実装）

コマンドは通常、etrobo環境で初期化されたシェルから実行します。

```sh
# リポジトリとNode.js環境をインストール
jtScratch install [--no-clone|--force-clean] [<absolute-path-to-jtScratchRepos>]

# 環境を有効化し、アドオンディレクトリで対話シェルを開く
jtScratch activate

# editor、Desktop、s3hと配布物のビルド
jtScratch build [editor] [--rebuild|--refresh]
jtScratch build desktop [--refresh]
jtScratch build s3h
jtScratch build dist

# editor、s3h、Desktopの起動
jtScratch start [editor] [--rebuild|--refresh]
jtScratch start s3h
jtScratch start desktop

# リポジトリをfast-forwardだけで更新・送信
jtScratch repos pull [editor|desktop|s3h|pxt|jtScratch ...]
jtScratch repos push [editor|desktop|s3h|pxt|jtScratch ...]

# クローン先を切り替え（なければ用意する）
jtScratch repos switch [--force-clean] <absolute-path-to-jtScratchRepos>

# 使っていないクローン先を削除
jtScratch repos delete <absolute-path-to-jtScratchRepos>

# 環境の無効化
jtScratch activate deactivate
```

VS Codeでは、`jtScratch.code-workspace` を開くと自動タスクによって環境が有効化されます。
この自動タスクによる有効化では、`addonman` を経由せずにワークスペースを開いた場合もクローンを行いません。
変更後は少なくとも `bash -n scripts/<対象スクリプト>` を実行し、シェル構文を検証します。

## シェルスクリプト規約

- Bashスクリプトは `#!/usr/bin/env bash` を使用します。
- `if` の条件式では角括弧を省略せず、比較演算子は統一して `[ "$a" == "$b" ]` の形式を使います。
- 変数は参照時に原則としてダブルクォートで囲み、パスはシェル展開前に検証します。
- 失敗時は標準エラーへ具体的な原因を出し、成功時と区別できるエラー文にします。
- コマンドの終了コードを確認し、失敗を黙って無視しません。
- 長くても人間が追いやすいコードを優先します。
- 処理のブロックごとに、その動作内容を表すコメントを平易な英語で書きます。
- `--help`/`usage` と `--version`/`version`/`ver` の動作を維持します。
- サブコマンド名とスクリプト名を一致させます。
- `jtscratch` は `jtScratch` のエイリアスとして動作させます。
- フラグを用いた処理を行う場合、ある変数に0を代入してからif内で1にするのではなく、ある変数をunsetしてから変数の値を意味のある文字列にするようにし、フラグが立っているかどうかは、その変数に文字列が代入されているかどうかで判断してください。

## パスと環境変数

- アドオンの絶対パスは `$ETROBO_ADDON/$addon_name` または `$addon_dir` として扱います。
- `$NVM_DIR` は未設定時に `$HOME/.nvm` を使用します。
- Node.jsのバージョンは `repos/scratch-editor/.nvmrc` を正として扱います。
- `jtScratchRepos` は実際のクローン先です。絶対パスで指定し、未指定時は、既存の `repos` リンクがあればそのリンク先を、なければ `$ETROBO_USERPROFILE/jtScratchRepos` を使用します。Windows環境ではWindowsファイルシステムからアクセス可能な場所を指定します。
- WSLでは、Windows側のパス変換に `wslpath`、Node.jsのセットアップに `powershell.exe` を必要に応じて使用します。
- `repos` は実際のクローン先を指すシンボリックリンクとし、内部スクリプトからの固定された参照パスとして扱います。既存のリンク先を勝手に削除・変更しません。
- `ETROBO_ADDON_JTSCRATCH_ACTIVATION` は有効化済みシェルでのみ `activated` を設定します。

## インストール仕様

- リポジトリ取得順は `scratch-editor`、`scratch-desktop`、`s3h`、`pxt-jtscratch` です。有効化時は4つのリポジトリをすべて必須とし、いずれかが不足している場合はインストールを呼び出します。
- `scripts/install` が実際のクローン先を準備し、`repos/` のシンボリックリンクを作成します。リンクを配置するファイルシステムはNTFSなどシンボリックリンクをサポートする必要があることをユーザーに案内します。
- `--no-clone` なしの `jtScratch install` は、不足しているリポジトリをクローンします。`--no-clone` を指定した場合は、不足しているリポジトリをクローンしません。
- クローン先が指定されておらず `repos` のリンクが既にある場合は、`--no-clone` の有無にかかわらず、そのリンク先を利用します。
- クローン先の指定が既存のリンク先と異なる場合は、`--no-clone` ではエラーとし、既存のリンク先は変更しません。`--no-clone` なしでは、次の手順でクローン先を切り替えます。`jtScratch repos switch` も同じ処理です。
  - 旧クローン先のリポジトリに未コミットの変更、未pushのコミット、stash、途中のGit操作がある場合は、その内容を表示してエラーにします。対象の `build`・`start` の実行中もエラーにします。
  - y/Nで確認します。端末がない場合はエラーにします。
  - 新しい場所に既存のリポジトリがある場合は、依存関係のインストール前に現在のブランチで `git pull --ff-only` を実行し、失敗した場合はエラーにします。切り替えでない通常のインストールではpullしません。
  - `--force-clean` を指定した場合は、確認のうえで、新しい場所にあるscratch-editor・scratch-desktop・s3h・pxt-jtscratchを未コミットなどの有無を調べずに削除し、クローンし直します。使用中のクローン先は削除せず、未コミットなどの確認も省きません。切り替えでない場合や、新しい場所が使用中のクローン先を含む場合はエラーにします。
  - 新しい場所でクローンと依存関係のインストールを終えてから、`node_modules/@scratch` のリンクが新しい場所を指すことを確認し、旧GUIを指すWindows npmのグローバルリンクを外して、最後に `repos` を張り替えます。途中で失敗した場合、`repos` は旧クローン先のままです。
  - 切り替え後は操作のロックを解放し、インストールを繰り返さずに `scripts/activate` を実行して、有効化済みの対話シェルで終わります（`ETROBO_ADDON_JTSCRATCH_INSTALLED` で伝えます）。有効化に失敗しても切り替えは元に戻しません。
  - 旧クローン先は削除せず、生成物は引き継ぎません。
- `--no-clone` で既存の `repos` リンクがない場合、リポジトリの準備が完了するまで新しいリンクを作成しません。
- 対象ディレクトリが存在する場合は再cloneせず、Gitリポジトリとして利用します。
- 既存ディレクトリがGitリポジトリでない場合は、誤った上書きをせずエラーにします。
- 各リポジトリのログは別々に `logs/install_<repository-name>.log`へ保存します。
- `ETROBO_OS=win` ではs3h側の `scripts/install-external-apps.sh` を呼び出して外部アプリを準備します。他のOSでは呼び出しません。取得方法、依存コマンド、検証、ライセンスはs3h側で管理します。
- ビルドに必要な基本パッケージは、エージェントが必要に応じて判断します。
- Windows Electronビルドに必要なパッケージも、エージェントが必要に応じて判断します。
- WSLでは、Linux側のnvm/Node.js環境を準備し、そのインストール完了後、Windows側でのデバッグに必要なNode.js環境を別途用意したPowerShellスクリプトで準備します。Node.jsのバージョン管理にはnvmを使用します。
- WSLでは回帰テスト用のLinux PowerShell (`pwsh`) がない場合にAPTで準備します。パッケージが利用できなければMicrosoft公式のUbuntu向けAPTリポジトリ設定を登録します。既存のMicrosoft設定があるのに取得できない場合は上書きせずエラーにします。
- WindowsではWindows側のNode.jsを準備した後、各リポジトリの依存関係をWindows npmでインストールします。ネイティブパッケージのキャッシュ競合を防ぐため、`--foreground-scripts` でライフサイクルスクリプトを直列実行します。`.bin` に `.cmd` がない場合はLinux向け依存関係の可能性があるため、削除せずエラーにします。この判定では混在を完全には検出できません。
- pxt-jtscratchにはnpmの依存関係がないため、クローンだけを行います。
- s3hの依存関係は `--omit=optional` でインストールし、nobleのoptionalなHCI用依存関係を一切導入しません。npmは特定のoptional依存関係だけを除外できないため、s3hの他のoptional依存関係（Electronダウンロード時のプロキシ対応やSquirrel用の署名など）も導入されません。
- s3hのWindows npmインストール後にElectron実行ファイルがない場合は、Windows Node.jsでElectronのインストーラーを実行し、実行ファイルの生成を確認します。ダウンロードが必要になる場合があります。
- scratch-desktopのGUIが、Windows npmのグローバルリンクと同じローカルのGUIにリンクされている場合は、`npm install` の代わりに `npm link @scratch/scratch-gui --no-save` で依存関係をインストールし、リンクを保ちます。`npm install` ではリンクがレジストリ版のGUIに置き換わり、その依存関係を取得し直すためです。nvm-windowsのグローバルリンクはNode.jsのバージョンごとにあるため、Node.jsの更新後などリンクが一致しない場合は `npm install` を使い、次の `build desktop` でリンクし直します。
- `--no-clone` の場合も、システムパッケージやnvmなど、リポジトリがなくても準備できる環境はインストールします。既存リポジトリの依存関係も必要に応じて準備します。
- `scratch-editor/.nvmrc` がない場合など、必要なNode.jsバージョンを特定できない場合は、Node.jsをインストールしません。
- `--no-clone` でリポジトリが不足している場合や `.nvmrc` がない場合は、`jtScratch install` を実行するようユーザーに案内します。既存の `repos` リンクがある場合はリンク先を指定したコマンドを示し、ない場合は引数なしのコマンドと別のクローン先を絶対パスで追加する方法を示します。両方に該当する場合も案内は1回だけにします。
- `--no-clone` でリポジトリやNode.jsバージョン情報が不足している場合は、準備可能な処理を終えた後に終了コード `10` を返し、他のインストールエラーと区別します。
- インストール中に外部通信や管理者権限が必要な処理を行う場合は、その目的をユーザーに示します。失敗した場合は、原因と対処方法、または確認すべきログを案内します。

## 環境有効化の仕様

- `scripts/activate` は主に `addonman open jtScratch` から呼び出され、ビルドや実行に必要な環境を有効化します。
- 有効化されたシェルでは `ETROBO_ADDON_JTSCRATCH_ACTIVATION` を `activated` に設定し、有効化されていない場合は未設定にします。
- nvm、必要なNode.jsバージョン、または `repos/scratch-editor/.nvmrc` が存在しない場合は、`jtScratch install` を呼び出して準備します。
- Windows側も必要に応じてnvmでNode.jsのバージョンを切り替え、環境が準備されていない場合は `jtScratch install` を呼び出します。Windows側の処理には別途PowerShellスクリプトを使用できます。
- `addonman` 経由の呼び出しであることを明示的に識別し、必要に応じて `jtScratch install --no-clone` を呼び出します。Windows側の環境準備が必要な場合も同様です。
- `jtScratch activate` を直接呼び出した場合は、`--no-clone` を指定せずにインストールします。
- `--no-clone` でリポジトリやNode.jsバージョン情報が不足している場合も、ユーザーに未準備の状態を案内したうえで有効化済みの対話Bashを起動します。Node.jsバージョンを特定できない場合は切り替えません。
  この案内では、インストール仕様に従った `jtScratch install` のコマンド例を目立つ形で示し、ユーザーに実行を促します。
- その他のエラーで必要な環境を有効化できない場合は、有効化済みとはせず、ユーザーに原因と対処を案内します。
- Windowsでは、Node.jsの準備とDesktopビルドが完了したリポジトリとバージョンを記録し、記録がない場合や指定バージョン・リポジトリが変わった場合は、有効化時に環境と依存関係を準備し直して `build desktop --refresh` を実行します。`node_modules` は削除せず、Windows npmの `install` と `rebuild --foreground-scripts` を使用しますが、内部の手動変更は上書きされる場合があります。途中で失敗した場合は記録せず、有効化しません。
- この自動処理はフォーク元の取得・マージやjtS3Hのビルドを行いません。Node.jsの指定が変わらないソース更新を配布物へ反映する場合は `jtScratch build dist` を実行します。
- 呼び出し元を識別するためにアドオン管理外のファイルを変更する必要がある場合は、変更前にユーザーに確認します。
- `jtScratch activate deactivate` または `jtScratch activate --deactivate` では、Linux側のNode.jsをnvmのデフォルトバージョンに戻します。Windows側のNode.jsバージョンは変更しなくても構いません。
- 有効化または無効化の最後に対話Bashを起動し、カレントディレクトリをアドオンディレクトリにします。

## リポジトリ更新の仕様

- `jtScratch repos pull` は、対象のリポジトリの現在のブランチで `git pull --ff-only` を実行します。scratch-editor・scratch-desktop・s3hでは対象の `build`・`start` と同じロックを取り、実行中の場合は待たずにエラーにします。pxt-jtscratchとjtScratchにはロックがありません。
- `jtScratch repos push` は、追跡先をfetchし、追跡先が現在のブランチの祖先の場合だけ `git push <remote> HEAD:<追跡先>` を実行します。遅れや分岐がある場合はpushせず、`repos pull` を案内します。forceは使いません。
- 対象は `editor`（scratch-editor）、`desktop`（scratch-desktop）、`s3h`、`pxt`（pxt-jtscratch）、`jtScratch`（アドオン自体。`records/` などを含む）で、省略時は5つすべてです。pullで実行中のスクリプト自体が書き換わる場合があるため、jtScratchは最後に処理します。
- ブランチが外れている場合や追跡先がない場合はそのリポジトリをエラーにし、他のリポジトリの処理は続けます。1つでも失敗した場合は、失敗したリポジトリを示して終了コード1を返します。

## クローン先の削除の仕様

- `jtScratch repos delete` は、y/Nの確認のうえで、指定された場所のscratch-editor・scratch-desktop・s3h・pxt-jtscratchだけを削除します。生成物やGit管理外のファイルも含みます。それ以外のファイルは残し、空になった場合だけその場所自体も削除します。
- `repos` のリンク先と同じ場所、その上位、その配下を指定された場合はエラーにします。
- 未コミットの変更、未pushのコミット、stash、途中のGit操作、別のworktreeがある場合は、内容を表示してエラーにし、何も削除しません。未pushの判定は手元の追跡ブランチで行い、外部通信は行いません。
- `build`・`start` の実行中や、端末がない場合もエラーにします。
- Gitリポジトリとして使えないフォルダー（削除を中断した残りなど）は、未コミットなどを確認できないことを警告し、y/Nの確認のうえで削除します。
- 未コミットなどの確認は `scripts/repository-checks.sh` にあり、クローン先の切り替えでも使います。

## ビルド仕様（現行実装）

- `jtScratch build [editor]` はGUIをビルドし、`--rebuild` はVMも、`--refresh` は関連workspaceもビルドします。
- `jtScratch start [editor]` はwebpackによるGUIのコンパイルを使い、ブラウザは自動で開きません。コンパイル後にターミナルへ表示されたURLを手動で開きます。`--rebuild` と `--refresh` は起動前にVMまたは関連workspaceをビルドします。
- `jtScratch build desktop` はVM・GUIをビルドしてDesktopにリンクし、Desktopをコンパイルします。`--refresh` では関連workspaceもビルドします。`jtScratch start desktop` は毎回 `build desktop` を実行します。
- `jtScratch build s3h` は既存のDesktop `dist/win-unpacked` とs3hを合わせ、`jtScratch build dist` はDesktopも作り直したうえで配布ディレクトリを生成します。既存の `s3h/jtS3H-win32-x64` は上書きされます。
- s3hのローカル実行用出力の検証と組み立てはs3h側の `scripts/build.command` に任せ、jtScratchはDesktop成果物のパスと上書き指定を渡します。他者への再配布時には別途ライセンスと対応ソースの条件を確認します。
- `jtScratch start s3h` はElectronでソースを直接実行し、変更時に自動再起動します。s3hの正常終了時は監視も終了し、異常終了時はソース変更を待って再起動します。editorとs3hは別々に起動します。
- GUIリンクは残り、生成物、Windows npmのグローバルリンク、scratch-desktopの依存関係を変更し、外部通信を行う場合があります。s3hの依存関係は事前に準備します。
- s3hのパッケージ生成はelectron-builderでネイティブ依存関係を再ビルドし、`node_modules` を変更する場合があります。
- Bashが処理を制御し、Windows npmや変更監視にPowerShellを使用します。
- ビルドログはリポジトリごとに `logs/build_<repository-name>.log` へ保存し、ビルドのたびに同じファイルを上書きします。

## ビルドと検証

変更がスクリプトに影響する場合は、アドオンディレクトリで `scripts/` 配下のPowerShellスクリプト以外のファイルを `bash -n` で確認します。

```sh
unset failed
while IFS= read -r -d '' script; do
    bash -n "$script" || failed="failed"
done < <(find scripts -type f ! -name '*.ps1' -print0)
[ -z "$failed" ]
```

PowerShellスクリプトも、PowerShellでアドオンディレクトリから構文を確認します。スクリプト自体は実行しません。

```powershell
$failed = $false
Get-ChildItem -Path scripts -Filter '*.ps1' -File -Recurse | ForEach-Object {
    $tokens = $null
    $parseErrors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile($_.FullName, [ref]$tokens, [ref]$parseErrors)
    if ($parseErrors) {
        $parseErrors | ForEach-Object { Write-Error $_ }
        $failed = $true
    }
}
if ($failed) { throw 'PowerShell syntax check failed.' }
```

アドオンディレクトリで回帰テストを実行します。テストは一時ディレクトリと模擬コマンドを使用します。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

回帰テストには時間に左右されるものがあり、メモリの逼迫などでマシンが重いと、変更と関係なく失敗する場合があります
（2026-12-09に1件発生し、再実行では通りました）。失敗した場合は、再実行する前に失敗したテスト名と出力を残します。
再実行で通った場合も、黙って済ませずにユーザーへ報告し、`records/worklog.md` に記録します。

あわせて、アドオンディレクトリで変更内容を確認します。

```sh
git --no-pager diff --check
git --no-pager diff
```

環境準備や実ビルドは副作用が大きいため、リポジトリ取得、sudoによるAPT、nvm、npmを自動実行しません。
動作確認が必要な場合は、既に準備済みのシェルとリポジトリを使用し、実行内容と副作用を事前に説明します。
実行した場合も、外部リポジトリのソースや依存関係をこのアドオンの作業ディレクトリへ無断で変更しません。

## buildとstartに関する方針・検証記録
### 基本方針
- monorepo移行の動作確認を中心とした現行のコマンド体系から、
  今後のjtScratch開発のしやすさを重視した体系に変更する。
  以下は基本方針です。検証状況と実環境で未確認の項目も記録しています。
- ETROBO_OSをチェックし、動作については各動作プラットフォーム向けに絞る。
  例えばWindowsではWindowsでの動作に絞って考えればよい。
  実際には現状s3hがWindows専用なので、実質Windows専用である。

- `jtScratch build` は対象を指定し、開発用の個別ビルドと配布パッケージの生成を分ける。
  - `jtScratch build [editor]` ... scratch-editorをビルドする
  - `jtScratch build s3h`      ... s3hをビルドする
  - `jtScratch build desktop`  ... scratch-desktopをビルドする
  - `jtScratch build dist`     ... s3hを含めた配布パッケージを生成する
  - `build s3h` は既存のDesktop成果物を同梱し、`build dist` はDesktopも作り直して同梱する。
    s3hの既存出力は上書きする。Windowsからアクセスできるディレクトリでビルドを実行する。

- それ以外の開発中は、基本`jtScratch start`を呼び出すことによって
  scratch-editorは開発サーバで、s3hは開発用に動作するようにする。
  必要に応じて対応するbuildを呼び出す。
  - `jtScratch start [editor]`  ... scratch-editorの開発サーバを起動する
  - `jtScratch start s3h`       ... s3hの開発サーバを起動する
  - `jtScratch start desktop`   ... 配布パッケージのビルド前などにDesktopの動作を確認する

- editorはブラウザで利用し、editorとs3hは別々に起動する。
  互いに自動で起動・再起動せず、片方の起動・再起動はもう片方に干渉しない。
  起動・再起動の順序にかかわらず接続・再接続できるよう、実装時に工夫する。
- s3hとの切断後、Meshのホスト・参加状態と受信済みセンサー値は破棄する。
  WebSocketは自動で再接続するが、Meshのホスト・参加ブロックは再実行する。
- `jtScratch start s3h` は `build s3h` を呼び出さず、s3hのソースを直接実行する。
  ソース変更時はs3hを自動で再起動する。
- editor開発サーバー起動時はブラウザを自動で開かず、接続先URLを表示する。
  コンパイル後に手動で開き、既存のeditorタブがある場合は重複して開かない。
- `jtScratch build desktop` はVMとGUIを毎回強制ビルドし、GUIをDesktopにリンクして
  Desktopをビルドする。VM・GUI以外の関連workspaceの強制ビルドや配布パッケージの生成は行わない。
  `--refresh` を指定した場合は、editorの `--refresh` と同じ関連workspaceも強制ビルドする。
- `jtScratch start desktop` は `build desktop` を呼び出してから起動する。
  起動後のソース変更の自動反映は求めず、変更を反映する場合は再起動する。
- Node.jsの更新時に有効化処理が行う配布ビルドは、`jtScratch build desktop --refresh` に変更する。
  依存関係の準備と再ビルドは引き続き行い、配布パッケージの生成は行わない。
- 使用するポートが既に使われている場合は、プロセスを表示して停止の確認を行い、
  承認された場合のみ停止する。確認できない場合や所有者を特定できない場合は起動を中止する。
- 同じ対象のjtScratchが起動中の場合は、安全に特定できれば確認のうえ停止して置き換える。
  特定できない場合は起動を中止し、ビルド中の処理は停止しない。editorとs3hは別々に起動できる。
- ビルド要否のための変更検出は行わず、各コマンドとオプションに従ってビルドする。
- ビルドや起動に失敗した場合は、失敗した対象、原因、確認先を通知する。
  開発サーバーのコンパイルエラーは通知し、修正できるよう監視を続ける。
- Ctrl+Cでは、そのコマンドが起動したサーバー、Electron、監視プロセスだけを停止する。
  別に起動したeditor・s3hや既存のブラウザは停止しない。Windows側の停止方法は実装時に検証する。
- 主にGUIとVMを編集することを想定し、変更を可能な限り自動で反映する。
- 開発サーバーの自動再読み込み時に、Scratch上で編集中の未保存プロジェクトの
  保持は求めない。
- 普段の開発ではstorage・render・svg-rendererの成果物は変更されない前提とし、
  これらを変更した場合の再ビルド方法と制約は、実装時にREADMEへ記載する。
- 通常の `jtScratch build editor` と `jtScratch start editor` では、
  VMの変更検出やビルドを行わない。`build editor` はGUIをビルドし、
  `start editor` は `build editor` を呼び出さず、開発サーバー自身のコンパイルに任せる。
- VM・関連workspaceの成果物が不足・古い場合も、その状態のまま使用してよいものとし、
  それを理由とする追加のビルドや起動前の確認は行わない。
  必要に応じて `--rebuild` または `--refresh` を使用する。
  成果物不足などでビルドや起動が失敗した場合はエラーを通知する。
- `jtScratch build editor` と `jtScratch start editor` に `--rebuild` と
  `--refresh` を設ける。`--rebuild` はVMとGUIを強制的に更新し、
  `--refresh` は関連workspaceも含めて強制ビルドする。いずれも開発サーバー起動時のGUIは、
  サーバー自身によるコンパイルで更新する。
- `--refresh` はビルドのやり直しであり、依存パッケージの再インストールや
  `node_modules` の削除は行わない。
- `--refresh` では `task-herder`、`scratch-storage`、`scratch-svg-renderer`、
  `scratch-paint`、`scratch-render`、`scratch-vm` の順にビルドし、最後にGUIを更新する。
  `scratch-media-lib-scripts` は対象に含めない。各workspaceのビルドは `dist/` などの
  生成物を削除・再生成する場合がある。
- 起動・再読み込み・停止とeditor・s3hの連携は実環境でも検証する。

### 方針と検証状況

#### editor
- 【解決済】GUIの事前ビルドなしでの開発サーバー起動について。
  - GUIの一時コピーから `dist/` と `build/` を除き、既存の依存関係と他workspaceの
    成果物を使ってWindowsの `npm start` を実行したところ、webpackが正常にコンパイルした。
    ブラウザではエディタ表示、タブ切替、移動ブロックによるスプライトの移動を確認した。
  - 元のGUIの `dist/` は残したままのため、共有依存関係を介した間接的な参照の有無までは
    確認していない。また、他workspaceの成果物が不足している場合は未検証。
    GUIの `prepare` で生成されたファイルは一時コピーに含めた。
- 【解決済】VM・関連workspaceの成果物が不足・古い場合は、その状態のまま使用する方針。
  - GUIのwebpack設定による依存解決では、VMとrenderは `src/index.js`、
    storageは `dist/web/scratch-storage.js` が選択された。
  - GUIのwebpack設定はVMの `dist/web/extension-worker.js` やstorageの
    `dist/web` 内のworkerもコピーする。不足・古い場合の各機能への影響は十分に検証していない。
  - GUIとVMの一時コピーからビルド成果物を除き、GUIからのVM参照を一時コピーに向けて
    Windows開発サーバーを起動した。webpackは正常にコンパイルし、VMのworkerへの要求は
    404だったが、ブラウザで移動ブロックの実行とjtMesh・jtTelloのブロック表示を確認した。
    他workspaceの成果物と共有依存関係は既存環境を使用したため、間接的な参照は未検証。
  - jtS3Hへの接続はできず、jtMeshの処理でエラーが発生した。jtS3Hとの連携や
    Tello実機の動作、外部拡張機能は確認していない。
- 【解決済】開発サーバー起動中にGUI・VMの実ファイルの変更が検出・反映されるか。
  - VMの組み込み拡張であるjtMesh・jtTelloはVMのソースから読み込まれる。
  - Windows上のGUI・VMの一時コピーで開発サーバーを起動し、起動中にGUIのソースを
    編集すると、再コンパイルされてブラウザのタイトル変更が自動的に反映された。
  - VMの移動ブロックの処理を一時的に変更すると、再コンパイルとブラウザの再読み込みが
    自動的に行われ、10歩のブロックの移動量が10から20になった。VMの事前ビルドは行っていない。
    元のリポジトリのファイルは変更しておらず、他の種類の変更は未検証。
  - 実際のリポジトリでは、GUIのwebpack設定が `resolve.symlinks: false` のため、VMは
    `node_modules/@scratch/scratch-vm/src/...` 経由で読み込まれる。webpack 5は `node_modules` を
    `snapshot.managedPaths` として扱って個々のファイルの変更を確認しないため、VMの変更は
    開発サーバーを起動し直すまで反映されなかった（一時コピーでの検証では `node_modules` を
    経由していなかったとみられる）。
  - GUIのwebpack設定（開発サーバー用）で `@scratch` のworkspaceを `managedPaths` から外し、
    Windowsの `start editor` 実行中にVMの拡張を編集すると、起動し直さずに配信される `gui.js` へ
    反映されることを確認した（2026-12-09）。WSL側からの置き換え型の書き込み（`sed -i`）でも反映された。
- 【解決済】通常の `build editor` と `start editor` ではVMの変更検出・ビルドを行わない方針。
  - 変更のないVMのWindows npmビルドは2回とも約22秒かかった。通常のビルドの実測であり、
    監視中の再ビルド時間ではない。
  - GitでVM内の追跡済み・非無視の未追跡592ファイルを列挙し、内容のハッシュを計算すると、
    2回とも約4.1秒かかった。依存関係・環境や成果物の検証時間は含まない。
    一時Gitリポジトリでは、時刻を戻した内容変更、未追跡ファイルの追加、削除を検出でき、
    コミットだけでは同じ内容のハッシュが変わらないことも確認した。
    この試行はビルド省略の実装ではない。
- 【解決済】`--refresh` でビルドする関連workspaceの範囲と順序。
  - storageはtask-herderに依存し、paint・render・VMはsvg-rendererに依存する。
    VMのビルド設定はstorage・render・svg-rendererの成果物をコピーする。
    この順序は現行の `build-editor.sh` と同じだが、新体系での実行は未検証。
  - `scratch-media-lib-scripts` は別のworkspaceだが、GUIの依存関係には含まれず、
    現行の `build-editor.sh` でもビルドしていないため、対象には含めない。
- 【解決済】自動再読み込み時のScratch上の未保存プロジェクトの保持は求めない。
  - 上記のVM変更ではホット更新できずブラウザが再読み込みされ、未保存のプロジェクト名と
    配置したブロックが初期状態に戻った。変更の種類による違いは未検証。
- 【方針変更】editor開発サーバー起動時のブラウザ自動表示は行わない。
  - editorの重複起動による操作ミスを避けるため、接続先URLの表示だけを行う。
    ブラウザでは手動で開き、既存のeditorタブを再利用する。

#### s3h・Desktop
- 【解決済】s3hのソース変更時はs3hを自動再起動し、editorには干渉しない。
  - 現行のs3hはwebpackではなくElectronで直接動作するため、変更監視と再起動が必要。
    変更監視と再起動は模擬プロセスで検証し、Windowsの実環境でもソースの変更による
    自動再起動を確認した（2026-12-09）。
  - Ctrl+Cで監視用のPowerShellが先に終了するとElectronが残る問題があったため、
    Electronの起動引数にも起動ごとのトークンを付けて停止対象とした。
    Windowsで `start s3h` のCtrl+C後にs3hのプロセスが残らないことを確認した。
  - 停止処理は子プロセスから止めていたため、s3hの自動再起動時にElectronが子プロセスの
    異常終了としてERRORを出し、子プロセスを起こし直していた。親から止める順に変更し、
    Windowsで `start s3h` の自動再起動でERRORが出ないこと、`start s3h`・`start editor`・
    `start desktop` のCtrl+C後にプロセスが残らないことを確認した（2026-12-09）。
- 【解決済】Desktop起動時は毎回VM・GUIとDesktopをビルドする。
  起動後の変更の自動反映は求めず、再起動で反映する。
  - Windowsで `start desktop` のビルド・起動とCtrl+Cによる停止を確認した。
- 【方針決定】editorとs3hは起動・再起動の順序にかかわらず接続・再接続できるようにする。
  - VMの通信処理に再接続とMesh状態の破棄を実装し、模擬WebSocketで検証した。
  - Windowsでeditor起動中にs3hを停止・再起動し、WebSocketの再接続を確認した。
    Meshのホスト・参加操作や実機の動作は未検証。

#### 共通
- 【方針決定】ビルド判定、失敗通知、Ctrl+Cで停止するプロセスの範囲は基本方針に従う。
  Windows側ではテスト用親子プロセスと、editor・s3h・Desktopの停止を確認した。
- Windowsで `build dist` と `build s3h` が成功し、s3h配布フォルダー内のDesktop実行ファイルと
  アセットのコピーを確認した。配布物の実行は未検証。
- 【方針決定】Node.js更新時の有効化処理では、配布ビルドの代わりに
  `jtScratch build desktop --refresh` を実行する。

## テンプレートとしての利用ルール

このファイルはテンプレートです。新しいサブコマンドや仕様を追加する場合は、次を合わせて更新してください。

- 対応する `scripts/<subcommand>` を追加する。
- `README.md` に利用方法と副作用を記載する。
- `jtScratch.code-workspace` がタスク変更に影響するか確認する。
- ヘルプ、バージョン表示、エラー処理、ログ出力の規約に従う。
- この `AGENTS.md` のコマンド一覧は必ず更新し、ディレクトリ説明を含むその他の記載も必要に応じて更新する。
