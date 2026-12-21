"""Identité de démonstration, sans prétention d'authentification réelle."""
import re
from .errors import Unauthorized

ACTOR_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")

def get_actor(headers):
    actor = headers.get("X-User", "").strip()
    if not ACTOR_PATTERN.fullmatch(actor):
        raise Unauthorized("En-tête X-User absent ou invalide")
    return actor
