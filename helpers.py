"""Fixtures de test avec base temporaire isolée."""
import tempfile
from pathlib import Path
from unittest import TestCase
from taskboard.config import Settings
from taskboard.database import Database
from taskboard.service import TaskService

class DatabaseTestCase(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Database(str(Path(self.tmp.name) / "test.sqlite"))
        self.db.initialize()
        self.clock = lambda: "2026-01-01T10:00:00+00:00"
        self.service = TaskService(self.db, self.clock)
        self.settings = Settings(self.db.path)

    def sample(self, actor="alice", **kwargs):
        return self.service.create({"title": "Écrire les tests", **kwargs}, actor)
