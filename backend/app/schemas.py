from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class IncidentCreate(BaseModel):
    title: str = Field(min_length=4, max_length=180)
    description: str = Field(default="", max_length=10000)
    category: str = Field(default="other", max_length=40)
    priority: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    source: str = Field(default="manual", max_length=60)

class IncidentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=4, max_length=180)
    description: str | None = Field(default=None, max_length=10000)
    category: str | None = Field(default=None, max_length=40)
    priority: str | None = Field(default=None, pattern="^(low|medium|high|critical)$")
    status: str | None = Field(default=None, pattern="^(open|investigating|resolved|closed)$")

class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    category: str
    priority: str
    status: str
    source: str
    created_at: datetime
    updated_at: datetime

class LogAnalyzeRequest(BaseModel):
    lines: list[str] = Field(min_length=1, max_length=500)

class KnowledgeCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    body: str = Field(min_length=10, max_length=20000)
    tags: str = Field(default="", max_length=300)

class WorkflowCreate(BaseModel):
    incident_id: int
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(default="", max_length=5000)

class IncidentClassifyRequest(BaseModel):
    text: str = Field(min_length=5, max_length=10000)

class RootCauseRequest(BaseModel):
    incident_id: int
    lines: list[str] = Field(min_length=1, max_length=500)

class UserCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=12, max_length=128)
    role: str = Field(default="viewer", pattern="^(admin|analyst|viewer)$")

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str | None = None
    role: str
    is_active: bool
    created_at: datetime


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=4096)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)
