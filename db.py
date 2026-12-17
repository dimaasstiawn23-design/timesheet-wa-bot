import sqlite3
from pathlib import Path

DB_PATH = Path("timesheet_bot.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversation_state (
                session_id TEXT PRIMARY KEY,
                target_date TEXT,
                step TEXT NOT NULL DEFAULT 'IDLE',
                selected_project_key TEXT,
                selected_task_key TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS timesheet_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                log_date TEXT NOT NULL,
                business_unit TEXT NOT NULL,
                project TEXT NOT NULL,
                module TEXT NOT NULL,
                project_task TEXT NOT NULL,
                notes TEXT NOT NULL,
                duration_hour INTEGER NOT NULL,
                is_synced INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def get_or_create_state(session_id: str) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM conversation_state WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        if not row:
            conn.execute(
                "INSERT INTO conversation_state (session_id, step) VALUES (?, 'IDLE')",
                (session_id,),
            )
            row = conn.execute(
                "SELECT * FROM conversation_state WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        return dict(row)


def update_state(
    session_id: str,
    step: str,
    project_key: str = None,
    task_key: str = None,
    target_date: str = None,
):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO conversation_state (session_id, step, selected_project_key, selected_task_key, target_date)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                step = excluded.step,
                selected_project_key = excluded.selected_project_key,
                selected_task_key = excluded.selected_task_key,
                target_date = excluded.target_date,
                updated_at = CURRENT_TIMESTAMP
            """,
            (session_id, step, project_key, task_key, target_date),
        )


def add_entry(
    log_date: str,
    business_unit: str,
    project: str,
    module: str,
    project_task: str,
    notes: str,
    duration: int,
):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO timesheet_entries
                (log_date, business_unit, project, module, project_task, notes, duration_hour)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (log_date, business_unit, project, module, project_task, notes, duration),
        )


def get_daily_summary(log_date: str) -> tuple[list[dict], int]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM timesheet_entries WHERE log_date = ? ORDER BY id ASC",
            (log_date,),
        ).fetchall()
        entries = [dict(r) for r in rows]
        total_hours = sum(e["duration_hour"] for e in entries)
        return entries, total_hours


def mark_entries_synced(log_date: str):
    with get_conn() as conn:
        conn.execute(
            "UPDATE timesheet_entries SET is_synced = 1 WHERE log_date = ?",
            (log_date,),
        )