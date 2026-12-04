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
- `scripts/build` はローカル `scratch-editor` を反映してWindows版 `scratch-desktop` の配布物をビルドします。
- `scripts/build-linked` は `build` の互換エイリアスです。
- `scripts/build-editor.sh` はローカルGUIをビルドしてDesktopにリンクします。
- `scripts/start` はローカルGUIをビルドしてWindows版 `scratch-desktop` の開発サーバーを起動します。
- `repos/` は、クローン先の場所にかかわらず内部スクリプトが同じパスで外部リポジトリを参照できるようにするシンボリックリンクです。リポジトリ本体はこのディレクトリにコミットしません。
- `logs/` はインストールおよびビルドのログ配置先です。

内部スクリプトは、外部リポジトリを次の固定パスから参照します。実際のクローン先は `repos/` のリンク先です。`s3h` は対応を保留しており、現在はインストールしません。

- `repos/scratch-editor`: https://github.com/jtLabHIU/scratch-editor.git
- `repos/scratch-desktop`: https://github.com/jtLabHIU/scratch-desktop.git
- `repos/s3h`: https://github.com/jtLabHIU/s3h.git

実際のクローン先は `jtScratch install` の引数、または既定の `$ETROBO_USERPROFILE/jtScratchRepos` で決まります。Windows側からもリポジトリを使う処理があるため、Windows環境ではクローン先をWindowsファイルシステムからアクセスできる場所にします。

## 今後の開発方針

Windows側での実行を優先し、Ubuntu側での実行方法や依存関係の扱いは後で検討します。

- Windows側のNode.jsでの動作を基本とし、Ubuntu側での動作も将来的に可能にします。
- `build` と `start` は、オプションなしの場合にWindows側の処理を実行します。`desktop` オプションはデフォルトのWindows側処理に不要とします。
- `build` と `start` に `devserv` オプションを指定した場合は、Ubuntu側の開発サーバーを起動します。このUbuntu側の対応は後で検討します。
- 基本的な処理は極力Bashで行い、Windows PowerShellは必要な場合に限って使用します。
- `jtScratch start` のCtrl+Cでは、その起動に属するWindows側の開発サーバーを停止します。Scratchのウィンドウは保存確認なしで閉じる場合があるため、事前にプロジェクトを保存します。ウィンドウが残った場合は手動で閉じます。Electronのプロセス出力はターミナルへ転送します。

```sh
# コマンド構成（devserv は未実装）
jtScratch build          # ローカルscratch-editorを反映してWindows向け配布物をビルド
jtScratch build-linked   # buildの互換エイリアス
jtScratch start          # ローカルscratch-editorを反映して開発サーバーを起動
jtScratch start --rebuild # GUIを強制的に再ビルドして起動
jtScratch build devserv  # Ubuntu側の開発サーバー
jtScratch start devserv  # Ubuntu側の開発サーバー
```

## 作業前の確認

1. 変更対象がアドオン本体か、インストール先の外部リポジトリかを確認する。jtScratch関連のセッションでは、`repos/` のリンク先にあるクローン済み外部リポジトリを変更しない。jtScratch配下のこのリポジトリが管理する範囲外のファイルを変更する必要がある場合は、変更前に都度ユーザーに確認する。
2. `README.md`、対象スクリプト、および `jtScratch.code-workspace` の動作を確認する。
3. 不要な変更、生成物、既存の外部リポジトリ変更を上書きしない。
4. 作業前後で `git status --short` を確認する。

## コマンド（現行実装）

コマンドは通常、etrobo環境で初期化されたシェルから実行します。

