"""Statistiques privées de l'utilisateur."""
from .models import STATUSES
from .repository import TaskRepository

def task_summary(database, actor):
    with database.transaction() as conn:
        counts = TaskRepository(conn).count_by_status(actor)
    result = {status: counts.get(status, 0) for status in STATUSES}
    total = sum(result.values())
    result["total"] = total
    result["completion_rate"] = round(result["done"] / total, 3) if total else 0.0
    return result
