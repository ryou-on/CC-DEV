#!/usr/bin/env python3
"""kubari: 動画配りおじさん Mac 側 CLI（Phase 1）

使い方:
  python3 kubari.py run <イベントフォルダ> --dry-run     # 確認のみ（何も書き込まない）
  python3 kubari.py run <イベントフォルダ> --limit 1     # 本実行。下書きは先頭N名だけ作る
  python3 kubari.py run <イベントフォルダ>               # 本実行（全員分の下書き）

本実行に必要な環境変数（秘密情報はリポジトリに置かない）:
  KUBARI_SA_KEY        Firebase サービスアカウント鍵 JSON のパス（例 ~/kubari/sa.json）
  KUBARI_BUCKET        Storage バケット名（Firebase コンソールで確認）
  KUBARI_GMAIL_CREDS   Gmail OAuth クライアント JSON のパス（例 ~/kubari/gmail_client.json）
  KUBARI_GMAIL_TOKEN   Gmail OAuth トークンの保存先（初回実行時に作成。例 ~/kubari/gmail_token.json）
  KUBARI_DB            SQLite の保存先（既定 ~/kubari/kubari.db）

現状: sync / list は未実装。
"""
import argparse
import base64
import csv
import io
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import db  # noqa: E402

TEMPLATE_PATH = HERE / "templates" / "thanks.txt"
VIDEO_EXTS = {".mp4", ".mov"}
MAX_UPLOAD_MB = 200
FIREBASE_PROJECT = "cc-dev-ps7"
EVENTS_COLLECTION = "video-kubari-events"
VIEW_URL_BASE = "https://cc-dev-ps7.web.app/video-kubari/?e="
FOLDER_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_(.+)$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
REQUIRED_COLS = ["姓", "名", "取引先名", "メール"]
GMAIL_SCOPE = ["https://www.googleapis.com/auth/gmail.compose"]


# ---------- 入力の読み取り ----------

def parse_folder(folder: Path):
    m = FOLDER_RE.match(folder.name)
    if not m:
        raise SystemExit(f"フォルダ名が「YYYY-MM-DD_イベント名」になっていません: {folder.name}")
    return m.group(1), m.group(2)


def read_csv_rows(path: Path):
    raw = path.read_bytes()
    text = None
    for enc in ("utf-8-sig", "cp932"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise SystemExit(f"CSV の文字コードを判定できません: {path.name}")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    missing = [c for c in REQUIRED_COLS if c not in (reader.fieldnames or [])]
    if missing:
        raise SystemExit(f"{path.name} に必要な列がありません: {', '.join(missing)}")
    return list(reader)


def collect_contacts(folder: Path):
    """名刺CSVを全部読み、メールで重複排除する。返り値: (contacts, warnings)"""
    csvs = sorted(folder.glob("*.csv"))
    if not csvs:
        raise SystemExit("名刺CSV（*.csv）が見つかりません")
    contacts, warnings, seen = [], [], set()
    for csv_path in csvs:
        for i, row in enumerate(read_csv_rows(csv_path), start=2):
            email = (row.get("メール") or "").strip().lower()
            name = f"{row.get('姓', '')}{row.get('名', '')}".strip() or "(氏名なし)"
            where = f"{csv_path.name}:{i}行目 {name}"
            if not email:
                warnings.append(f"メール空欄のためスキップ: {where}")
                continue
            if not EMAIL_RE.match(email):
                warnings.append(f"メール形式が不正のためスキップ: {where} [{email}]")
                continue
            if email in seen:
                warnings.append(f"メール重複のため2件目以降を無視: {where} [{email}]")
                continue
            seen.add(email)
            contacts.append({
                "email": email,
                "last_name": (row.get("姓") or "").strip(),
                "first_name": (row.get("名") or "").strip(),
                "company": (row.get("取引先名") or "").strip(),
            })
    return contacts, warnings


def find_video(folder: Path) -> Path:
    videos = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS)
    if len(videos) != 1:
        raise SystemExit(f"動画は1本だけ置いてください（見つかった数: {len(videos)}）")
    return videos[0]


def render_template(template: str, contact: dict, title: str, event_id: str) -> str:
    view_url = VIEW_URL_BASE + event_id
    return (template
            .replace("{イベント名}", title)
            .replace("{取引先名}", contact["company"])
            .replace("{姓}", contact["last_name"])
            .replace("{視聴リンク}", view_url))


