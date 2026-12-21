from .helpers import DatabaseTestCase
from taskboard.errors import NotFound, Conflict, ValidationError

class TaskServiceTests(DatabaseTestCase):
    def test_create_defaults(self):
        task = self.sample()
        self.assertEqual(task.title, "Écrire les tests")
        self.assertEqual(task.description, "")
        self.assertEqual(task.priority, "normal")
        self.assertEqual(task.status, "todo")
        self.assertEqual(task.owner, "alice")
        self.assertEqual(task.created_at, self.clock())

    def test_create_rejects_empty_title(self):
        with self.assertRaises(ValidationError):
            self.service.create({"title": "   "}, "alice")
        self.assertEqual(self.service.list("alice"), [])

    def test_create_records_event(self):
        task = self.sample()
        history = self.service.history(task.id, "alice")
        self.assertEqual([e.action for e in history], ["created"])

    def test_other_owner_is_hidden(self):
        task = self.sample()
        with self.assertRaises(NotFound):
            self.service.get(task.id, "bob")
        self.assertEqual(self.service.list("bob"), [])

    def test_valid_transition(self):
        task = self.sample()
        updated = self.service.update(task.id, {"status": "doing"}, "alice")
        self.assertEqual(updated.status, "doing")

    def test_forbidden_transition(self):
        task = self.sample()
        self.service.update(task.id, {"status": "done"}, "alice")
        with self.assertRaises(Conflict):
            self.service.update(task.id, {"status": "doing"}, "alice")

    def test_delete_keeps_history(self):
        task = self.sample()
        self.service.delete(task.id, "alice")
        with self.assertRaises(NotFound):
            self.service.get(task.id, "alice")
        self.assertEqual(
            [e.action for e in self.service.history(task.id, "alice")],
            ["created", "deleted"],
        )

    def test_update_wrong_owner(self):
        task = self.sample()
        with self.assertRaises(NotFound):
            self.service.update(task.id, {"title": "Interdit"}, "bob")

    def test_filtered_list(self):
        first = self.sample()
        second = self.sample(title="Autre")
        self.service.update(second.id, {"status": "done"}, "alice")
        self.assertEqual([t.id for t in self.service.list("alice", "todo")], [first.id])

    def test_pagination_newest_first(self):
        first = self.sample()
        second = self.sample()
        self.assertEqual([t.id for t in self.service.list("alice", limit=1)], [second.id])
        self.assertEqual([t.id for t in self.service.list("alice", offset=1)], [first.id])

    def test_update_preserves_description(self):
        task = self.sample(description="À préserver")
        updated = self.service.update(task.id, {"priority": "high"}, "alice")
        self.assertEqual(updated.description, "À préserver")
        self.assertEqual(updated.priority, "high")

    def test_todo_can_move_directly_to_done(self):
        task = self.sample()
        updated = self.service.update(task.id, {"status": "done"}, "alice")
        self.assertEqual(updated.status, "done")

    def test_done_can_reopen_to_todo(self):
        task = self.sample()
        self.service.update(task.id, {"status": "done"}, "alice")
        updated = self.service.update(task.id, {"status": "todo"}, "alice")
        self.assertEqual(updated.status, "todo")

    def test_invalid_update_creates_no_event(self):
        task = self.sample()
        with self.assertRaises(ValidationError):
            self.service.update(task.id, {"priority": "urgent"}, "alice")
        self.assertEqual([e.action for e in self.service.history(task.id, "alice")], ["created"])

    def test_delete_wrong_owner(self):
        task = self.sample()
        with self.assertRaises(NotFound):
            self.service.delete(task.id, "bob")
        self.assertEqual(self.service.get(task.id, "alice"), task)

    def test_history_private(self):
        task = self.sample()
        self.assertEqual(self.service.history(task.id, "bob"), [])

    def test_history_unknown_is_empty(self):
        self.assertEqual(self.service.history(999, "alice"), [])

    def test_multiple_updates_record_each_event(self):
        task = self.sample()
        self.service.update(task.id, {"title": "A"}, "alice")
        self.service.update(task.id, {"title": "B"}, "alice")
        self.assertEqual(
            [e.action for e in self.service.history(task.id, "alice")],
            ["created", "updated", "updated"],
        )
