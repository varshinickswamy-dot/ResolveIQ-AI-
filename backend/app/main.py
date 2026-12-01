from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .database import Base, engine
from . import models
from .routers import api

Base.metadata.create_all(bind=engine)
app = FastAPI(title=settings.app_name, version="0.1.0",
              description="Development MVP foundation for enterprise incident intelligence.")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(api, prefix=settings.api_v1_prefix)

@app.get("/health")
def health():
    return {"status": "ok", "service": settings.app_name, "environment": settings.app_env}
