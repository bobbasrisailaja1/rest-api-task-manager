# REST API Task Manager

A small REST API for managing tasks, built with only the Python standard library — a portfolio/practice project to demonstrate web/API fundamentals without hiding them behind a framework.

## Topics Covered
- REST concepts: resources (`/tasks`, `/tasks/<id>`), stateless requests
- HTTP methods mapped to CRUD: `POST` create, `GET` read, `PUT` update, `DELETE` delete
- JSON request/response bodies
- Input validation with clear error messages
- Correct HTTP status codes: `200` OK, `201` Created, `400` Bad Request, `404` Not Found
- Separating business logic (`TaskStore`) from the HTTP layer so logic is unit-testable
- Testing an HTTP API end-to-end with real requests

## Tech Stack
- Python 3 standard library only (`http.server`, `json`, `urllib` in tests)
- No Flask/Django, no pip installs — run it anywhere Python runs

## Project Structure
```
app.py        # TaskStore (logic + validation) and TaskHandler (HTTP routes)
test_app.py   # unit tests for TaskStore + one real-HTTP smoke test
```

## Endpoints
| Method | Path | Description | Success | Errors |
|---|---|---|---|---|
| GET | `/tasks` | List all tasks | 200 | — |
| POST | `/tasks` | Create a task `{"title": "..."}` | 201 | 400 invalid body |
| GET | `/tasks/<id>` | Get one task | 200 | 404 not found |
| PUT | `/tasks/<id>` | Update `title` and/or `done` | 200 | 400, 404 |
| DELETE | `/tasks/<id>` | Delete a task | 200 | 404 |

## How to Run
```bash
python3 app.py
# Task API running at http://127.0.0.1:8000  (Ctrl+C to stop)

curl -X POST http://127.0.0.1:8000/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title":"Learn REST"}'
curl http://127.0.0.1:8000/tasks
curl -X PUT http://127.0.0.1:8000/tasks/1 \
  -H 'Content-Type: application/json' \
  -d '{"done":true}'
curl -X DELETE http://127.0.0.1:8000/tasks/1

python3 -m unittest test_app -v
```

## Example Output
Real responses from running the server and the curl commands above:
```
{"id": 1, "title": "Learn REST", "done": false}
{"tasks": [{"id": 1, "title": "Learn REST", "done": false}]}
{"id": 1, "title": "Learn REST", "done": true}
{"error": "task 9999 not found"}
```
Tests: `Ran 4 tests ... OK` (including a live-server CRUD test)

## What I Learned / Interview Talking Points
- A framework like Flask mostly does what this file does explicitly: route matching, JSON parsing, and status codes — building it by hand taught me what happens underneath.
- Validation belongs at the boundary: empty titles, wrong types, and malformed JSON all return `400` with a message instead of crashing or storing bad data.
- `201` vs `200` and `400` vs `404` are communication with the client, not decoration; API consumers branch on these codes.
- Keeping `TaskStore` separate from HTTP made testing fast — most tests need no server at all.
- Honest limitation: storage is in-memory, so tasks reset on restart. The next step is a database (see my SQL project).

## Future Improvements
- Persist tasks in SQLite
- Add filtering (`GET /tasks?done=true`) and pagination
- Rebuild the same API in Flask/FastAPI and compare the code
