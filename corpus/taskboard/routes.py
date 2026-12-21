"""Adaptateur HTTP : parsing, routage et réponses."""
import json
import re
from urllib.parse import urlsplit, parse_qs
from .auth import get_actor
from .errors import AppError, NotFound, ValidationError
from .validation import status
from .stats import task_summary

TASK_PATH = re.compile(r"^/tasks/(\d+)$")
HISTORY_PATH = re.compile(r"^/tasks/(\d+)/history$")

def parse_body(body, maximum):
    if len(body) > maximum:
        raise ValidationError("Corps trop volumineux")
    try:
        return json.loads(body)
    except (ValueError, UnicodeDecodeError):
        raise ValidationError("JSON invalide") from None

def nonnegative(raw):
    try:
        value = int(raw)
    except (ValueError, TypeError):
        raise ValidationError("offset invalide") from None
    if value < 0:
        raise ValidationError("offset invalide")
    return value

def dispatch(method, target, headers, body, service, settings):
    try:
        return _dispatch(method, target, headers, body, service, settings)
    except AppError as error:
        return error.status, error.payload()
    except ValueError as error:
        return 422, {"error": "validation_error", "message": str(error)}

def _dispatch(method, target, headers, body, service, settings):
    parsed = urlsplit(target)
    path = parsed.path
    query = parse_qs(parsed.query)
    if method == "GET" and path == "/health":
        return 200, {"ok": True}
    actor = get_actor(headers)
    if path == "/tasks":
        if method == "POST":
            data = parse_body(body, settings.max_body_bytes)
            return 201, service.create(data, actor).to_dict()
        if method == "GET":
            selected = query.get("status", [None])[0]
            if selected is not None:
                selected = status(selected)
            limit = settings.page_size(query.get("limit", [None])[0])
            offset = nonnegative(query.get("offset", ["0"])[0])
            return 200, {"items": [t.to_dict() for t in
                service.list(actor, selected, limit, offset)]}
    if path == "/stats" and method == "GET":
        return 200, task_summary(service.database, actor)
    history = HISTORY_PATH.fullmatch(path)
    if history and method == "GET":
        return 200, {"events": [event.to_dict() for event in
            service.history(int(history[1]), actor)]}
    match = TASK_PATH.fullmatch(path)
    if match:
        ident = int(match[1])
        if method == "GET":
            return 200, service.get(ident, actor).to_dict()
        if method == "PATCH":
            data = parse_body(body, settings.max_body_bytes)
            return 200, service.update(ident, data, actor).to_dict()
        if method == "DELETE":
            service.delete(ident, actor)
            return 204, None
    raise NotFound("Route introuvable")
