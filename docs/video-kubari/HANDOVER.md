# HANDOVER: 動画配りおじさん（video-kubari）

> 生成日時: 2026-12-25
> 引き継ぎ元: Claude.ai チャット
> 引き継ぎ先: Claude Code（Mac 上で実行）

---

## 📋 プロジェクト概要

- **名前**: 動画配りおじさん（video-kubari）
- **バージョン**: v0.1.0 / Phase 1（視聴ページのみ実装済み。Mac 側パイプラインは未着手）
- **一言説明**: イベント当日に撮った動画を、名刺交換した相手だけが見られるページで配り、お礼メールの下書きまで自動で作る。会った人はローカル DB に蓄積する。

### 全体の流れ

```
① 当日：撮影・名刺交換
② Mac のイベントフォルダに「動画」と「名刺CSV（またはPDF）」を置く
③ kubari コマンド（Mac 側・未実装）
     ├ 動画を圧縮して Cloud Storage にアップロード
     ├ Firestore にイベント（許可メール一覧つき）を作成
     ├ ローカル SQLite に 人・会社・イベント・出会い を記録
     └ Gmail に お礼メールの下書きを 1人1通 作成（視聴リンク入り）
④ ロビーが Gmail で下書きを確認し、HubSpot 拡張の Track を ON にして送信
⑤ 視聴ページ（実装済み）で相手がメールリンクでログインして視聴
⑥ kubari sync（未実装）で視聴ログを Firestore からローカル DB に取り込む
```

### 決定事項（2026-12-25 にロビーが選択）

| 項目 | 決定 | 捨てた案 |
|---|---|---|
| ホスティング | Firebase Hosting＋Auth（メールリンク）＋Cloud Storage の自作 | Googleドライブ、Vimeo 無料、YouTube 非公開、Cloudflare R2＋Access |
| 配布単位 | イベントごとに 1 本を、名刺交換した全員に | 1人1本、両方 |
| メール追跡 | HubSpot（Gmail 拡張の Track） | 自作の開封追跡 |
| 送信 | Gmail 下書きまで自動、送信は本人 | 自動送信 |
| 作業分担 | 視聴ページは claude.ai で実装済み、Mac 側は Claude Code | — |

---

## 🛠 技術スタック

| 領域 | 技術 |
|------|------|
| 視聴ページ | 単一 HTML（素の JavaScript）＋ Tailwind CSS（CDN）＋ Firebase compat SDK 10.12.2 |
| 認証 | Firebase Auth メールリンク（視聴者）／ Google ログインも可（管理者） |
| データ | Firestore `video-kubari-events`、Cloud Storage `video-kubari/` |
| Mac 側（未実装） | Python 3 ＋ firebase-admin ＋ Gmail API ＋ SQLite ＋ ffmpeg |
| メール追跡 | HubSpot Sales Chrome 拡張（Gmail 上で Track） |
| デプロイ | Firebase Hosting（main への push で GitHub Actions が自動デプロイ） |

---

## 📁 ファイル構成

```
public/video-kubari/
└── index.html                 # 視聴ページ＋管理画面（?admin=1）。実装済み
firestore.rules                # video-kubari-events のルールを追記済み
storage.rules                  # video-kubari/ のルールを追記済み
docs/video-kubari/
└── HANDOVER.md                # このファイル（Hosting には載らない場所）
scripts/video-kubari/          # ← これから作る（Mac 側パイプライン）
├── kubari.py                  # CLI 本体（run / sync / list）
├── db.py                      # SQLite スキーマと読み書き
├── templates/thanks.txt       # お礼メールの本文テンプレート
└── README.md                  # セットアップ手順
```

---

## 💻 コード

視聴ページのコードはこのリポジトリにコミット済みなので、ここには貼らない。必ず実ファイルを読むこと。

- `public/video-kubari/index.html`
- `firestore.rules` の「video-kubari（動画配りおじさん）」ブロック
- `storage.rules` の「video-kubari（動画配りおじさん）」ブロック

### データ構造（Mac 側はこの形で書き込む）

**Firestore `video-kubari-events/{eventId}`**

