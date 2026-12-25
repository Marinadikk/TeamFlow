# TeamFlow Backend

TeamFlow is a REST API for project and task management aimed at small IT teams. It provides user authentication, project membership, role-based permissions, task workflows, comments, and an audit trail for task changes.

The project was built as a backend-focused portfolio application to demonstrate layered architecture, relational database design, authentication, authorization, API validation, and automated testing with FastAPI and SQLAlchemy.

## Purpose

The goal was to implement a practical team productivity backend similar to a simplified Trello or Linear-style task tracker. The API supports the full lifecycle of a small team workflow:

- Users register and authenticate.
- Users create projects and invite teammates.
- Project members create and update tasks.
- Tasks move through statuses such as `todo`, `in_progress`, `review`, and `done`.
- Important task changes are recorded in a history table.
- Team members discuss tasks through comments.

## Technology Stack

| Area | Technology |
|---|---|
| Language | Python 3.12+ |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| Data validation | Pydantic / pydantic-settings |
| ORM | SQLAlchemy 2.x |
| Migrations | Alembic |
| Database | PostgreSQL 15 for runtime; SQLite for automated tests |
| Authentication | JWT access and refresh tokens |
| Password hashing | Argon2 |
| Testing | pytest, FastAPI TestClient, httpx |
| API documentation | Swagger UI, ReDoc, OpenAPI |
| Containers | Docker, Docker Compose |
| API collection | Postman |
| Diagrams | Mermaid |

## Main Backend Features

- User registration, login, refresh-token exchange, logout, profile updates, password changes, and account deletion.
- Project creation, listing, updating, and deletion.
- Project membership management with owner, admin, and member roles.
- Task creation, retrieval, updates, deletion, assignment, filtering, sorting, and pagination.
- Task statuses and priorities with due-date support.
- Automatic task history entries for tracked field changes.
- Task comments with owner and moderator permissions.
- Consistent JSON error responses with stable error codes.
- Interactive API documentation through Swagger UI and ReDoc.
- Docker-based local development with PostgreSQL.
- Alembic migration support for schema management.

## Architecture and Database Design

The backend uses a layered architecture to separate HTTP handling, business logic, persistence, and validation:

```text
Routers -> Services -> Repositories -> SQLAlchemy Models -> Database
```

- **Routers** define HTTP endpoints and return Pydantic response models.
- **Services** contain business rules and coordinate authorization checks.
- **Repositories** encapsulate database queries and persistence operations.
- **Models** define the relational schema through SQLAlchemy.
- **Schemas** validate request payloads and shape API responses.

The database contains seven main tables:

- `users`
- `projects`
- `project_members`
- `tasks`
- `comments`
- `task_history`
- `refresh_tokens`

Projects connect users through `project_members`, tasks belong to projects, comments and history entries belong to tasks, and refresh tokens belong to users. Foreign keys and indexes are used for common lookup paths such as project membership, task status, assignee, due date, and creation time.

## Authentication and Authorization

Authentication uses JWT Bearer tokens:

- Access tokens are short-lived and used for protected API requests.
- Refresh tokens are longer-lived and can be exchanged for new access tokens.
- Refresh tokens are stored in the database as SHA-256 hashes rather than plaintext.
- Logout revokes the stored refresh token so it cannot be reused.
- Tokens include a `jti` claim to make generated tokens distinct.

Authorization is handled by a dedicated permission service. It checks project membership and role before allowing operations:

- **Owner:** full project control, including deleting the project and changing member roles.
- **Admin:** can manage members and moderate comments, but cannot delete the project.
- **Member:** can view the project, create and update tasks, assign tasks, and participate in comments.

Passwords are hashed with Argon2 and are not returned by the API.

## Testing and CI

The automated test suite uses an in-memory SQLite database so it can run without PostgreSQL or Docker. A custom SQLAlchemy `GUID` type allows the same models to work with PostgreSQL UUID columns in production-like environments and SQLite `CHAR(32)` columns during tests.

The tests cover authentication, project membership and permissions, task operations, comments, filtering, sorting, pagination, and task history.

Current verification:

- `pytest tests/ -v`: **49 passed**
- CI workflow: `.github/workflows/tests.yml`
- CI runtime: Python 3.12 on Ubuntu
- CI database: in-memory SQLite, matching the existing test setup

## Key Technical Challenges

- Designed a cross-database UUID type so models could support both PostgreSQL UUIDs and SQLite test storage without duplicating the schema.
- Implemented refresh-token hashing and revocation instead of storing reusable bearer tokens directly.
- Centralized authorization in a service layer so routers stayed focused on HTTP concerns.
- Added task history tracking for selected field changes while keeping history logic separate from repositories.
- Built task list endpoints with combined filters, sorting, pagination limits, and search.
- Kept automated tests independent from external services by using FastAPI dependency overrides and in-memory SQLite.

## Current Limitations

This is a portfolio/backend project rather than a production deployment. Known limitations include:

- No rate limiting or production CORS policy.
- No email notifications, password-reset emails, or file uploads.
- Automated tests use SQLite while the primary runtime target is PostgreSQL.
- The repository currently contains a single initial Alembic migration.
- Requirements are version-ranged rather than locked to exact versions.

## Repository Contents

- `app/` — FastAPI application code
- `tests/` — pytest suite
- `alembic/` — database migrations
- `docs/` — architecture and ER diagrams plus this description
- `postman/` — Postman collection
- `Dockerfile` and `docker-compose.yml` — containerized local setup
- `.github/workflows/tests.yml` — GitHub Actions test workflow
