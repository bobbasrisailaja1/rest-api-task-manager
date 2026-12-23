"""A small REST API for managing tasks, using only the standard library.

No Flask/Django needed: Python's built-in http.server handles HTTP,
and the json module handles request/response bodies. The business
logic lives in TaskStore so it can be unit-tested without a server.

Run with:  python3 app.py            (serves on http://127.0.0.1:8000)
Then try:  curl http://127.0.0.1:8000/tasks
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse


class ValidationError(ValueError):
    """Raised when task data sent by the client is invalid."""


class TaskStore:
    """In-memory task storage with validation.

    A task is a dict: {"id": int, "title": str, "done": bool}.
    Data is lost when the program stops — a real app would use a
    database (see the sql-database-design project).
    """

    def __init__(self):
        self._tasks = {}
        self._next_id = 1

    def list_tasks(self):
        """Return all tasks, oldest first."""
        return [self._tasks[task_id] for task_id in sorted(self._tasks)]

    def get_task(self, task_id):
        """Return one task, or None if it does not exist."""
        return self._tasks.get(task_id)

    def create_task(self, data):
        """Validate input and create a task. Raises ValidationError."""
        title = self._validate_title(data)
        task = {"id": self._next_id, "title": title, "done": False}
        self._tasks[self._next_id] = task
        self._next_id += 1
        return task

    def update_task(self, task_id, data):
        """Update title and/or done. Return task, or None if missing."""
        task = self._tasks.get(task_id)
        if task is None:
            return None
        if not isinstance(data, dict):
            raise ValidationError("request body must be a JSON object")
        if "title" in data:
            task["title"] = self._validate_title(data)
        if "done" in data:
            if not isinstance(data["done"], bool):
                raise ValidationError("'done' must be true or false")
            task["done"] = data["done"]
        return task

    def delete_task(self, task_id):
        """Delete a task. Return True if it existed."""
        return self._tasks.pop(task_id, None) is not None

    @staticmethod
    def _validate_title(data):
        if not isinstance(data, dict):
            raise ValidationError("request body must be a JSON object")
        title = data.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ValidationError("'title' is required and must be non-empty text")
        if len(title.strip()) > 200:
            raise ValidationError("'title' must be 200 characters or fewer")
        return title.strip()


# One shared store for the running server.
STORE = TaskStore()


class TaskHandler(BaseHTTPRequestHandler):
    """Maps HTTP methods + paths to TaskStore operations.

    Routes:
        GET    /tasks        -> 200, list of tasks
        POST   /tasks        -> 201, created task   (400 if invalid)
        GET    /tasks/<id>   -> 200, one task       (404 if missing)
        PUT    /tasks/<id>   -> 200, updated task   (400/404)
        DELETE /tasks/<id>   -> 200, {"deleted": id} (404 if missing)
    """

    # --- helpers -----------------------------------------------------
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        if not raw:
            raise ValidationError("request body is empty; send JSON")
        try:
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ValidationError("request body is not valid JSON")

    def _task_id_from_path(self):
        """Return the integer id in /tasks/<id>, or None for /tasks."""
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        if parts == ["tasks"]:
            return None
        if len(parts) == 2 and parts[0] == "tasks" and parts[1].isdigit():
            return int(parts[1])
        return "invalid"

    def log_message(self, format, *args):
        # Keep the console quiet except for one short line per request.
        print(f"{self.command} {self.path}")

    # --- HTTP methods ------------------------------------------------
    def do_GET(self):
        task_id = self._task_id_from_path()
        if task_id is None:
            self._send_json(200, {"tasks": STORE.list_tasks()})
        elif task_id == "invalid":
            self._send_json(404, {"error": "route not found"})
        else:
            task = STORE.get_task(task_id)
            if task is None:
                self._send_json(404, {"error": f"task {task_id} not found"})
            else:
                self._send_json(200, task)

    def do_POST(self):
        if self._task_id_from_path() is not None:
            self._send_json(404, {"error": "route not found"})
            return
        try:
            task = STORE.create_task(self._read_json_body())
        except ValidationError as error:
            self._send_json(400, {"error": str(error)})
            return
        self._send_json(201, task)  # 201 = Created

    def do_PUT(self):
        task_id = self._task_id_from_path()
        if task_id is None or task_id == "invalid":
            self._send_json(404, {"error": "route not found"})
            return
        try:
            task = STORE.update_task(task_id, self._read_json_body())
        except ValidationError as error:
            self._send_json(400, {"error": str(error)})
            return
        if task is None:
            self._send_json(404, {"error": f"task {task_id} not found"})
        else:
            self._send_json(200, task)

    def do_DELETE(self):
        task_id = self._task_id_from_path()
        if task_id is None or task_id == "invalid":
            self._send_json(404, {"error": "route not found"})
            return
        if STORE.delete_task(task_id):
            self._send_json(200, {"deleted": task_id})
        else:
            self._send_json(404, {"error": f"task {task_id} not found"})


def run(host="127.0.0.1", port=8000):
    server = HTTPServer((host, port), TaskHandler)
    print(f"Task API running at http://{host}:{port}  (Ctrl+C to stop)")
    print(f"Try: curl http://{host}:{port}/tasks")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    run()
