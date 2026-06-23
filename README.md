# ProjectHub — Mini Project Management System

Full-stack project & task management with JWT auth, RBAC, and pagination.

---

## Architecture

```
projecthub/
├── backend/          # FastAPI Python API
│   ├── app/
│   │   ├── api/v1/
│   │   │   └── endpoints/   # Route handlers (auth, users, projects, tasks)
│   │   ├── core/            # Config, security (JWT), dependencies
│   │   ├── db/              # SQLAlchemy engine + session
│   │   ├── models/          # ORM models
│   │   ├── schemas/         # Pydantic v2 schemas
│   │   └── services/        # Business logic layer
│   └── tests/               # pytest integration tests
├── frontend/         # Next.js 15 App Router dashboard
└── docker-compose.yml
```

### Layered architecture

```
Request → Endpoint → Service → DB (SQLAlchemy ORM)
                 ↕
            Pydantic schemas (validate in / serialize out)
```

---

## ER Diagram

```
users
  id          PK
  name
  email       UNIQUE
  hashed_password
  role        ENUM(admin, developer)
  created_at
  updated_at

projects
  id          PK
  name
  description
  created_by  FK → users.id
  created_at
  updated_at

tasks
  id          PK
  title
  description
  status      ENUM(todo, in_progress, review, done)
  project_id  FK → projects.id  (CASCADE delete)
  assigned_to FK → users.id     (nullable)
  due_date    (nullable)
  created_at
  updated_at
```

---

## Setup

### Option A — Local (SQLite dev mode)

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# → http://localhost:8000
# → Swagger: http://localhost:8000/docs

# Seed admin user
curl -X POST http://localhost:8000/seed

# Frontend
cd ../frontend
npm install
npm run dev
# → http://localhost:3000
```

### Option B — Docker (PostgreSQL)

```bash
docker compose up --build
```

Services:
- Backend API: http://localhost:8000
- Frontend: http://localhost:3000
- Swagger docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- PostgreSQL: localhost:5432

---

## Environment Variables

### Backend (`.env`)

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./projecthub.db` | DB connection string |
| `SECRET_KEY` | — | JWT signing key (min 32 chars) |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token TTL |
| `DEBUG` | `true` | Enable debug mode + /seed endpoint |

### Frontend (`.env.local`)

| Variable | Default |
|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` |

---

## API Documentation

### Auth Flow

1. `POST /seed` — create default admin (dev mode)
2. `POST /api/v1/auth/login` → returns JWT
3. Set `Authorization: Bearer <token>` on all requests

### Roles & Access

| Action | Admin | Developer |
|---|---|---|
| Create user | ✅ | ❌ |
| List users | ✅ | ✅ |
| Create project | ✅ | ✅ |
| Update own project | ✅ | ✅ |
| Delete own project | ✅ | ✅ |
| Delete others' project | ✅ | ❌ |
| All task operations | ✅ | ✅ |

### Endpoints

#### Auth
| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/auth/login` | Login, returns JWT |

#### Users
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/users/` | admin | Create user |
| GET | `/api/v1/users/` | any | List users (paginated) |
| GET | `/api/v1/users/me` | any | Current user |
| GET | `/api/v1/users/{id}` | any | Get user |
| PATCH | `/api/v1/users/{id}` | admin | Update user |
| DELETE | `/api/v1/users/{id}` | admin | Delete user |

#### Projects
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/projects/` | any | Create project |
| GET | `/api/v1/projects/` | any | List projects (paginated) |
| GET | `/api/v1/projects/{id}` | any | Get project |
| PATCH | `/api/v1/projects/{id}` | creator/admin | Update project |
| DELETE | `/api/v1/projects/{id}` | creator/admin | Delete project (cascades tasks) |

#### Tasks
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/tasks/` | any | Create task |
| GET | `/api/v1/tasks/` | any | List tasks with filters |
| GET | `/api/v1/tasks/{id}` | any | Get task |
| PATCH | `/api/v1/tasks/{id}` | any | Update task |
| POST | `/api/v1/tasks/{id}/assign` | any | Assign to user |
| PATCH | `/api/v1/tasks/{id}/status` | any | Update status |
| DELETE | `/api/v1/tasks/{id}` | any | Delete task |

#### Task Filters (query params)
| Param | Type | Example |
|---|---|---|
| `project_id` | int | `?project_id=1` |
| `status` | string | `?status=in_progress` |
| `assigned_to` | int | `?assigned_to=2` |
| `page` | int | `?page=2` |
| `page_size` | int | `?page_size=10` |

#### Pagination Response
```json
{
  "total": 42,
  "page": 1,
  "page_size": 20,
  "pages": 3,
  "items": [...]
}
```

---

## Running Tests

```bash
cd backend
pytest tests/ -v
# 23 tests covering auth, users, projects, tasks, RBAC, filtering, pagination
```

---

## Bonus Features

- ✅ Docker + docker-compose
- ✅ Swagger/OpenAPI at `/docs`
- ✅ Role-based access control (admin vs developer)
- ✅ Unit tests (23 passing)
- ✅ Clean layered architecture
- ✅ Postman collection in `docs/`
