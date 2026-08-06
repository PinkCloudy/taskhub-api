# TaskHub API

Task management REST API built with FastAPI, SQLAlchemy async, PostgreSQL,
Redis, JWT authentication and role-based access control.

## Requirements

- Python 3.11+
- PostgreSQL 16 (local setup)
- Redis 7 (optional locally; the API falls back to PostgreSQL)
- Docker Desktop (Docker setup)

## Features

- [x] User registration
- [x] JWT access and refresh tokens
- [x] Refresh token revocation
- [x] User profile management
- [x] Workspace CRUD
- [x] Workspace member management
- [x] OWNER / EDITOR / VIEWER RBAC
- [x] Project CRUD and archive
- [x] Task CRUD
- [x] Task assignment
- [x] Task status, priority and due date
- [x] Label CRUD and task labels
- [x] Task comments
- [x] Filtering and pagination
- [x] Redis caching and cache invalidation
- [x] Background assignment notification
- [x] Swagger / ReDoc
- [x] Docker Compose
- [x] Ruff and Mypy quality checks

## Architecture

TaskHub follows a layered architecture:

```text
HTTP Request
    ↓
FastAPI Endpoint / Router
    ↓
Pydantic Schema
    ↓
Service
    ↓
Repository
    ↓
SQLAlchemy
    ↓
PostgreSQL
## Local setup

Create and activate a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

Copy `.env.example` to `.env`, then replace all empty values. Never commit
`.env`.

```powershell
Copy-Item .env.example .env
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

Open Swagger at <http://127.0.0.1:8000/docs> or ReDoc at
<http://127.0.0.1:8000/redoc>.

## Docker setup

Create `.env` from `.env.example` and set at least `POSTGRES_PASSWORD` and a
long random `JWT_SECRET_KEY`, then run:

```powershell
docker compose up --build
```

The stack starts the API, PostgreSQL 16 and Redis 7. Alembic migrations run
automatically before the API starts.

## Main endpoints

- `/api/v1/auth`: register, login, refresh and logout
- `/api/v1/users/me`: profile and password management
- `/api/v1/workspaces`: workspace and member management
- `/api/v1/workspaces/{workspace_id}/projects`: project management
- `/api/v1/projects/{project_id}/tasks`: task creation, filtering and pagination
- `/api/v1/projects/{project_id}/labels`: project labels
- `/api/v1/tasks/{task_id}/comments`: task comments

Task filters support `status`, `priority`, `assignee_id`, `page` and `limit`.
Task-list responses are cached in Redis and invalidated after task changes.

## RBAC

- `ADMIN`: access to all resources
- `OWNER`: full access inside the owned workspace
- `EDITOR`: read and mutate projects, tasks and labels
- `VIEWER`: read resources and add comments

Comment authors, owners, editors and admins can remove comments.

## Quality checks

```powershell
python -m ruff format --check .
python -m ruff check .
python -m mypy app
python -m pytest -v
```

## Security

- Secrets are loaded from environment variables.
- `.env`, private keys and certificates are ignored by Git.
- Only `.env.example` with empty placeholders is public.
## Continuous Integration

GitHub Actions automatically validates every pull request with:

- PostgreSQL 16
- Redis 7
- Alembic migrations
- Ruff formatting
- Ruff linting
- Mypy strict type checking
- Pytest integration tests