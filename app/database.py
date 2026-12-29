
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).resolve().parent.parent / "daichi.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def init_db():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (chat_id)
                REFERENCES chats(id)
                ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS token_usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                input_tokens INTEGER NOT NULL DEFAULT 0,
                output_tokens INTEGER NOT NULL DEFAULT 0,
                total_tokens INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (chat_id)
                REFERENCES chats(id)
                ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS provider_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT NOT NULL,
                model TEXT NOT NULL,
                response_time_ms INTEGER NOT NULL DEFAULT 0,
                success INTEGER NOT NULL DEFAULT 0,
                input_tokens INTEGER NOT NULL DEFAULT 0,
                output_tokens INTEGER NOT NULL DEFAULT 0,
                total_tokens INTEGER NOT NULL DEFAULT 0,
                error TEXT,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)


def create_chat(title):
    now = datetime.now().isoformat(timespec="seconds")

    with get_connection() as connection:
        cursor = connection.execute(
            """INSERT INTO chats (title, created_at, updated_at)
               VALUES (?, ?, ?)""",
            (title, now, now)
        )

        return cursor.lastrowid


def save_message(chat_id, role, content):
    now = datetime.now().isoformat(timespec="seconds")

    with get_connection() as connection:
        connection.execute(
            """INSERT INTO messages
               (chat_id, role, content, created_at)
               VALUES (?, ?, ?, ?)""",
            (chat_id, role, content, now)
        )

        connection.execute(
            "UPDATE chats SET updated_at = ? WHERE id = ?",
            (now, chat_id)
        )


def save_usage(chat_id, usage):
    now = datetime.now().isoformat(timespec="seconds")

    with get_connection() as connection:
        connection.execute(
            """INSERT INTO token_usage
               (chat_id, input_tokens, output_tokens,
                total_tokens, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (
                chat_id,
                usage.get("input_tokens", 0),
                usage.get("output_tokens", 0),
                usage.get("total_tokens", 0),
                now
            )
        )



def save_provider_request(
    provider,
    model,
    response_time_ms,
    success,
    usage=None,
    error=None
):
    usage = usage or {}
    now = datetime.now().isoformat(timespec="seconds")

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO provider_requests (
                provider, model, response_time_ms, success,
                input_tokens, output_tokens, total_tokens,
                error, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                provider,
                model,
                response_time_ms,
                int(bool(success)),
                usage.get("input_tokens", 0),
                usage.get("output_tokens", 0),
                usage.get("total_tokens", 0),
                error,
                now
            )
        )


def get_provider_stats():
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT
                provider,
                COUNT(*) AS total_requests,
                SUM(success) AS successful_requests,
                SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END)
                    AS failed_requests,
                ROUND(AVG(response_time_ms), 2)
                    AS average_response_ms,
                SUM(total_tokens) AS total_tokens
            FROM provider_requests
            GROUP BY provider
            ORDER BY total_requests DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_usage_stats():
    with get_connection() as connection:
        row = connection.execute("""
            SELECT
                COALESCE(SUM(input_tokens), 0) AS input_tokens,
                COALESCE(SUM(output_tokens), 0) AS output_tokens,
                COALESCE(SUM(total_tokens), 0) AS total_tokens
            FROM token_usage
        """).fetchone()

        return dict(row)


def get_all_chats():
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT id, title, created_at, updated_at
               FROM chats
               ORDER BY updated_at DESC"""
        ).fetchall()

        return [dict(row) for row in rows]


def get_chat_messages(chat_id):
    with get_connection() as connection:
        chat = connection.execute(
            "SELECT id, title FROM chats WHERE id = ?",
            (chat_id,)
        ).fetchone()

        if chat is None:
            return None

        messages = connection.execute(
            """SELECT role, content, created_at
               FROM messages
               WHERE chat_id = ?
               ORDER BY id ASC"""
        , (chat_id,)).fetchall()

        return {
            "id": chat["id"],
            "title": chat["title"],
            "messages": [dict(row) for row in messages]
        }

def get_setting(key, default=None):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT value FROM app_settings WHERE key = ?",
            (key,)
        ).fetchone()

        return row["value"] if row else default


def save_setting(key, value):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO app_settings (key, value)
            VALUES (?, ?)
            ON CONFLICT(key)
            DO UPDATE SET value = excluded.value
            """,
            (key, value)
        )
def delete_chat(chat_id):
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM chats WHERE id = ?",
            (chat_id,)
        )

        return cursor.rowcount > 0
