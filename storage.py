"""Local SQLite scan history; no original uploaded images are stored."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

class History:
    def __init__(self, db):
        self.db = Path(db)
        self.db.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS scans (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              label TEXT NOT NULL, confidence REAL NOT NULL, uncertain INTEGER NOT NULL,
              created_at TEXT NOT NULL)''')

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def add(self, result):
        with self.connect() as conn:
            conn.execute('INSERT INTO scans (label,confidence,uncertain,created_at) VALUES (?,?,?,?)',
                         (result['label'], result['confidence'], int(result['uncertain']), datetime.now(timezone.utc).isoformat()))

    def list(self, limit=100):
        with self.connect() as conn:
            return [dict(row) for row in conn.execute('SELECT * FROM scans ORDER BY id DESC LIMIT ?', (limit,))]

    def stats(self):
        with self.connect() as conn:
            overall = conn.execute('SELECT COUNT(*) AS total, COALESCE(SUM(uncertain),0) AS uncertain, AVG(confidence) AS average FROM scans').fetchone()
            groups = conn.execute('SELECT label, COUNT(*) AS total FROM scans WHERE uncertain=0 GROUP BY label').fetchall()
        return {'total': overall['total'], 'uncertain': overall['uncertain'],
                'average': round(overall['average'], 1) if overall['average'] is not None else None,
                'by_category': {row['label']: row['total'] for row in groups}}

    def daily_counts(self, days=7):
        today = datetime.now(timezone.utc).date()
        dates = [(today - timedelta(days=offset)).isoformat() for offset in range(days-1, -1, -1)]
        with self.connect() as conn:
            rows = conn.execute('SELECT substr(created_at,1,10) AS day, COUNT(*) AS total FROM scans WHERE created_at >= ? GROUP BY day', (dates[0],)).fetchall()
        counts = {row['day']: row['total'] for row in rows}
        return [{'date': day, 'total': counts.get(day, 0)} for day in dates]

    def iter_export(self):
        with self.connect() as conn:
            cursor = conn.execute('SELECT * FROM scans ORDER BY id DESC')
            for row in cursor:
                yield dict(row)

    def clear(self):
        with self.connect() as conn:
            conn.execute('DELETE FROM scans')
