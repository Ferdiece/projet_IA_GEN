"""Entités manipulées en Python."""
from dataclasses import dataclass, asdict

STATUSES = ("todo", "doing", "done")
PRIORITIES = ("low", "normal", "high")

@dataclass(frozen=True)
class Task:
    id: int
    title: str
    description: str
    status: str
    priority: str
    owner: str
    created_at: str
    updated_at: str

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_row(cls, row):
        return cls(**dict(row))

@dataclass(frozen=True)
class Event:
    task_id: int
    action: str
    actor: str
    created_at: str

    def to_dict(self):
        return asdict(self)
