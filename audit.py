"""Journal d'événements métier conservé après suppression."""
from .models import Event

class AuditRepository:
    def __init__(self, conn):
        self.conn = conn

    def record(self, task_id, action, actor, now):
        self.conn.execute(
            "INSERT INTO events(task_id, action, actor, created_at) VALUES (?, ?, ?, ?)",
            (task_id, action, actor, now),
        )

    def history(self, actor, task_id):
        rows = self.conn.execute(
            """SELECT task_id, action, actor, created_at FROM events
            WHERE actor = ? AND task_id = ? ORDER BY id ASC""",
            (actor, task_id),
        )
        return [Event(**dict(row)) for row in rows]
