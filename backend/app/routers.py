from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from .database import get_db
from .auth import get_current_user, require_roles
from .models import Incident, KnowledgeArticle, Workflow, AuditEvent, User
from .schemas import IncidentCreate, IncidentOut, IncidentUpdate, LogAnalyzeRequest, KnowledgeCreate, WorkflowCreate
from .services import analyze_logs, retrieve_knowledge
from .intelligence import classify_incident, find_related_incidents, build_root_cause_hypotheses
from .schemas import IncidentClassifyRequest, RootCauseRequest
from .sla import build_sla_overview

api = APIRouter(dependencies=[Depends(get_current_user)])

def audit(db: Session, action: str, entity_type: str, entity_id: int | None, actor: str, details: str = ""):
    db.add(AuditEvent(actor=actor, action=action, entity_type=entity_type, entity_id=entity_id, details=details[:2000]))

@api.get("/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    total = db.scalar(select(func.count(Incident.id))) or 0
    active = db.scalar(select(func.count(Incident.id)).where(Incident.status.in_(["open", "investigating"]))) or 0
    critical = db.scalar(select(func.count(Incident.id)).where(Incident.priority == "critical", Incident.status.notin_(["resolved", "closed"]))) or 0
    resolved = db.scalar(select(func.count(Incident.id)).where(Incident.status.in_(["resolved", "closed"]))) or 0
    pending = db.scalar(select(func.count(Workflow.id)).where(Workflow.status == "pending")) or 0
    return {"total_incidents": total, "open_incidents": active, "critical_incidents": critical,
            "resolved_incidents": resolved, "pending_workflows": pending}

@api.get("/incidents", response_model=list[IncidentOut])
def list_incidents(
    status: str | None = Query(default=None, pattern="^(open|investigating|resolved|closed)$"),
    priority: str | None = Query(default=None, pattern="^(low|medium|high|critical)$"),
    category: str | None = Query(default=None, max_length=40),
    q: str | None = Query(default=None, max_length=180),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Incident)
    if status: stmt = stmt.where(Incident.status == status)
    if priority: stmt = stmt.where(Incident.priority == priority)
    if category: stmt = stmt.where(Incident.category == category)
    if q: stmt = stmt.where(Incident.title.ilike(f"%{q}%"))
    stmt = stmt.order_by(Incident.created_at.desc()).offset(offset).limit(limit)
    return list(db.scalars(stmt))

@api.post("/incidents", response_model=IncidentOut, status_code=201)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "analyst"))):
    item = Incident(**payload.model_dump())
    db.add(item); db.flush()
    audit(db, "incident.created", "incident", item.id, user.email, f"Created incident with priority {item.priority}")
    db.commit(); db.refresh(item)
    return item

@api.get("/incidents/{incident_id}", response_model=IncidentOut)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    item = db.get(Incident, incident_id)
    if not item: raise HTTPException(404, "Incident not found")
    return item

@api.patch("/incidents/{incident_id}", response_model=IncidentOut)
def update_incident(incident_id: int, payload: IncidentUpdate, db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "analyst"))):
    item = db.get(Incident, incident_id)
    if not item: raise HTTPException(404, "Incident not found")
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items(): setattr(item, key, value)
    if changes: audit(db, "incident.updated", "incident", item.id, user.email, ", ".join(changes.keys()))
    db.commit(); db.refresh(item)
    return item

@api.get("/sla/overview")
def sla_overview(db: Session = Depends(get_db)):
    incidents = list(db.scalars(select(Incident).order_by(Incident.created_at.asc())))
    return build_sla_overview(incidents)

@api.post("/intelligence/classify")
def classify_incident_text(payload: IncidentClassifyRequest):
    return classify_incident(payload.text)

@api.get("/incidents/{incident_id}/related")
def related_incidents(incident_id: int, limit: int = Query(default=5, ge=1, le=20), db: Session = Depends(get_db)):
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(404, "Incident not found")
    others = list(db.scalars(select(Incident).where(Incident.id != incident_id)))
    query = incident.title + " " + incident.description
    return {"incident_id": incident_id, "results": find_related_incidents(query, others, limit),
            "method": "TF-IDF cosine similarity", "note": "Similarity is a retrieval signal, not proof of a shared root cause."}

@api.post("/intelligence/root-cause")
def root_cause_analysis(payload: RootCauseRequest, db: Session = Depends(get_db)):
    incident = db.get(Incident, payload.incident_id)
    if not incident:
        raise HTTPException(404, "Incident not found")
    others = list(db.scalars(select(Incident).where(Incident.id != incident.id)))
    related = find_related_incidents(incident.title + " " + incident.description, others, 5)
    return build_root_cause_hypotheses(incident, payload.lines, related)

@api.post("/logs/analyze")
def logs_analyze(payload: LogAnalyzeRequest):
    return analyze_logs(payload.lines)

@api.get("/knowledge")
def list_knowledge(db: Session = Depends(get_db)):
    return list(db.scalars(select(KnowledgeArticle).order_by(KnowledgeArticle.id.desc())))

@api.post("/knowledge", status_code=201)
def create_knowledge(payload: KnowledgeCreate, db: Session = Depends(get_db), _: User = Depends(require_roles("admin", "analyst"))):
    item = KnowledgeArticle(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@api.get("/knowledge/search")
def search_knowledge(q: str = Query(min_length=2, max_length=500), db: Session = Depends(get_db)):
    articles = list(db.scalars(select(KnowledgeArticle)))
    return {"query": q, "results": retrieve_knowledge(q, articles),
            "note": "Keyword baseline; semantic embeddings and citations are planned."}

@api.get("/workflows")
def list_workflows(status: str | None = Query(default=None, pattern="^(pending|approved|rejected)$"), db: Session = Depends(get_db)):
    stmt = select(Workflow).order_by(Workflow.created_at.desc())
    if status: stmt = stmt.where(Workflow.status == status)
    return list(db.scalars(stmt))

@api.post("/workflows", status_code=201)
def create_workflow(payload: WorkflowCreate, db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "analyst"))):
    if not db.get(Incident, payload.incident_id): raise HTTPException(404, "Incident not found")
    item = Workflow(**payload.model_dump())
    db.add(item); db.flush()
    audit(db, "workflow.proposed", "workflow", item.id, user.email, f"Incident {item.incident_id}")
    db.commit(); db.refresh(item)
    return item

def decide_workflow(workflow_id: int, decision: str, actor: str, db: Session):
    item = db.get(Workflow, workflow_id)
    if not item: raise HTTPException(404, "Workflow not found")
    if item.status != "pending": raise HTTPException(409, "Only pending workflows can be decided")
    item.status = decision
    item.approved_by = actor
    audit(db, f"workflow.{decision}", "workflow", item.id, actor, "Decision recorded; no external action executed")
    db.commit(); db.refresh(item)
    return {"id": item.id, "status": item.status, "reviewer": item.approved_by,
            "note": "Decision recorded only. No external action was executed."}

@api.post("/workflows/{workflow_id}/approve")
def approve_workflow(workflow_id: int, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    return decide_workflow(workflow_id, "approved", user.email, db)

@api.post("/workflows/{workflow_id}/reject")
def reject_workflow(workflow_id: int, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    return decide_workflow(workflow_id, "rejected", user.email, db)

@api.get("/audit")
def list_audit_events(limit: int = Query(default=100, ge=1, le=500), db: Session = Depends(get_db), _: User = Depends(require_roles("admin"))):
    return list(db.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit)))
