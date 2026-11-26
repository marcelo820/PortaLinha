
import sqlite3
from contextlib import contextmanager

from app.config import DATABASE_PATH


@contextmanager
def connect():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                size INTEGER NOT NULL,
                sha256 TEXT NOT NULL UNIQUE,
                storage_path TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_id INTEGER,
                file_name TEXT NOT NULL,
                action TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (file_id) REFERENCES files(id)
            )
        """)


def add_file(name, size, sha256, storage_path):
    with connect() as db:
        cursor = db.execute("""
            INSERT INTO files (name, size, sha256, storage_path)
            VALUES (?, ?, ?, ?)
        """, (name, size, sha256, storage_path))

        return cursor.lastrowid


def find_file_by_hash(sha256):
    with connect() as db:
        return db.execute("""
            SELECT * FROM files WHERE sha256 = ?
        """, (sha256,)).fetchone()


def list_files(search=""):
    with connect() as db:
        return db.execute("""
            SELECT id, name, size, created_at, storage_path, sha256
            FROM files
            WHERE name LIKE ?
            ORDER BY created_at DESC, id DESC
        """, (f"%{search}%",)).fetchall()


def delete_file(file_id):
    with connect() as db:
        db.execute("DELETE FROM files WHERE id = ?", (file_id,))


def add_history(file_id, file_name, action):
    with connect() as db:
        db.execute("""
            INSERT INTO history (file_id, file_name, action)
            VALUES (?, ?, ?)
        """, (file_id, file_name, action))


def list_history(limit=100):
    with connect() as db:
        return db.execute("""
            SELECT file_name, action, created_at
            FROM history
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()