def template_subject_and_body(rendered: str):
    first, _, rest = rendered.partition("\n")
    subject = first.removeprefix("件名: ").strip()
    return subject, rest.lstrip("\n")


# ---------- 本実行の部品 ----------

def compress_if_needed(video: Path, size_mb: float) -> Path:
    if size_mb <= MAX_UPLOAD_MB:
        return video
    out = video.with_name(f"{video.stem}_200MB.mp4")
    if out.exists():
        return out  # 既存の圧縮版は上書きしない（再利用）
    cmd = [
        "ffmpeg", "-y", "-i", str(video),
        "-vf", "scale='if(gt(iw,ih),min(1280,iw),-2)':'if(gt(iw,ih),-2,min(1280,ih))'",
        "-c:v", "libx264", "-crf", "28", "-preset", "medium",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        str(out),
    ]
    subprocess.run(cmd, check=True)
    return out


def firebase_clients():
    import firebase_admin
    from firebase_admin import credentials, firestore, storage
    key = os.environ.get("KUBARI_SA_KEY")
    bucket = os.environ.get("KUBARI_BUCKET")
    if not key or not bucket:
        raise SystemExit("環境変数 KUBARI_SA_KEY と KUBARI_BUCKET を設定してください")
    if not firebase_admin._apps:
        firebase_admin.initialize_app(
            credentials.Certificate(os.path.expanduser(key)),
            {"storageBucket": bucket, "projectId": FIREBASE_PROJECT},
        )
    return firestore.client(), storage.bucket()


def gmail_service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    creds_path = os.environ.get("KUBARI_GMAIL_CREDS")
    token_path = os.environ.get("KUBARI_GMAIL_TOKEN")
    if not creds_path or not token_path:
        raise SystemExit("環境変数 KUBARI_GMAIL_CREDS と KUBARI_GMAIL_TOKEN を設定してください")
    token_path = os.path.expanduser(token_path)
    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, GMAIL_SCOPE)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(os.path.expanduser(creds_path), GMAIL_SCOPE)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def make_draft(service, to_email: str, subject: str, body: str) -> str:
    msg = EmailMessage()
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body, charset="utf-8")
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    created = service.users().drafts().create(userId="me", body={"message": {"raw": raw}}).execute()
    return created["id"]


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------- run ----------

