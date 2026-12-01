from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .routers import api
from .auth import auth_router
from .verification import verification_router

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