| フィールド | 型 | 内容 |
|---|---|---|
| `title` | string | イベント名（視聴ページの見出し） |
| `date` | string | `YYYY-MM-DD` |
| `description` | string | 視聴ページに出すひとこと（空でよい） |
| `allowedEmails` | string[] | 視聴を許可するメール。**必ず小文字**・重複なし |
| `videoPath` | string | Storage のパス。例 `video-kubari/{eventId}/video.mp4` |
| `videoName` | string | 元のファイル名（管理画面の表示用） |
| `createdAt` / `updatedAt` | timestamp | サーバー時刻 |

**Firestore `video-kubari-events/{eventId}/views/{uid}`**（視聴ページが書く。Mac 側は読むだけ）

| フィールド | 型 | 内容 |
|---|---|---|
| `email` | string | 視聴者のメール |
| `firstAt` / `lastAt` | timestamp | 初回・最終アクセス |
| `openCount` | number | ページを開いた回数 |
| `playCount` | number | 再生を始めた回数 |
| `maxPercent` | number | 最大視聴率（0 / 25 / 50 / 75 / 100） |

**Storage** `video-kubari/{eventId}/video.{拡張子}`（contentType は `video/*`、300MB 未満）

**視聴リンク** `https://cc-dev-ps7.web.app/video-kubari/?e={eventId}`

---

## ✅ 進捗チェックリスト

### 完了済み
- [x] 視聴ページ（メールリンクログイン、イベント単位の視聴、25% 刻みの視聴ログ）
- [x] 管理画面 `?admin=1`（イベント作成・動画アップロード・名刺CSVからメール抽出・視聴状況の一覧・リンクコピー・削除）
- [x] 共通 UI（右下のバージョン表示とリリースノート、アプリ名クリックでヘルプ、デバッグボタン）
- [x] Firestore / Storage のセキュリティルール追記
- [x] `feature/video-kubari` ブランチに push

### 未確認（実環境でしか確かめられない）
- [ ] Firebase コンソールでメールリンクログインを有効化（下の「ロビーの手作業」参照）
- [ ] main マージ後、ルールのデプロイが成功するか
- [ ] 実際のメールアドレスでログイン → 視聴 → 視聴ログ記録までの通し確認
- [ ] 許可されていないアドレスで動画 URL が取れないこと

### 未着手
- [ ] Mac 側パイプライン `scripts/video-kubari/`（下の「次のステップ」）
- [ ] ローカル DB（自作 MA の土台）
- [ ] HubSpot へのコンタクト登録・視聴ログの書き戻し（任意）

---

## 🚀 次のステップ

### 0. ロビーの手作業（Claude Code では代行できない）

1. Firebase コンソール → Authentication → Sign-in method → 「メール / パスワード」を有効にし、その中の **「メールリンク（パスワードなしでログイン）」を ON**。
2. `feature/video-kubari` を main にマージ（Hosting とルールが自動デプロイされる）。
3. ルールのデプロイが失敗した場合、または管理者以外で動画が読み込めない場合：Storage のルールが Firestore を参照する権限がまだ付いていない可能性がある。Mac で `npx firebase deploy --only storage --project cc-dev-ps7` を対話実行し、権限付与の確認に `y` と答える。
4. HubSpot の無料アカウントを作り、Chrome に HubSpot Sales 拡張を入れて、仕事用 Gmail と接続する。
5. `https://cc-dev-ps7.web.app/video-kubari/?admin=1` に仕事用アドレスでログインし、テスト用イベントを 1 つ作って通し確認する。

### 1. Mac 側 CLI `kubari run <イベントフォルダ>`（Phase 1：手動実行）

入力フォルダの想定（既存の名刺運用に合わせる）：

```
#名刺ScanSnap/2026-12-18_イベント名/
├── *.csv          # 名刺CSV（Salesforce 日本語項目名の15列。メール列は「メール」）
├── *.mp4 / *.mov  # 配る動画（1本）
└── kubari.json    # 実行後に自動生成（eventId・処理済みフラグ。二重実行防止）
```

処理内容：

