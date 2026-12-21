import json
from .helpers import DatabaseTestCase
from taskboard.routes import dispatch

class RouteTests(DatabaseTestCase):
    def send(self, method, path, payload=None, actor="alice"):
        headers = {"X-User": actor} if actor else {}
        body = json.dumps(payload).encode() if payload is not None else b""
        return dispatch(method, path, headers, body, self.service, self.settings)

    def test_create_http(self):
        code, result = self.send("POST", "/tasks", {"title": "API"})
        self.assertEqual(code, 201)
        self.assertEqual(result["title"], "API")
        self.assertEqual(result["owner"], "alice")

    def test_invalid_title_http(self):
        code, result = self.send("POST", "/tasks", {"title": ""})
        self.assertEqual(code, 422)
        self.assertEqual(result["error"], "validation_error")

    def test_health_public(self):
        self.assertEqual(self.send("GET", "/health", actor=None), (200, {"ok": True}))

    def test_auth_required(self):
        code, _ = self.send("GET", "/tasks", actor=None)
        self.assertEqual(code, 401)

    def test_missing_task(self):
        code, _ = self.send("GET", "/tasks/999")
        self.assertEqual(code, 404)

    def test_delete_http(self):
        task = self.sample()
        self.assertEqual(self.send("DELETE", f"/tasks/{task.id}"), (204, None))

    def test_limit_max(self):
        code, _ = self.send("GET", "/tasks?limit=51")
        self.assertEqual(code, 422)

    def test_invalid_status(self):
        code, _ = self.send("GET", "/tasks?status=unknown")
        self.assertEqual(code, 422)

    def test_stats(self):
        task = self.sample()
        self.service.update(task.id, {"status": "done"}, "alice")
        self.sample()
        code, result = self.send("GET", "/stats")
        self.assertEqual(code, 200)
        self.assertEqual(result["total"], 2)
        self.assertEqual(result["completion_rate"], 0.5)

    def test_patch_partial(self):
        task = self.sample(priority="high")
        code, result = self.send("PATCH", f"/tasks/{task.id}", {"title": "Nouveau"})
        self.assertEqual(code, 200)
        self.assertEqual(result["title"], "Nouveau")
        self.assertEqual(result["priority"], "high")

    def test_patch_conflict(self):
        task = self.sample()
        self.send("PATCH", f"/tasks/{task.id}", {"status": "done"})
        code, result = self.send("PATCH", f"/tasks/{task.id}", {"status": "doing"})
        self.assertEqual(code, 409)
        self.assertEqual(result["error"], "conflict")

    def test_owner_isolation_http(self):
        task = self.sample()
        code, _ = self.send("GET", f"/tasks/{task.id}", actor="bob")
        self.assertEqual(code, 404)
        code, result = self.send("GET", "/tasks", actor="bob")
        self.assertEqual(code, 200)
        self.assertEqual(result["items"], [])

    def test_negative_offset(self):
        code, _ = self.send("GET", "/tasks?offset=-1")
        self.assertEqual(code, 422)

    def test_list_defaults(self):
        for i in range(22):
            self.sample(title=f"Tâche {i}")
        code, result = self.send("GET", "/tasks")
        self.assertEqual(code, 200)
        self.assertEqual(len(result["items"]), 20)
        self.assertEqual(result["items"][0]["title"], "Tâche 21")

    def test_history_after_delete(self):
        task = self.sample()
        self.send("DELETE", f"/tasks/{task.id}")
        code, result = self.send("GET", f"/tasks/{task.id}/history")
        self.assertEqual(code, 200)
        self.assertEqual([x["action"] for x in result["events"]], ["created", "deleted"])

    def test_invalid_json(self):
        code, result = dispatch(
            "POST", "/tasks", {"X-User": "alice"}, b"{invalid",
            self.service, self.settings,
        )
        self.assertEqual(code, 422)
        self.assertEqual(result["error"], "validation_error")

    def test_invalid_actor(self):
        code, _ = self.send("GET", "/stats", actor="invalid user")
        self.assertEqual(code, 401)

    def test_unknown_route(self):
        code, _ = self.send("GET", "/missing")
        self.assertEqual(code, 404)

    def test_empty_stats(self):
        code, result = self.send("GET", "/stats")
        self.assertEqual(code, 200)
        self.assertEqual(result, {
            "todo": 0, "doing": 0, "done": 0,
            "total": 0, "completion_rate": 0.0,
        })
