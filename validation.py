"""Validation de la frontière HTTP et des payloads métier."""
from .errors import ValidationError
from .models import STATUSES, PRIORITIES

CREATE_FIELDS = {"title", "description", "priority"}
UPDATE_FIELDS = {"title", "description", "priority", "status"}

def text_field(value, name, maximum, required=False):
    if not isinstance(value, str):
        raise ValidationError(f"{name} doit être une chaîne")
    value = value.strip()
    if required and not value:
        raise ValidationError(f"{name} est obligatoire")
    if len(value) > maximum:
        raise ValidationError(f"{name} dépasse {maximum} caractères")
    return value

def assert_keys(data, allowed):
    if not isinstance(data, dict):
        raise ValidationError("Un objet JSON est attendu")
    unknown = set(data) - allowed
    if unknown:
        raise ValidationError("Champs inconnus: " + ", ".join(sorted(unknown)))

def priority(value):
    if value not in PRIORITIES:
        raise ValidationError("priority invalide")
    return value

def status(value):
    if value not in STATUSES:
        raise ValidationError("status invalide")
    return value

def create_payload(data):
    assert_keys(data, CREATE_FIELDS)
    return {
        "title": text_field(data.get("title", ""), "title", 120, True),
        "description": text_field(data.get("description", ""), "description", 1000),
        "priority": priority(data.get("priority", "normal")),
    }

def update_payload(data):
    assert_keys(data, UPDATE_FIELDS)
    if not data:
        raise ValidationError("Aucune modification")
    cleaned = {}
    if "title" in data:
        cleaned["title"] = text_field(data["title"], "title", 120, True)
    if "description" in data:
        cleaned["description"] = text_field(data["description"], "description", 1000)
    if "priority" in data:
        cleaned["priority"] = priority(data["priority"])
    if "status" in data:
        cleaned["status"] = status(data["status"])
    return cleaned
