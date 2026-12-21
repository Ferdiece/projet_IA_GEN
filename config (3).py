"""Configuration locale, indépendante du code métier."""
from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Settings:
    db_path: str
    host: str = "127.0.0.1"
    port: int = 8090
    max_page_size: int = 50
    max_body_bytes: int = 16384

    @classmethod
    def from_env(cls):
        return cls(
            db_path=os.getenv("TASKBOARD_DB", "taskboard.sqlite3"),
            host=os.getenv("TASKBOARD_HOST", "127.0.0.1"),
            port=int(os.getenv("TASKBOARD_PORT", "8090")),
        )

    def page_size(self, raw):
        if raw is None:
            return 20
        try:
            value = int(raw)
        except (ValueError, TypeError):
            raise ValueError("limit doit être un entier") from None
        if not 1 <= value <= self.max_page_size:
            raise ValueError("limit doit être compris entre 1 et 50")
        return value