1. フォルダ名から `date` と `title` を取り出す（`YYYY-MM-DD_イベント名`）。
2. CSV を読み、`姓` `名` `取引先名` `メール` を取り出す。メールが空の行は警告を出してスキップ。メールは小文字化。
3. 動画が 200MB を超える場合は ffmpeg で圧縮（H.264 / AAC、長辺 1280px、`-movflags +faststart` 必須。faststart が無いとブラウザで先頭から再生できない）。
4. `firebase-admin` で Storage にアップロードし、Firestore にイベントを作成。eventId は推測されにくいランダム 20 文字（Firestore の自動 ID でよい）。
5. ローカル SQLite に記録（下のスキーマ）。
6. Gmail API で下書きを **1人1通** 作成（複数宛先にすると HubSpot の開封追跡が匿名になるため）。
7. 結果を表示：イベント名、許可人数、下書き件数、視聴リンク、スキップした行。

`--dry-run` を必ず実装し、最初は何もアップロード・作成せずに結果だけ表示して確認できるようにする。

### 2. `kubari sync`

Firestore の `views` を読み、ローカル DB の `views` テーブルを更新。未アクセスの人の一覧を表示する（フォローアップ対象）。

### 3. 名刺が PDF の場合

【要確認】PDF から名刺情報を取り出す方法。既存の meishi-sf（Claude Vision で名刺画像を解析）の仕組みを流用するか、ScanSnap 側の CSV 出力に寄せるかをロビーに確認する。Phase 1 は CSV のみ対応でよい。

### 4. フォルダ監視（Phase 2）

launchd でイベントフォルダを監視し、CSV と動画がそろったら `kubari run --dry-run` の結果を通知する。本実行は引き続き手動。

### 5. HubSpot API 連携（Phase 2・任意）

HubSpot の非公開アプリのトークンで、名刺の相手をコンタクトとして登録し、視聴ログ（最大視聴率）をコンタクトのプロパティに書き戻す。

---

## 🗄 ローカル DB スキーマ案（SQLite）

保存先：`~/kubari/kubari.db`（iCloud 同期フォルダの外に置く。SQLite は同期と相性が悪い）

```sql
CREATE TABLE companies (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  website TEXT
);
CREATE TABLE people (
  id INTEGER PRIMARY KEY,
  email TEXT UNIQUE,              -- 小文字
  last_name TEXT, first_name TEXT,
  title TEXT, department TEXT,
  company_id INTEGER REFERENCES companies(id),
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE events (
  id TEXT PRIMARY KEY,            -- Firestore の eventId
  title TEXT NOT NULL,
  date TEXT NOT NULL,
  folder TEXT,                    -- 元フォルダのパス
  video_path TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE encounters (         -- 誰と、どのイベントで会ったか
  person_id INTEGER REFERENCES people(id),
  event_id TEXT REFERENCES events(id),
  note TEXT,
  draft_id TEXT,                  -- Gmail の下書き ID
  drafted_at TEXT,
  PRIMARY KEY (person_id, event_id)
);
CREATE TABLE views (              -- kubari sync で Firestore から取り込む
  person_id INTEGER REFERENCES people(id),
  event_id TEXT REFERENCES events(id),
  first_at TEXT, last_at TEXT,
  open_count INTEGER, play_count INTEGER, max_percent INTEGER,
  PRIMARY KEY (person_id, event_id)
);
```

同じメールアドレスの人は 1 行にまとめ、`encounters` で複数イベントに紐づける。将来の「顔認識×名刺の会社別ダッシュボード」構想はこの DB を土台にできる。

---

## ✉️ お礼メールのテンプレート案

ロビーのメールスタイル（誠実・能動的・構造的）に合わせる。署名は Gmail が自動挿入するので本文に入れない。

```
件名: {イベント名} のお礼と当日の動画

{取引先名}
{姓}様

お世話になっております。スプライングローバルの表（おもて）です。

{イベント名}では名刺交換をさせていただき、ありがとうございました。
当日の様子を動画にまとめましたので、お時間のあるときにご覧ください。

▼ 動画はこちら（{姓}様のメールアドレスでログインしてご視聴いただけます）
{視聴リンク}

1. 上のリンクを開き、このメールを受け取ったアドレスを入力します
2. 届いたログイン用メールのリンクを開くと、動画が再生できます

よろしくお願いいたします。
```

