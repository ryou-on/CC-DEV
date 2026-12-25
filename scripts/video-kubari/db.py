"""kubari のローカル SQLite（保存先は iCloud の外: ~/kubari/kubari.db）。

現状: スキーマ定義と初期化のみ。kubari run の本実行で使う予定。
"""
import os
import sqlite3
from pathlib import Path

DEFAULT_DB = Path(os.environ.get("KUBARI_DB", Path.home() / "kubari" / "kubari.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  website TEXT
);
CREATE TABLE IF NOT EXISTS people (
  id INTEGER PRIMARY KEY,
  email TEXT UNIQUE,
  last_name TEXT, first_name TEXT,
  title TEXT, department TEXT,
  company_id INTEGER REFERENCES companies(id),
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS events (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  date TEXT NOT NULL,
  folder TEXT,
  video_path TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS encounters (
  person_id INTEGER REFERENCES people(id),
  event_id TEXT REFERENCES events(id),
  note TEXT,
  draft_id TEXT,
  drafted_at TEXT,
  PRIMARY KEY (person_id, event_id)
);
CREATE TABLE IF NOT EXISTS views (
  person_id INTEGER REFERENCES people(id),
  event_id TEXT REFERENCES events(id),
  first_at TEXT, last_at TEXT,
  open_count INTEGER, play_count INTEGER, max_percent INTEGER,
  PRIMARY KEY (person_id, event_id)
);
"""


def init_db(path: Path = DEFAULT_DB) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.commit()
    return conn
