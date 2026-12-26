"""Local agent workflow foundation. Integrate with authenticated UI before deployment.
Use only trusted, explicitly registered handlers. Never register arbitrary shell execution.
"""
import json
import sqlite3
import uuid

class Workflow:
    def __init__(self, db_path, handlers):
        self.db_path = db_path
        self.handlers = dict(handlers)
        with self.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
              id TEXT PRIMARY KEY, steps TEXT NOT NULL, pos INTEGER DEFAULT 0,
              status TEXT NOT NULL, results TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS memory (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            """)

    def db(self):
        return sqlite3.connect(self.db_path)

    def create(self, steps):
        # Each step names a registered handler and supplies JSON arguments.
        if not steps or any(s.get("name") not in self.handlers for s in steps):
            raise ValueError("Unknown or empty steps")
        tid = str(uuid.uuid4())
        with self.db() as db:
            db.execute("INSERT INTO tasks VALUES (?, ?, 0, 'awaiting_approval', '[]')",
                       (tid, json.dumps(steps)))
        return tid

    def inspect(self, tid):
        with self.db() as db:
            row = db.execute("SELECT steps,pos,status,results FROM tasks WHERE id=?", (tid,)).fetchone()
        if not row:
            raise KeyError(tid)
        return dict(steps=json.loads(row[0]), pos=row[1], status=row[2], results=json.loads(row[3]))

    async def approve_next(self, tid):
        # Call only after authenticated user approval of the displayed step.
        task = self.inspect(tid)
        if task["status"] not in ("awaiting_approval", "failed"):
            raise ValueError("Task not ready")
        step = task["steps"][task["pos"]]
        with self.db() as db:
            changed = db.execute("UPDATE tasks SET status='running' WHERE id=? AND pos=? AND status IN ('awaiting_approval','failed')",
                                 (tid, task["pos"])).rowcount
        if not changed:
            raise ValueError("Task already running")
        try:
            result = await self.handlers[step["name"]](step.get("args", {}))
            results = task["results"] + [result]
            encoded = json.dumps(results)
        except Exception:
            with self.db() as db:
                db.execute("UPDATE tasks SET status='failed' WHERE id=?", (tid,))
            raise
        pos = task["pos"] + 1
        status = "completed" if pos == len(task["steps"]) else "awaiting_approval"
        with self.db() as db:
            db.execute("UPDATE tasks SET pos=?,status=?,results=? WHERE id=?", (pos,status,encoded,tid))
        return self.inspect(tid)

    def remember(self, key, value):
        # Invoke only with explicit consent; isolate storage per user.
        with self.db() as db:
            db.execute("INSERT OR REPLACE INTO memory VALUES (?,?)", (key,json.dumps(value)))

    def recall(self, key):
        with self.db() as db:
            row = db.execute("SELECT value FROM memory WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def forget(self, key):
        with self.db() as db:
            db.execute("DELETE FROM memory WHERE key=?", (key,))