【要確認】件名と本文の言い回し、動画の位置づけ（「当日の様子」でよいか）。

---

## ⚠️ 既知の問題・制約

- **未テスト**: 視聴ページは構文チェックのみ。Firebase に接続した通し確認はしていない。
- **動画 URL の性質**: 視聴ページは Storage のダウンロード URL を取得して再生する。URL の取得には許可が必要だが、取得後の URL 自体は知っていれば誰でも再生できる。許可された視聴者が URL を意図的に取り出して渡すことは防げない（画面録画と同じ水準のリスク）。
- **管理者の範囲**: セキュリティルールの既存関数 `isHihahoEditor()`（自社ドメインのアドレスと許可済み Google アカウント）＋メール確認済み。つまり自社ドメインのメールを受け取れる人は全員、管理画面を使える。本人だけに絞りたい場合はルールを変更する。
- **Storage ルールが Firestore を読む**: クロスサービスルールを使っている。初回デプロイ時に権限付与が必要になることがある（「次のステップ 0-3」）。
- **Blaze の無料枠**: 保存 5GB・ダウンロード月 100GB まで無料だが、東京リージョンのバケットに無料枠が適用されるかは未確認。予算アラートの設定を推奨。
- **HubSpot 無料版**: 開封追跡は使えるが、リンクのクリック追跡は Sales Hub の有料シートが必要。クリック以降の行動は自作の視聴ログ（ページを開いたか、何 % 見たか）で補う。
- **メールリンクログイン**: ログイン用メールは、アドレスを入力したのと同じブラウザで開く必要がある。別ブラウザで開くとアドレスの再入力を求める。
- **秘密情報**: サービスアカウントの鍵、Gmail の OAuth トークン、HubSpot のトークンはリポジトリに入れない。`~/kubari/` 配下に置き、パスは環境変数で渡す。

---

## 🔧 Claude Code への指示

このファイルを読み込んだら、以下を実行してください：

1. まず `public/video-kubari/index.html`、`firestore.rules`、`storage.rules` の該当ブロックを読み、データ構造を把握する。
2. 「次のステップ 0」の手作業が済んでいるかをロビーに確認する。済んでいなければ先に案内する。
3. `scripts/video-kubari/` に「次のステップ 1」の CLI を `--dry-run` つきで実装する。
4. 鍵・トークン類の置き場所とメールアドレスは環境変数で受け取り、コードやリポジトリに書かない。
5. 実データで動かす前に、テスト用フォルダ（ダミーの CSV と短い動画）で通し確認する。
6. Gmail への下書き作成は、最初の 1 回は 1 件だけ作ってロビーに確認してもらう。
7. 変更を push したら必ず次の 2 つを表示する：
   - GitHub Actions: https://github.com/ryou-on/CC-DEV/actions
   - 本番URL: https://cc-dev-ps7.web.app/video-kubari/

---

## 💬 引き継ぎメモ

- 出発点は「50〜200MB の動画を、見る人を制限して、無料・広告なしで配りたい」という相談。視聴者が Google アカウントを持っていない可能性があるため、メールリンク認証の自作に決まった。
- 3日前（2026-12-22）に別チャットで「VLOG Share」（Google ログイン制の動画共有、v0.1.0）のコードを作っているが、CC-DEV には未統合。目的が違う（参加者同士の共有スペース）ので、今回は流用せず別アプリにした。
- 名刺CSVは既存の meishi-sf 運用（iCloud の「#名刺ScanSnap」にイベント別フォルダ、Salesforce 日本語項目名の 15 列）をそのまま入力にする想定。変換スクリプトは `~/CC-DEV/scripts/meishi-sf/` にある。
- React 優先のルールだが、ビルドなしの単一ファイルで確実に動かすため、既存の hihaho-kb-internal と同じ素の JavaScript＋compat SDK にした。