```sh
# リポジトリとNode.js環境をインストール
jtScratch install [--no-clone] [<absolute-path-to-jtScratchRepos>]

# 環境を有効化し、アドオンディレクトリで対話シェルを開く
jtScratch activate

# ローカルscratch-editorを反映してWindows版scratch-desktopの配布物をビルド
jtScratch build

# 互換エイリアス
jtScratch build desktop

# 互換エイリアス
jtScratch build-linked

# Windows版scratch-desktopを開発サーバーで起動
jtScratch start

# GUIを強制的に再ビルドして起動
jtScratch start --rebuild

# 互換エイリアス
jtScratch start desktop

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
- `jtScratchRepos` は実際のクローン先です。絶対パスで指定し、未指定時は `$ETROBO_USERPROFILE/jtScratchRepos` を使用します。ただし `--no-clone` で既存の `repos` リンクがある場合はそのリンク先を使用します。Windows環境ではWindowsファイルシステムからアクセス可能な場所を指定します。
- WSLでは、Windows側のパス変換に `wslpath`、Node.jsのセットアップに `powershell.exe` を必要に応じて使用します。
- `repos` は実際のクローン先を指すシンボリックリンクとし、内部スクリプトからの固定された参照パスとして扱います。既存のリンク先を勝手に削除・変更しません。
- `ETROBO_ADDON_JTSCRATCH_ACTIVATION` は有効化済みシェルでのみ `activated` を設定します。

## インストール仕様

- リポジトリ取得順は `scratch-editor`、`scratch-desktop` です。`s3h` の取得・依存関係の準備は保留し、既存の `s3h` があっても処理しません。有効化時も `s3h` を必須としません。分析は `tests/s3h_migration_issue.md` を参照してください。
- `scripts/install` が実際のクローン先を準備し、`repos/` のシンボリックリンクを作成します。リンクを配置するファイルシステムはNTFSなどシンボリックリンクをサポートする必要があることをユーザーに案内します。
- `--no-clone` なしの `jtScratch install` は、不足しているリポジトリをクローンします。`--no-clone` を指定した場合は、不足しているリポジトリをクローンしません。
- `--no-clone` を指定し、クローン先が指定されておらず `repos` のリンクが既にある場合は、そのリンク先を利用します。クローン先の指定が既存のリンク先と異なる場合はエラーとし、既存のリンク先は変更しません。
- `--no-clone` で既存の `repos` リンクがない場合、リポジトリの準備が完了するまで新しいリンクを作成しません。
- 対象ディレクトリが存在する場合は再cloneせず、Gitリポジトリとして利用します。
- 既存ディレクトリがGitリポジトリでない場合は、誤った上書きをせずエラーにします。
- 各リポジトリのログは別々に `logs/install_<repository-name>.log`へ保存します。
- ビルドに必要な基本パッケージは、エージェントが必要に応じて判断します。
- Windows Electronビルドに必要なパッケージも、エージェントが必要に応じて判断します。
- WSLでは、Linux側のnvm/Node.js環境を準備し、そのインストール完了後、Windows側でのデバッグに必要なNode.js環境を別途用意したPowerShellスクリプトで準備します。Node.jsのバージョン管理にはnvmを使用します。
- WindowsではWindows側のNode.jsを準備した後、各リポジトリの依存関係をWindows npmでインストールします。ネイティブパッケージのキャッシュ競合を防ぐため、`--foreground-scripts` でライフサイクルスクリプトを直列実行します。`.bin` に `.cmd` がない場合はLinux向け依存関係の可能性があるため、削除せずエラーにします。この判定では混在を完全には検出できません。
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
- Windowsでは、Node.jsの準備とDesktopビルドが完了したリポジトリとバージョンを記録し、記録がない場合や指定バージョン・リポジトリが変わった場合は、有効化時に環境と依存関係を準備し直してDesktopをビルドします。`node_modules` は削除せず、Windows npmの `install` と `rebuild --foreground-scripts` を使用しますが、内部の手動変更は上書きされる場合があります。途中で失敗した場合は記録せず、有効化しません。
- この自動処理はフォーク元の取得・マージやjtS3Hのビルドを行いません。Node.jsの指定が変わらないソース更新を配布物へ反映する場合は `jtScratch build` を実行します。
- 呼び出し元を識別するためにアドオン管理外のファイルを変更する必要がある場合は、変更前にユーザーに確認します。
- `jtScratch activate deactivate` または `jtScratch activate --deactivate` では、Linux側のNode.jsをnvmのデフォルトバージョンに戻します。Windows側のNode.jsバージョンは変更しなくても構いません。
- 有効化または無効化の最後に対話Bashを起動し、カレントディレクトリをアドオンディレクトリにします。

## ビルド仕様（現行実装）

- `jtScratch build` はWindows npmでscratch-editorの必要なworkspaceとGUI配布物をビルドし、GUIをscratch-desktopにリンクします。その後Desktopをクリーン、メディア取得、productionモードでコンパイルし、Windows向けのNSIS x64パッケージを公開せずにビルドします。Wineは使用しません。
- `jtScratch build-linked` は `jtScratch build` の互換エイリアスです。GUIリンクは残り、生成物、Windows npmのグローバルリンク、scratch-desktopの依存関係を変更し、外部通信を行う場合があります。
- `jtScratch start` はローカルGUIのビルド入力、npmのインストール記録、Windowsのビルド環境、GUI成果物とDesktopのリンクを確認し、変更時にビルド・リンクしてから開発サーバーとElectronアプリケーションを起動します。npmのインストール記録がない場合は毎回ビルドします。`node_modules` 内やGit無視対象ファイルの手動変更後は `--rebuild` を指定します。Desktop自身は起動時に毎回コンパイルし、成果物が不足している場合はメディアを取得します。
- `desktop` は互換エイリアスです。`devserv` は未実装でエラーを返します。Bashが処理を制御し、Windows npmの実行にPowerShellを使用します。
- ビルドログはリポジトリごとに `logs/build_<repository-name>.log` へ保存し、ビルドのたびに同じファイルを上書きします。
- `s3h` のビルドは今後の課題とし、現時点では実行しません。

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

あわせて、アドオンディレクトリで変更内容を確認します。

```sh
git --no-pager diff --check
git --no-pager diff
```

環境準備や実ビルドは副作用が大きいため、リポジトリ取得、sudoによるAPT、nvm、npm、Wine設定を自動実行しません。
動作確認が必要な場合は、既に準備済みのシェルとリポジトリを使用し、実行内容と副作用を事前に説明します。
実行した場合も、外部リポジトリのソースや依存関係をこのアドオンの作業ディレクトリへ無断で変更しません。

## テンプレートとしての利用ルール

このファイルはテンプレートです。新しいサブコマンドや仕様を追加する場合は、次を合わせて更新してください。

- 対応する `scripts/<subcommand>` を追加する。
- `README.md` に利用方法と副作用を記載する。
- `jtScratch.code-workspace` がタスク変更に影響するか確認する。
- ヘルプ、バージョン表示、エラー処理、ログ出力の規約に従う。
- この `AGENTS.md` のコマンド一覧は必ず更新し、ディレクトリ説明を含むその他の記載も必要に応じて更新する。
