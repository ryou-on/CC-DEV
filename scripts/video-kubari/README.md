# kubari（動画配りおじさん Mac 側 CLI）

Phase 1 の状態: `run`（dry-run と本実行）を実装。`sync`・`list` は未実装。本実行はまだ一度も実データで動かしていない。

## 入力フォルダ

```
2026-12-18_イベント名/
├── *.csv          # 名刺CSV（Salesforce 日本語項目名。必要列: 姓 / 名 / 取引先名 / メール）
├── *.mp4 / *.mov  # 配る動画（1本だけ）
└── kubari.json    # 本実行後に生成（二重実行防止）※未実装
```

フォルダ名は `YYYY-MM-DD_イベント名` 形式。

## 使い方

```bash
python3 scripts/video-kubari/kubari.py run "/path/to/2026-12-18_イベント名" --dry-run
```

dry-run は何も書き込まず、許可人数・警告・動画サイズ・下書きプレビューを表示する。

### 本実行

```bash
python3 scripts/video-kubari/kubari.py run "/path/to/2026-12-18_イベント名" --limit 1
```

確認プロンプトで `yes` と入力すると、次を実行する:

1. 200MB 超の動画は ffmpeg で `<名前>_200MB.mp4` に圧縮（元ファイルは残す）
2. Storage にアップロード（`video-kubari/{eventId}/video.{ext}`）
3. Firestore にイベントを作成（eventId は自動 ID、許可メール一覧つき）
4. SQLite に人・会社・イベント・出会いを記録
5. Gmail に下書きを 1人1通作成（送信はしない）
6. フォルダに `kubari.json` を書く（二重実行防止）

初回は `--limit 1` で 1 通だけ作り、Gmail で下書きを確認してから進める。

**注意:** `--limit` で止めた後の残り分を作る再開機能は未実装。残りを作るために `--force` で再実行すると、イベントが Firestore に二重作成される。再開機能ができるまで `--force` は使わない。

### 必要な環境変数（秘密情報はリポジトリ外に置く）

| 変数 | 内容 |
|---|---|
| `KUBARI_SA_KEY` | Firebase サービスアカウント鍵 JSON（例 `~/kubari/sa.json`） |
| `KUBARI_BUCKET` | Storage バケット名（Firebase コンソールで確認） |
| `KUBARI_GMAIL_CREDS` | Gmail OAuth クライアント JSON（例 `~/kubari/gmail_client.json`） |
| `KUBARI_GMAIL_TOKEN` | OAuth トークン保存先（初回に作成。例 `~/kubari/gmail_token.json`） |
| `KUBARI_DB` | SQLite の保存先（既定 `~/kubari/kubari.db`） |

依存パッケージ: `firebase-admin`、`google-api-python-client`、`google-auth-oauthlib`。ffmpeg は Homebrew 版（`/opt/homebrew/bin/ffmpeg`）で確認済み。

## 注意

- CSV は UTF-8（BOM 可）または Shift_JIS（cp932）を自動判定する。
- メールは小文字化し、空欄・形式不正・重複は警告してスキップ。
- 200MB を超える動画は本実行時に ffmpeg で圧縮予定（H.264 / AAC、長辺 1280px、`-movflags +faststart`）。
- `db.py` の SQLite は `~/kubari/kubari.db`（`KUBARI_DB` で変更可）。iCloud 同期フォルダの外に置く。
- 秘密情報（サービスアカウント鍵、Gmail OAuth トークン）はリポジトリに入れず、`~/kubari/` 配下に置いて環境変数で渡す。
