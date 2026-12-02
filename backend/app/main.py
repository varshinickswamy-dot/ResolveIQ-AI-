from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from .config import settings
from .routers import api
from .auth import auth_router
from .verification import verification_router
from .database import database_url, engine, SessionLocal
from .models import User, AuditEvent
from .security import hash_password
from sqlalchemy import select

app = FastAPI(title=settings.app_name, version="0.2.0",
              description="Incident intelligence platform with authenticated, role-gated operations.")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(verification_router, prefix=settings.api_v1_prefix)
app.include_router(api, prefix=settings.api_v1_prefix)

@app.get("/health")
def health():
    return {"status": "ok", "service": settings.app_name, "environment": settings.app_env}


def _upgrade_production_schema() -> None:
    """Apply pending Alembic migrations automatically on production cold start.

    The transaction-scoped PostgreSQL advisory lock prevents concurrent serverless
    cold starts from running the same migration at the same time.
    """
    if settings.app_env.lower() != "production":
        return
    if not database_url.startswith("postgresql+psycopg://"):
        raise RuntimeError(
            "Production requires DATABASE_URL pointing to PostgreSQL (for example Neon). "
            "Configure DATABASE_URL in the deployment environment."
        )

    alembic_ini = Path(__file__).resolve().parents[1] / "alembic.ini"
    migration_config = Config(str(alembic_ini))
    migration_config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))

    # Hold a transaction-level lock while Alembic checks/applies the migration chain.
    with engine.connect() as lock_connection:
        lock_connection.execute(text("SELECT pg_advisory_xact_lock(731904221)"))
        try:
            command.upgrade(migration_config, "head")
        except Exception:
            lock_connection.rollback()
            raise
        else:
            lock_connection.commit()



def _bootstrap_initial_admin() -> None:
    """Create the fixed administrator once when an initial password is configured."""
    if not settings.admin_initial_password:
        return
    with SessionLocal() as db:
        existing_admin = db.scalar(select(User).where(
            User.email == settings.admin_email.strip().lower()
        ))
        if existing_admin:
            if existing_admin.role != "admin":
                raise RuntimeError(
                    "The reserved ADMIN_EMAIL already belongs to a non-admin account. "
                    "Resolve that account before enabling the initial administrator bootstrap."
                )
            return
        another_admin = db.scalar(select(User).where(User.role == "admin"))
        if another_admin:
            raise RuntimeError(
                "An administrator already exists with a different email. "
                "The initial administrator was not created."
            )
        admin = User(
            email=settings.admin_email.strip().lower(),
            full_name="ResolveIQ Administrator",
            hashed_password=hash_password(settings.admin_initial_password),
            role="admin",
            is_active=True,
        )
        db.add(admin)
        db.flush()
        db.add(AuditEvent(
            actor=admin.email,
            action="admin.initialized",
            entity_type="user",
            entity_id=admin.id,
            details="Initial administrator provisioned from deployment configuration",
        ))
        db.commit()


@app.on_event("startup")
def initialize_production_database() -> None:
    _upgrade_production_schema()
    if settings.app_env.lower() == "production":
        _bootstrap_initial_admin()