def cmd_run(args) -> int:
    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        raise SystemExit(f"フォルダが存在しません: {folder}")

    date, title = parse_folder(folder)
    contacts, warnings = collect_contacts(folder)
    video = find_video(folder)
    size_mb = video.stat().st_size / (1024 * 1024)
    needs_compress = size_mb > MAX_UPLOAD_MB

    marker = folder / "kubari.json"
    if marker.exists() and not args.force:
        raise SystemExit(f"処理済みです（kubari.json あり）。再実行は --force: {marker}")

    drafts_target = contacts[: args.limit] if args.limit else contacts

    print(f"イベント: {title}")
    print(f"日付: {date}")
    print(f"動画: {video.name} ({size_mb:.1f} MB)"
          + ("  → 200MB超のため ffmpeg で圧縮して upload" if needs_compress else ""))
    print(f"許可人数（視聴者）: {len(contacts)}")
    print(f"下書き作成予定: {len(drafts_target)}（1人1通）")
    print("視聴リンク: " + VIEW_URL_BASE + "<eventId>  ※eventId は Firestore が採番")

    if warnings:
        print(f"\n警告 {len(warnings)} 件:")
        for w in warnings:
            print(f"  - {w}")

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    if contacts:
        print("\n--- 下書きプレビュー（先頭1名）---")
        print(render_template(template, contacts[0], title, "<eventId>"))

    if args.dry_run:
        print("\n[dry-run] 何もアップロード・作成していません。")
        return 0

    print("\n次の処理は外部に書き込みます:")
    print("  - Storage へ動画をアップロード")
    print("  - Firestore に video-kubari-events のイベントを作成（許可メール一覧つき）")
    print("  - SQLite（~/kubari/kubari.db）に人・会社・イベント・出会いを記録")
    print(f"  - Gmail に下書きを {len(drafts_target)} 通作成（送信はしません）")
    if input("実行しますか？ yes と入力 > ").strip() != "yes":
        print("中止しました。")
        return 1

    # 1. 動画（必要なら圧縮）→ Storage
    upload_file = compress_if_needed(video, size_mb)
    ext = upload_file.suffix.lower()
    content_type = "video/quicktime" if ext == ".mov" else "video/mp4"
    fs, bucket = firebase_clients()

    # 2. Firestore にイベント作成（eventId はこの時点で採番）
    doc_ref = fs.collection(EVENTS_COLLECTION).document()
    event_id = doc_ref.id
    video_path = f"video-kubari/{event_id}/video{ext}"
    from firebase_admin import firestore as fb_firestore
    bucket.blob(video_path).upload_from_filename(str(upload_file), content_type=content_type)
    doc_ref.set({
        "title": title,
        "date": date,
        "description": "",
        "allowedEmails": [c["email"] for c in contacts],
        "videoPath": video_path,
        "videoName": video.name,
        "createdAt": fb_firestore.SERVER_TIMESTAMP,
        "updatedAt": fb_firestore.SERVER_TIMESTAMP,
    })
    print(f"Firestore 作成: {event_id}")

    # 3. SQLite
    conn = db.init_db(Path(os.path.expanduser(os.environ.get("KUBARI_DB", str(db.DEFAULT_DB)))))
    conn.execute("INSERT OR REPLACE INTO events (id, title, date, folder, video_path) VALUES (?,?,?,?,?)",
                 (event_id, title, date, str(folder), video_path))
    company_ids = {}
    person_ids = {}
    for c in contacts:
        if c["company"]:
            conn.execute("INSERT OR IGNORE INTO companies (name) VALUES (?)", (c["company"],))
            company_ids[c["company"]] = conn.execute(
                "SELECT id FROM companies WHERE name=?", (c["company"],)).fetchone()[0]
        conn.execute(
            "INSERT INTO people (email, last_name, first_name, company_id) VALUES (?,?,?,?) "
            "ON CONFLICT(email) DO UPDATE SET last_name=excluded.last_name, first_name=excluded.first_name, "
            "company_id=COALESCE(excluded.company_id, people.company_id)",
            (c["email"], c["last_name"], c["first_name"], company_ids.get(c["company"])))
        person_ids[c["email"]] = conn.execute("SELECT id FROM people WHERE email=?", (c["email"],)).fetchone()[0]
    conn.commit()

    # 4. Gmail 下書き（1人1通）
    service = gmail_service()
    drafts = {}
    failed = []
    for c in drafts_target:
        try:
            rendered = render_template(template, c, title, event_id)
            subject, body = template_subject_and_body(rendered)
            draft_id = make_draft(service, c["email"], subject, body)
            drafts[c["email"]] = draft_id
            conn.execute(
                "INSERT OR REPLACE INTO encounters (person_id, event_id, draft_id, drafted_at) VALUES (?,?,?,?)",
                (person_ids[c["email"]], event_id, draft_id, now_iso()))
            conn.commit()
            print(f"下書き作成: {c['email']}")
        except Exception as e:  # 1件失敗しても残りは続ける
            failed.append((c["email"], str(e)))
            print(f"下書き失敗: {c['email']}: {e}", file=sys.stderr)

    # 5. 二重実行防止マーカー（部分失敗時は processed=false のまま残す）
    marker_data = {
        "eventId": event_id,
        "processedAt": now_iso(),
        "videoPath": video_path,
        "drafts": drafts,
        "failed": [{"email": e, "error": m} for e, m in failed],
        "processed": not failed and len(drafts_target) == len(contacts),
    }
    marker.write_text(json.dumps(marker_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n完了: 下書き {len(drafts)} 通 / 失敗 {len(failed)} 件")
    print(f"視聴リンク: {VIEW_URL_BASE}{event_id}")
    return 0 if not failed else 3


def build_parser():
    p = argparse.ArgumentParser(prog="kubari", description="動画配りおじさん CLI")
    sub = p.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="イベントフォルダを処理する")
    run.add_argument("folder", help="イベントフォルダ（YYYY-MM-DD_イベント名）")
    run.add_argument("--dry-run", action="store_true", help="確認のみ。何も書き込まない")
    run.add_argument("--limit", type=int, default=0, help="下書きを先頭N名だけ作る（初回は 1 を推奨）")
    run.add_argument("--force", action="store_true", help="kubari.json があっても実行する")
    run.set_defaults(func=cmd_run)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
