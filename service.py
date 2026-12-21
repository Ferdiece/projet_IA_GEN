"""Orchestration des opérations de tâche, transactions et règles métier."""
from datetime import datetime, timezone
from .repository import TaskRepository
from .audit import AuditRepository
from .validation import create_payload, update_payload
from .errors import NotFound, Conflict

TRANSITIONS = {
    "todo": {"doing", "done"},
    "doing": {"todo", "done"},
    "done": {"todo"},
}

def utc_now():
    return datetime.now(timezone.utc).isoformat()

class TaskService:
    def __init__(self, database, clock=utc_now):
        self.database = database
        self.clock = clock

    def create(self, data, actor):
        payload = create_payload(data)
        now = self.clock()
        with self.database.transaction() as conn:
            task = TaskRepository(conn).insert(payload, actor, now)
            AuditRepository(conn).record(task.id, "created", actor, now)
            return task

    def get(self, task_id, actor):
        with self.database.transaction() as conn:
            task = TaskRepository(conn).get(task_id, actor)
            if task is None:
                raise NotFound("Tâche introuvable")
            return task

    def list(self, actor, status=None, limit=20, offset=0):
        with self.database.transaction() as conn:
            return TaskRepository(conn).list(actor, status, limit, offset)

    def update(self, task_id, data, actor):
        changes = update_payload(data)
        with self.database.transaction() as conn:
            repo = TaskRepository(conn)
            current = repo.get(task_id, actor)
            if not current:
                raise NotFound("Tâche introuvable")
            target = changes.get("status", current.status)
            if target != current.status and target not in TRANSITIONS[current.status]:
                raise Conflict("Transition interdite")
            now = self.clock()
            updated = repo.update(task_id, actor, changes, now)
            AuditRepository(conn).record(task_id, "updated", actor, now)
            return updated

    def delete(self, task_id, actor):
        with self.database.transaction() as conn:
            repo = TaskRepository(conn)
            if not repo.delete(task_id, actor):
                raise NotFound("Tâche introuvable")
            AuditRepository(conn).record(task_id, "deleted", actor, self.clock())

    def history(self, task_id, actor):
        with self.database.transaction() as conn:
            return AuditRepository(conn).history(actor, task_id)
