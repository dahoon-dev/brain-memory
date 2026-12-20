"""Persistent local knowledge records, independent of AI and MCP services."""

import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


class MemoryStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, content TEXT NOT NULL,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS memory_tags (
                    memory_id TEXT NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
                    tag TEXT NOT NULL COLLATE NOCASE,
                    PRIMARY KEY (memory_id, tag)
                );
                CREATE INDEX IF NOT EXISTS idx_memory_tags_tag ON memory_tags(tag);
            """)

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _tags(tags):
        return list(dict.fromkeys(tag.strip().casefold() for tag in tags if tag.strip()))

    @staticmethod
    def _serialize(db, row):
        if row is None:
            return None
        data = dict(row)
        data['tags'] = [r['tag'] for r in db.execute(
            'SELECT tag FROM memory_tags WHERE memory_id = ? ORDER BY tag', (row['id'],)
        )]
        return data

    def create(self, title, content, tags):
        memory_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            db.execute('INSERT INTO memories VALUES (?, ?, ?, ?, ?)',
                       (memory_id, title, content, now, now))
            db.executemany('INSERT INTO memory_tags VALUES (?, ?)',
                           [(memory_id, tag) for tag in self._tags(tags)])
            return self._serialize(db, db.execute('SELECT * FROM memories WHERE id = ?', (memory_id,)).fetchone())

    def get(self, memory_id):
        with self._connect() as db:
            return self._serialize(db, db.execute('SELECT * FROM memories WHERE id = ?', (memory_id,)).fetchone())

    def search(self, query='', tag=None, limit=20, offset=0):
        conditions, params = [], []
        for term in query.split():
            escaped = term.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
            conditions.append("(title LIKE ? ESCAPE '\\' OR content LIKE ? ESCAPE '\\')")
            params.extend([f'%{escaped}%', f'%{escaped}%'])
        if tag:
            conditions.append('EXISTS (SELECT 1 FROM memory_tags t WHERE t.memory_id = m.id AND t.tag = ?)')
            params.append(tag.strip().casefold())
        where = ' WHERE ' + ' AND '.join(conditions) if conditions else ''
        with self._connect() as db:
            total = db.execute('SELECT COUNT(*) FROM memories m' + where, params).fetchone()[0]
            rows = db.execute('SELECT m.* FROM memories m' + where +
                              ' ORDER BY updated_at DESC, id LIMIT ? OFFSET ?',
                              [*params, limit, offset]).fetchall()
            return {'items': [self._serialize(db, row) for row in rows], 'total': total,
                    'limit': limit, 'offset': offset}

    def update(self, memory_id, title, content, tags):
        with self._connect() as db:
            cursor = db.execute('UPDATE memories SET title = ?, content = ?, updated_at = ? WHERE id = ?',
                                (title, content, datetime.now(timezone.utc).isoformat(), memory_id))
            if not cursor.rowcount:
                return None
            db.execute('DELETE FROM memory_tags WHERE memory_id = ?', (memory_id,))
            db.executemany('INSERT INTO memory_tags VALUES (?, ?)',
                           [(memory_id, tag) for tag in self._tags(tags)])
            return self._serialize(db, db.execute('SELECT * FROM memories WHERE id = ?', (memory_id,)).fetchone())

    def delete(self, memory_id):
        with self._connect() as db:
            return db.execute('DELETE FROM memories WHERE id = ?', (memory_id,)).rowcount > 0
