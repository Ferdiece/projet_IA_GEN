from .helpers import DatabaseTestCase
from taskboard.repository import TaskRepository
from taskboard.audit import AuditRepository

class RepositoryTests(DatabaseTestCase):
    def test_isolation(self):
        self.sample("alice")
        self.sample("bob")
        with self.db.transaction() as conn:
            self.assertEqual(len(TaskRepository(conn).list("alice")), 1)

    def test_rollback(self):
        with self.assertRaises(RuntimeError):
            with self.db.transaction() as conn:
                TaskRepository(conn).insert(
                    {"title": "rollback", "description": "", "priority": "normal"},
                    "alice", self.clock(),
                )
                raise RuntimeError("annulation")
        self.assertEqual(self.service.list("alice"), [])

    def test_audit_is_ordered(self):
        task = self.sample()
        self.service.update(task.id, {"title": "modifiée"}, "alice")
        with self.db.transaction() as conn:
            actions = [e.action for e in AuditRepository(conn).history("alice", task.id)]
        self.assertEqual(actions, ["created", "updated"])

    def test_count_by_status_private(self):
        alice = self.sample()
        self.sample("bob")
        self.service.update(alice.id, {"status": "done"}, "alice")
        with self.db.transaction() as conn:
            self.assertEqual(TaskRepository(conn).count_by_status("alice"), {"done": 1})
