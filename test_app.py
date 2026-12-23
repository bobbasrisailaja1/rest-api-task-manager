"""Tests for the task manager.

Most tests exercise TaskStore directly (fast, no server needed).
One smoke test starts the real HTTP server on a free port and makes
real requests, to prove the HTTP layer works end to end.

Run with:  python3 -m unittest test_app -v
"""

import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer

import app
from app import TaskHandler, TaskStore, ValidationError


class TestTaskStore(unittest.TestCase):
    def setUp(self):
        self.store = TaskStore()

    def test_create_and_list(self):
        task = self.store.create_task({"title": "  Learn REST  "})
        self.assertEqual(task, {"id": 1, "title": "Learn REST", "done": False})
        self.store.create_task({"title": "Write tests"})
        self.assertEqual(len(self.store.list_tasks()), 2)

    def test_create_validation(self):
        for bad in [{}, {"title": ""}, {"title": "   "}, {"title": 42}, "text"]:
            with self.assertRaises(ValidationError):
                self.store.create_task(bad)

    def test_get_update_delete(self):
        task = self.store.create_task({"title": "Old title"})
        self.assertEqual(self.store.get_task(task["id"])["title"], "Old title")
        updated = self.store.update_task(task["id"], {"done": True})
        self.assertTrue(updated["done"])
        with self.assertRaises(ValidationError):
            self.store.update_task(task["id"], {"done": "yes"})
        self.assertIsNone(self.store.update_task(999, {"done": True}))
        self.assertTrue(self.store.delete_task(task["id"]))
        self.assertFalse(self.store.delete_task(task["id"]))
        self.assertIsNone(self.store.get_task(task["id"]))


class TestHttpServer(unittest.TestCase):
    """Smoke test against the real server (port 0 = pick a free port)."""

    @classmethod
    def setUpClass(cls):
        app.STORE = TaskStore()  # fresh data for this test class
        cls.server = HTTPServer(("127.0.0.1", 0), TaskHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _request(self, method, path, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def test_crud_over_http(self):
        status, body = self._request("POST", "/tasks", {"title": "Ship portfolio"})
        self.assertEqual(status, 201)
        task_id = body["id"]

        status, body = self._request("GET", "/tasks")
        self.assertEqual(status, 200)
        self.assertEqual(len(body["tasks"]), 1)

        status, body = self._request("PUT", f"/tasks/{task_id}", {"done": True})
        self.assertEqual(status, 200)
        self.assertTrue(body["done"])

        status, _ = self._request("POST", "/tasks", {"title": ""})
        self.assertEqual(status, 400)  # validation error

        status, _ = self._request("GET", "/tasks/9999")
        self.assertEqual(status, 404)  # not found

        status, body = self._request("DELETE", f"/tasks/{task_id}")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"deleted": task_id})


if __name__ == "__main__":
    unittest.main()
