"""SQLite 資料表、訂單讀取與獨立的交班歷史。"""
import json
import sqlite3
from pathlib import Path
from app.common import now

def connect(path="data/workbench.db"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS orders (
      id INTEGER PRIMARY KEY, platform TEXT, shop TEXT, order_id TEXT,
      package_id TEXT, payload TEXT NOT NULL,
      UNIQUE(platform, shop, order_id, package_id));
    CREATE TABLE IF NOT EXISTS notes (
      id INTEGER PRIMARY KEY, order_pk INTEGER NOT NULL,
      status TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS imports (
      id INTEGER PRIMARY KEY, created_at TEXT, summary TEXT);
    CREATE TABLE IF NOT EXISTS demo_state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS demo_jobs (
      id INTEGER PRIMARY KEY, kind TEXT NOT NULL, shop TEXT NOT NULL,
      created_at TEXT NOT NULL, summary TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS demo_arrangements (
      order_pk INTEGER PRIMARY KEY, job_id INTEGER NOT NULL, arranged_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS demo_documents (
      order_pk INTEGER PRIMARY KEY, tracking_number TEXT NOT NULL, created_at TEXT NOT NULL);
    """)
    return db


def orders(db):
    return [dict(json.loads(r["payload"]), id=r["id"]) for r in db.execute("SELECT * FROM orders")]


def history(db, order_pk):
    return [dict(r) for r in db.execute("SELECT status,note,created_at FROM notes WHERE order_pk=? ORDER BY id DESC", (order_pk,))]


def add_note(db, order_pk, status, note):
    if status not in ["待確認", "處理中", "已結案"]:
        raise ValueError("不支援的交班狀態")
    if not db.execute("SELECT id FROM orders WHERE id=?", (order_pk,)).fetchone():
        raise ValueError("訂單找不到")
    db.execute("INSERT INTO notes(order_pk,status,note,created_at) VALUES(?,?,?,?)", (order_pk, status, note.strip(), now().isoformat()))
    db.commit()
