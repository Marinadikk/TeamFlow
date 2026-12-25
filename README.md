# TeamFlow

A REST API for project and task management designed for small IT teams. Users can create projects, invite teammates, assign tasks, track progress, set deadlines, and communicate through task comments — similar to a simplified Trello.

---

## Features

- **JWT authentication** — access tokens (30 min) and refresh tokens (30 days) with revocation
- **Argon2 password hashing** — industry-standard memory-hard algorithm
- **Role-based access control** — three roles per project: Owner, Admin, Member
- **Project management** — create projects, invite members by email, change roles
- **Task management** — full CRUD with status, priority, due dates, and assignees
- **Automatic task history** — every field change is recorded with old/new values and author
- **Comment system** — per-task comments with owner editing and admin moderation
- **Advanced task filtering** — filter by status, priority, assignee, due-date range, and free-text search across title and description
- **Sorting and pagination** — sort by any of five fields; page size 1–100
- **Centralized error handling** — consistent `{"detail": "...", "code": "..."}` responses
- **OpenAPI documentation** — interactive Swagger UI and ReDoc

---

## Technology Stack

| Component | Library | Version |
|---|---|---|
| Web framework | FastAPI | 0.168.1 |
| ASGI server | Uvicorn | 0.58.0 |
| ORM | SQLAlchemy | 2.1.10 |
| Migrations | Alembic | 1.20.1 |
| Data validation | Pydantic | 2.14.4 |
| Settings | pydantic-settings | 2.x |
| Database driver | psycopg2-binary | 2.9.13 |
| JWT tokens | PyJWT | 2.15.1 |
| Password hashing | argon2-cffi | 25.1.0 |
| Email validation | email-validator | 2.4.0 |
| Test client | httpx | 0.29.0 |
| Test runner | pytest | 9.2.0 |
| Database | PostgreSQL | 15 |
| Runtime | Python | 3.12+ |

---

## Architecture

TeamFlow uses a layered architecture with strict separation of concerns:

```
HTTP Client
    │
    ▼
FastAPI (Exception Handlers, OpenAPI, HTTPBearer auth)
    │
    ▼
Routers  (/api/auth, /api/users, /api/projects, /api/tasks, /api/comments)
    │   carry validated Pydantic models; authenticate via get_current_user()
    ▼
Services  (AuthService, UserService, ProjectService, TaskService, CommentService)
    │   contain all business logic; delegate authorization to PermissionService
    ▼
Repositories  (one per model; pure database operations)
    │
    ▼
SQLAlchemy Models → PostgreSQL
```

No business logic lives in routers. No database calls live in services. The `PermissionService` is the single source of truth for all role and ownership checks.

See [`docs/architecture.mmd`](docs/architecture.mmd) for the full diagram.

---

## Database Schema

Seven tables connected by foreign keys:

| Table | Purpose |
|---|---|
| `users` | User accounts and credentials |
| `projects` | Projects owned by users |
| `project_members` | Membership and roles (unique per project+user) |
| `tasks` | Tasks belonging to projects |
| `comments` | Per-task comments |
| `task_history` | Automatic audit log of task field changes |
| `refresh_tokens` | Stored as SHA-256 hashes; revocable |

**Roles** (`project_members.role`): `owner` · `admin` · `member`  
**Task statuses**: `todo` · `in_progress` · `review` · `done`  
**Task priorities**: `low` · `medium` · `high` · `critical`

See [`docs/database-erd.mmd`](docs/database-erd.mmd) for the ER diagram.

---

## Authentication and Authorization

Authentication uses **JWT Bearer tokens**:

1. `POST /api/auth/register` or `POST /api/auth/login` returns `access_token` + `refresh_token`.
2. All protected endpoints require `Authorization: Bearer <access_token>`.
3. Access tokens expire in 30 minutes; refresh tokens in 30 days.
4. Each refresh token is stored as a SHA-256 hash in `refresh_tokens`. Calling `/api/auth/logout` revokes it; revoked tokens cannot be reused.
5. Each JWT contains a random `jti` nonce so successive tokens for the same user are always distinct.

Authorization is enforced by `PermissionService`, which looks up the caller's role in `project_members` for every operation. Users who are not project members receive 403.

---

## API Endpoints

All endpoints are under the `/api` prefix.

