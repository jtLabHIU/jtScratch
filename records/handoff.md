# セッションの引き継ぎ（2026-12-23）

## 次に行うこと

micro:bit (GATT)の実機確認の残り：V1（gepit）で、LED・ボタン以外のサービスの組み合わせ（2つまで）での各ブロックの動作を確かめる
（`records/backlog.md` の「micro:bit拡張機能」）。

- V1ではサービスを3つ以上開始するとエラー020になるため、組み合わせごとにMakeCodeの最新版でhexを作って書き込む。
  土台のプログラム `repos/s3h/microbit/jtscratch-gatt/main-v1.ts`（LED・ボタン）を元に、開始するサービスを差し替える。
  V1では、イベントのハットと切断時のアイコン表示を合わせると020になったため、✓×のアイコンは表示しない。
- 確認用sb3 `repos/s3h/tests/jtV2microbit-gatt-check.sb3` はV2用のプログラムのイベント（9000～9007）を前提にしている。
  V1では開始していないサービスのブロックは「サービスが有効でない」と返るので、それを踏まえて確かめる。
- 確認をユーザーに頼むときは、準備から期待する結果までの手順を毎回すべて示す（AGENTS.mdに記載済み）。

## 未完了の作業・未コミットの変更

- 3つのリポジトリ（scratch-editor・s3h・jtScratch）とも、この引き継ぎの時点でコミットとpushを済ませている。

## 機材と環境の状態

- pogot（V2）：確認用プログラム（`microbit/jtscratch-gatt-check/main.ts` から作ったhex。9007で値を返す版）が書き込まれている。
- gepit（V1）：土台のプログラムのV1用hex（`jtscratch-gatt-v1.hex`、LED・ボタン、アイコンなし）が書き込まれている。
- s3hは停止している。editorの開発サーバーは起動したままの可能性がある。
- 確認に使ったWindowsの `%LOCALAPPDATA%\Temp\jtscratch-check`（`seq.js` などのスクリプト）は、2026-12-16の作業のPCだけにある。
  micro:bitの確認がすべて終わったら削除する（backlogに記載済み、ユーザーと約束済み）。
