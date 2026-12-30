import csv
import io
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Ticket, User
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
def overview(
    days: Optional[int] = Query(None, ge=1, le=3650),
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    agent_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return analytics_service.get_overview(
        db, current_user.organization_id, days=days, category=category,
        priority=priority, status=status, agent_id=agent_id,
    )


@router.get("/categories")
def categories(
    days: Optional[int] = Query(None, ge=1, le=3650),
    priority: Optional[str] = None,
    status: Optional[str] = None,
    agent_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return analytics_service.get_category_breakdown(
        db, current_user.organization_id, days=days,
        priority=priority, status=status, agent_id=agent_id,
    )


@router.get("/priorities")
def priorities(
    days: Optional[int] = Query(None, ge=1, le=3650),
    category: Optional[str] = None,
    status: Optional[str] = None,
    agent_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return analytics_service.get_priority_breakdown(
        db, current_user.organization_id, days=days,
        category=category, status=status, agent_id=agent_id,
    )


@router.get("/sentiment")
def sentiment(
    days: Optional[int] = Query(None, ge=1, le=3650),
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    agent_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return analytics_service.get_sentiment_breakdown(
        db, current_user.organization_id, days=days,
        category=category, priority=priority, status=status, agent_id=agent_id,
    )


@router.get("/trends")
def trends(
    days: int = Query(30, ge=7, le=365),
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    agent_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return analytics_service.get_trends(
        db, current_user.organization_id, days=days,
        category=category, priority=priority, status=status, agent_id=agent_id,
    )


@router.get("/agents")
def agents(
    days: Optional[int] = Query(None, ge=1, le=3650),
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return analytics_service.get_agent_workload(
        db, current_user.organization_id, days=days,
        category=category, priority=priority, status=status,
    )


@router.get("/export")
def export_csv(
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Ticket).filter(
        Ticket.organization_id == current_user.organization_id,
        Ticket.is_deleted == False,  # noqa: E712
    )
    if category:
        q = q.filter(Ticket.category == category)
    if priority:
        q = q.filter(Ticket.priority == priority)
    if status:
        q = q.filter(Ticket.status == status)
    rows = q.order_by(Ticket.created_at.desc()).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "ticket_number", "subject", "category", "priority", "sentiment",
        "sentiment_score", "status", "recommended_department", "created_at", "resolved_at",
    ])
    for t in rows:
        writer.writerow([
            t.ticket_number, t.subject, t.category, t.priority, t.sentiment,
            t.sentiment_score, t.status, t.recommended_department,
            t.created_at.isoformat() if t.created_at else "",
            t.resolved_at.isoformat() if t.resolved_at else "",
        ])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=resolveiq_analytics_export.csv"},
    )
