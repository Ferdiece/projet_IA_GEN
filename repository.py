"""Accès aux données : aucune règle HTTP dans ce module."""
from .models import Task

class TaskRepository:
    def __init__(self, conn):
        self.conn = conn

    def insert(self, payload, owner, now):
        result = self.conn.execute(
            """INSERT INTO tasks
            (title, description, status, priority, owner, created_at, updated_at)
            VALUES (?, ?, 'todo', ?, ?, ?, ?)""",
            (payload["title"], payload["description"], payload["priority"],
             owner, now, now),
        )
        return self.get(result.lastrowid, owner)

    def get(self, task_id, owner):
        row = self.conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND owner = ?",
            (task_id, owner),
        ).fetchone()
        return Task.from_row(row) if row else None

    def list(self, owner, status=None, limit=20, offset=0):
        sql = "SELECT * FROM tasks WHERE owner = ?"
        params = [owner]
        if status:
            sql += " AND status = ?"
            params.append(status)
        sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        return [Task.from_row(r) for r in self.conn.execute(sql, params)]

    def update(self, task_id, owner, changes, now):
        allowed = {"title", "description", "priority", "status"}
        if not set(changes) <= allowed:
            raise ValueError("Colonnes non autorisées")
        values = {**changes, "updated_at": now}
        setters = ", ".join(f"{key} = ?" for key in values)
        self.conn.execute(
            f"UPDATE tasks SET {setters} WHERE id = ? AND owner = ?",
            [*values.values(), task_id, owner],
        )
        return self.get(task_id, owner)

    def delete(self, task_id, owner):
        cursor = self.conn.execute(
            "DELETE FROM tasks WHERE id = ? AND owner = ?",
            (task_id, owner),
        )
        return cursor.rowcount == 1

    def count_by_status(self, owner):
        rows = self.conn.execute(
            "SELECT status, COUNT(*) AS n FROM tasks WHERE owner = ? GROUP BY status",
            (owner,),
        )
        return {r["status"]: r["n"] for r in rows}