### Authentication
| Method | Path | Description |
|---|---|---|
| POST | `/api/auth/register` | Register; returns tokens |
| POST | `/api/auth/login` | Login; returns tokens |
| POST | `/api/auth/refresh` | Exchange refresh token for new access token |
| POST | `/api/auth/logout` | Revoke refresh token |

### Users
| Method | Path | Description |
|---|---|---|
| GET | `/api/users/me` | Get current user profile |
| PATCH | `/api/users/me` | Update username, email, or avatar_url |
| PATCH | `/api/users/me/password` | Change password |
| DELETE | `/api/users/me` | Delete account |

### Projects
| Method | Path | Description |
|---|---|---|
| POST | `/api/projects` | Create project |
| GET | `/api/projects` | List user's projects |
| GET | `/api/projects/{project_id}` | Get project |
| PATCH | `/api/projects/{project_id}` | Update project (admin/owner) |
| DELETE | `/api/projects/{project_id}` | Delete project (owner) |

### Project Members
| Method | Path | Description |
|---|---|---|
| POST | `/api/projects/{project_id}/members` | Add member by email (admin/owner) |
| GET | `/api/projects/{project_id}/members` | List members |
| PATCH | `/api/projects/{project_id}/members/{user_id}` | Change role (owner) |
| DELETE | `/api/projects/{project_id}/members/{user_id}` | Remove member (admin/owner; owners blocked) |

### Tasks
| Method | Path | Description |
|---|---|---|
| POST | `/api/projects/{project_id}/tasks` | Create task |
| GET | `/api/projects/{project_id}/tasks` | List tasks (with filters) |
| GET | `/api/tasks/{task_id}` | Get task |
| PATCH | `/api/tasks/{task_id}` | Update task (history auto-recorded) |
| DELETE | `/api/tasks/{task_id}` | Delete task (admin/owner) |
| GET | `/api/tasks/{task_id}/history` | Get change history |

### Comments
| Method | Path | Description |
|---|---|---|
| POST | `/api/tasks/{task_id}/comments` | Add comment |
| GET | `/api/tasks/{task_id}/comments` | List comments |
| PATCH | `/api/comments/{comment_id}` | Edit comment (own or admin/owner) |
| DELETE | `/api/comments/{comment_id}` | Delete comment (own or admin/owner) |

---

## Project Structure

```
teamflow/
├── app/
│   ├── core/
│   │   ├── config.py          # Settings (pydantic-settings, .env)
│   │   ├── dependencies.py    # get_current_user FastAPI dependency
│   │   ├── exceptions.py      # AppException hierarchy
│   │   └── security.py        # Argon2 hashing, JWT create/decode
│   ├── database/
│   │   └── session.py         # Engine, SessionLocal, get_db()
│   ├── models/
│   │   ├── _types.py          # Cross-dialect GUID type (PG + SQLite)
│   │   ├── user.py
│   │   ├── project.py
│   │   ├── project_member.py
│   │   ├── task.py
│   │   ├── comment.py
│   │   ├── task_history.py
│   │   └── refresh_token.py
│   ├── schemas/
│   │   ├── user.py
│   │   ├── project.py
│   │   ├── task.py            # Includes TaskListResponse for pagination
│   │   └── comment.py
│   ├── repositories/          # Database access; one file per model
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   ├── project_service.py
│   │   ├── task_service.py
│   │   ├── comment_service.py
│   │   └── permission_service.py
│   ├── routers/
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── projects.py
│   │   ├── tasks.py
│   │   └── comments.py
│   └── main.py                # App factory, exception handlers, router mounting
├── alembic/
│   ├── env.py                 # Reads DATABASE_URL from env; imports all models
│   └── versions/
│       └── 001_initial_migration.py
├── tests/
│   ├── conftest.py            # SQLite in-memory fixtures
│   ├── test_auth.py           # 12 tests
│   ├── test_projects.py       # 14 tests
│   └── test_tasks.py          # 23 tests
├── docs/
│   ├── database-erd.mmd       # ER diagram (Mermaid)
│   └── architecture.mmd       # Architecture diagram (Mermaid)
├── postman/
│   └── TeamFlow.postman_collection.json
├── .env.example
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## Prerequisites

- **Docker + Docker Compose** (recommended) — no other dependencies needed
- **Or:** Python 3.12+, PostgreSQL 15, pip

---

## Environment Variables

Copy `.env.example` to `.env` and edit before first run:

```bash
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg2://teamflow:your-db-password@localhost:5432/teamflow` | Full SQLAlchemy connection string |
| `POSTGRES_USER` | `teamflow` | PostgreSQL user for Docker Compose |
| `POSTGRES_PASSWORD` | `your-db-password` | **Set a real password before running Docker Compose** |
| `POSTGRES_DB` | `teamflow` | PostgreSQL database name for Docker Compose |
| `JWT_SECRET_KEY` | `your-secret-key-change-this-in-production` | **Change this in production** |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `30` | Refresh token lifetime |
| `ENVIRONMENT` | `development` | Environment label |
| `API_PREFIX` | `/api` | URL prefix for all API routes |

