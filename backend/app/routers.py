from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from .database import get_db
from .models import Incident, KnowledgeArticle, Workflow
from .schemas import IncidentCreate, IncidentOut, IncidentUpdate, LogAnalyzeRequest, KnowledgeCreate, WorkflowCreate, WorkflowApproval
from .services import analyze_logs, retrieve_knowledge

api = APIRouter()

@api.get("/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    total = db.scalar(select(func.count(Incident.id))) or 0
    active = db.scalar(select(func.count(Incident.id)).where(Incident.status.in_(["open", "investigating"]))) or 0
    critical = db.scalar(select(func.count(Incident.id)).where(Incident.priority == "critical", Incident.status != "resolved")) or 0
    return {"total_incidents": total, "open_incidents": active, "critical_incidents": critical}

@api.get("/incidents", response_model=list[IncidentOut])
def list_incidents(status: str | None = Query(default=None), limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    stmt = select(Incident).order_by(Incident.created_at.desc()).limit(limit)
    if status:
        stmt = stmt.where(Incident.status == status)
    return list(db.scalars(stmt))

@api.post("/incidents", response_model=IncidentOut, status_code=201)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)):
    item = Incident(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@api.get("/incidents/{incident_id}", response_model=IncidentOut)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    item = db.get(Incident, incident_id)
    if not item:
        raise HTTPException(404, "Incident not found")
    return item

@api.patch("/incidents/{incident_id}", response_model=IncidentOut)
def update_incident(incident_id: int, payload: IncidentUpdate, db: Session = Depends(get_db)):
    item = db.get(Incident, incident_id)
    if not item:
        raise HTTPException(404, "Incident not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit(); db.refresh(item)
    return item

@api.post("/logs/analyze")
def logs_analyze(payload: LogAnalyzeRequest):
    return analyze_logs(payload.lines)

@api.get("/knowledge")
def list_knowledge(db: Session = Depends(get_db)):
    return list(db.scalars(select(KnowledgeArticle).order_by(KnowledgeArticle.id.desc())))

@api.post("/knowledge", status_code=201)
def create_knowledge(payload: KnowledgeCreate, db: Session = Depends(get_db)):
    item = KnowledgeArticle(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@api.get("/knowledge/search")
def search_knowledge(q: str = Query(min_length=2, max_length=500), db: Session = Depends(get_db)):
    articles = list(db.scalars(select(KnowledgeArticle)))
    return {"query": q, "results": retrieve_knowledge(q, articles),
            "note": "Keyword baseline; semantic embeddings and citations are planned."}

@api.post("/workflows", status_code=201)
def create_workflow(payload: WorkflowCreate, db: Session = Depends(get_db)):
    if not db.get(Incident, payload.incident_id):
        raise HTTPException(404, "Incident not found")
    item = Workflow(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@api.post("/workflows/{workflow_id}/approve")
def approve_workflow(workflow_id: int, payload: WorkflowApproval, db: Session = Depends(get_db)):
    item = db.get(Workflow, workflow_id)
    if not item:
        raise HTTPException(404, "Workflow not found")
    if item.status != "pending":
        raise HTTPException(409, "Only pending workflows can be approved")
    item.status = "approved"; item.approved_by = payload.reviewer
    db.commit(); db.refresh(item)
    return {"id": item.id, "status": item.status, "approved_by": item.approved_by,
            "note": "Approval recorded only. No external action was executed."}
