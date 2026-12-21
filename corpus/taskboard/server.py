"""Serveur HTTP local, sans dépendance de framework."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from .config import Settings
from .database import Database
from .routes import dispatch
from .service import TaskService

def make_handler(service, settings):
    class Handler(BaseHTTPRequestHandler):
        def handle_request(self):
            try:
                size = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self.send_error(400)
                return
            if size < 0 or size > settings.max_body_bytes:
                self.send_error(413)
                return
            body = self.rfile.read(size) if size else b""
            code, payload = dispatch(
                self.command, self.path, self.headers, body, service, settings,
            )
            response = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else b""
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            if response:
                self.wfile.write(response)

        do_GET = handle_request
        do_POST = handle_request
        do_PATCH = handle_request
        do_DELETE = handle_request
    return Handler

def main():
    settings = Settings.from_env()
    db = Database(settings.db_path)
    db.initialize()
    server = ThreadingHTTPServer(
        (settings.host, settings.port), make_handler(TaskService(db), settings)
    )
    print(f"Taskboard: http://{settings.host}:{settings.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