> **Security note:** `JWT_SECRET_KEY` must be a long random string in any non-local environment. Generate one with `python -c "import secrets; print(secrets.token_hex(32))"`.

---

## Docker Setup (Recommended)

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/teamflow.git
cd teamflow

# 2. Create the environment file
cp .env.example .env
# Edit .env and set POSTGRES_PASSWORD and JWT_SECRET_KEY

# 3. Start the application and database
docker compose up -d

# 4. Check the logs (migrations run automatically on startup)
docker compose logs -f app

# 5. Verify the API is running
curl http://localhost:8000/health
# → {"status":"healthy","environment":"development"}
```

Stop the application:

```bash
docker compose down          # stop containers, keep database volume
docker compose down -v       # stop containers and delete database volume
```

---

## Local Development Setup

```bash
# 1. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create and configure .env
cp .env.example .env
# Set DATABASE_URL to point at your local PostgreSQL instance
# Example: DATABASE_URL=postgresql+psycopg2://postgres:your-db-password@localhost:5432/teamflow

# 4. Apply migrations
alembic upgrade head

# 5. Start the development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Database Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Roll back the last migration
alembic downgrade -1

# Roll back all migrations
alembic downgrade base

# Generate a new migration from model changes
alembic revision --autogenerate -m "describe your change"

# Show current migration status
alembic current

# Show migration history
alembic history --verbose
```

---

## Running Tests

Tests use an in-memory SQLite database — no PostgreSQL or Docker required.

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run a single file
pytest tests/test_auth.py -v

# Run a single test
pytest tests/test_auth.py::test_register_success -v
```

Expected result: **49 passed**.

---

## API Documentation

After starting the application:

| URL | Interface |
|---|---|
| `http://localhost:8000/docs` | Swagger UI — interactive testing |
| `http://localhost:8000/redoc` | ReDoc — readable reference |
| `http://localhost:8000/openapi.json` | Raw OpenAPI 3.0 schema |

### Authenticating in Swagger UI

1. Call `POST /api/auth/register` or `POST /api/auth/login`.
2. Copy the `access_token` from the response.
3. Click the **Authorize 🔓** button (top right).
4. Enter `Bearer <your-access-token>` and click **Authorize**.
5. All protected endpoints will now include the token automatically.

---

## Example Workflow

The following sequence demonstrates the main features using curl. After starting the app:

```bash
BASE=http://localhost:8000/api

# 1. Register two users
curl -s -X POST $BASE/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","email":"alice@example.com","password":"password123"}' \
  | python3 -m json.tool

# Save alice's access token (copy from response)
ALICE_TOKEN="<alice_access_token>"

# 2. Register bob (no token needed)
curl -s -X POST $BASE/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"bob","email":"bob@example.com","password":"password123"}'

# 3. Create a project as alice
PROJECT=$(curl -s -X POST $BASE/projects \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Alpha","description":"Our first project"}')
PROJECT_ID=$(echo $PROJECT | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

# 4. Add bob to the project
curl -s -X POST $BASE/projects/$PROJECT_ID/members \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email":"bob@example.com","role":"member"}'

# 5. Create a task
TASK=$(curl -s -X POST $BASE/projects/$PROJECT_ID/tasks \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Build login page","status":"todo","priority":"high"}')
TASK_ID=$(echo $TASK | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

# 6. Update task status (history is recorded automatically)
curl -s -X PATCH $BASE/tasks/$TASK_ID \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"in_progress"}'

# 7. View task history
curl -s $BASE/tasks/$TASK_ID/history \
  -H "Authorization: Bearer $ALICE_TOKEN" | python3 -m json.tool

# 8. Add a comment
curl -s -X POST $BASE/tasks/$TASK_ID/comments \
  -H "Authorization: Bearer $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content":"Started work, estimated 2 days."}'

# 9. Filter tasks by status
curl -s "$BASE/projects/$PROJECT_ID/tasks?status=in_progress" \
  -H "Authorization: Bearer $ALICE_TOKEN" | python3 -m json.tool

# 10. Refresh access token
curl -s -X POST $BASE/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<alice_refresh_token>"}'
```

