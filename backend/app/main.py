from fastapi import FastAPI, Request, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.api.v1.router import api_router
from app.db.base import Base, engine, get_db
from app.core.config import settings

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ProjectHub API",
    description="""
## Mini Project Management System

A full-featured project & task management API with JWT auth, RBAC, and pagination.

### Roles
- **admin**: Full access to all resources
- **developer**: Can create projects/tasks; limited delete/update to own resources

### Auth Flow
1. Create admin via `POST /api/v1/users/` (requires existing admin — seed one via `/seed`)
2. `POST /api/v1/auth/login` → get JWT
3. Pass token as `Authorization: Bearer <token>` header
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global error handlers
@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": "Database constraint violation. Possible duplicate entry."},
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    if settings.DEBUG:
        raise exc
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


# Routes
app.include_router(api_router)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "app": "ProjectHub API", "version": "1.0.0", "docs": "/docs"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}


# Dev-only seed endpoint
@app.post("/seed", tags=["Dev"], summary="Seed admin user (dev only)")
def seed_admin(db=Depends(get_db)):
    if not settings.DEBUG:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Only available in dev mode")

    from app.models.models import User, UserRole
    from app.core.security import get_password_hash

    existing = db.query(User).filter(User.email == "admin@projecthub.dev").first()
    if existing:
        return {"detail": "Admin already exists", "email": "admin@projecthub.dev", "password": "admin123"}

    admin = User(
        name="Admin",
        email="admin@projecthub.dev",
        hashed_password=get_password_hash("admin123"),
        role=UserRole.admin,
    )
    db.add(admin)
    db.commit()
    return {"detail": "Admin seeded", "email": "admin@projecthub.dev", "password": "admin123"}