---

## Role-Based Access Control Reference

| Action | Owner | Admin | Member |
|---|---|---|---|
| View project | ✓ | ✓ | ✓ |
| Update project | ✓ | ✓ | ✗ |
| Delete project | ✓ | ✗ | ✗ |
| Add members | ✓ | ✓ | ✗ |
| Remove members | ✓ | ✓† | ✗ |
| Change member roles | ✓ | ✗ | ✗ |
| Create task | ✓ | ✓ | ✓ |
| Update task | ✓ | ✓ | ✓ |
| Delete task | ✓ | ✓ | ✗ |
| Assign task | ✓ | ✓ | ✓‡ |
| Add comment | ✓ | ✓ | ✓ |
| Edit own comment | ✓ | ✓ | ✓ |
| Delete/edit any comment | ✓ | ✓ | ✗ |

† Admins cannot remove owners.  
‡ Members can assign tasks (including to themselves), but only to project members.

> Owners cannot be removed via the member-removal endpoint. The only way to remove an owner is to change their role first (which requires another owner).

---

## Diagrams

Diagrams are stored as [Mermaid](https://mermaid.js.org) source files in the `docs/` directory.

**To view them:**

1. **GitHub** — renders `.mmd` files automatically in the file browser.
2. **VS Code** — install the [Mermaid Preview](https://marketplace.visualstudio.com/items?itemName=bierner.markdown-mermaid) extension, then open and preview the file.
3. **Online** — paste the contents of either `.mmd` file into [mermaid.live](https://mermaid.live).
4. **CLI** — install `@mermaid-js/mermaid-cli` and run:
   ```bash
   mmdc -i docs/database-erd.mmd  -o docs/database-erd.svg
   mmdc -i docs/architecture.mmd  -o docs/architecture.svg
   ```

---

## Postman Collection

The collection is at `postman/TeamFlow.postman_collection.json`.

**Import:**
1. Open Postman → **Import** → select the file, or drag it into the window.
2. The collection variable `base_url` defaults to `http://localhost:8000`. Change it if your server is running elsewhere.
3. Run **Register** (Authentication folder) first — it saves `access_token` and `refresh_token` automatically.
4. Run **Create Project** — it saves `project_id`.
5. Continue with the other folders in order.

All protected requests use the collection-level Bearer token (variable `{{access_token}}`), so you do not need to copy tokens manually after the first login.

---

## Current Limitations

- **No rate limiting** — the 429 response code is handled but nothing triggers it. A production deployment should add middleware such as `slowapi`.
- **No CORS configuration** — all origins are allowed by default. Configure `CORSMiddleware` before exposing the API publicly.
- **No email sending** — `avatar_url` is stored as a plain string; no file-upload endpoint exists. Password-reset flows are not implemented.
- **SQLite only in tests** — the test suite uses an in-memory SQLite database for portability. The application itself targets PostgreSQL 15.
- **Single migration file** — the initial migration creates the full schema. For schema changes after the first deployment, generate new Alembic revisions.

---

## Publishing to GitHub

```bash
# Initialise git (if not already done)
git init
git add .
git commit -m "Initial implementation of TeamFlow backend"

# Create the repository on GitHub (via web UI or gh CLI)
gh repo create teamflow --public

# Push
git remote add origin https://github.com/<your-username>/teamflow.git
git push -u origin main
```

Confirm that `.gitignore` excludes `.env` (it does — it is listed there). Never commit real secrets.

---

## Health Check

```bash
curl http://localhost:8000/health
# → {"status":"healthy","environment":"development"}
```
