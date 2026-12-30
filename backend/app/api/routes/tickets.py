import math
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, case, desc, or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import (
    ROLE_ADMIN,
    ROLE_AGENT,
    ROLE_ANALYST,
    ROLE_MANAGER,
    get_current_user,
    require_roles,
)
from app.core.database import get_db
from app.ml.preprocessing.text_cleaner import mask_pii
from app.models import Organization, Prediction, Ticket, TicketComment, TicketEvent, TicketFeedback, User
from app.schemas import (
    CommentCreate,
    CommentResponse,
    PaginatedTicketsResponse,
    PredictionResponse,
    TICKET_STATUSES,
    TicketAssignRequest,
    TicketCreate,
    TicketDetailResponse,
    TicketEventResponse,
    TicketStatusRequest,
    TicketSummaryResponse,
    TicketUpdate,
)
from app.services.ticket_service import (
    apply_status_change,
    generate_ticket_number,
    record_event,
    run_and_store_prediction,
    serialize_ticket_summary,
)
from app.services.triage_service import triage_engine

router = APIRouter(prefix="/tickets", tags=["Tickets"])


def _get_ticket_or_404(db: Session, ticket_id: str, user: User) -> Ticket:
    ticket = (
        db.query(Ticket)
        .options(
            joinedload(Ticket.assigned_agent),
            joinedload(Ticket.comments),
            joinedload(Ticket.events),
        )
        .filter(
            Ticket.id == ticket_id,
            Ticket.organization_id == user.organization_id,
            Ticket.is_deleted == False,  # noqa: E712
        )
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    return ticket


def _check_agent_access(ticket: Ticket, user: User):
    if user.role == ROLE_AGENT and ticket.assigned_agent_id not in (None, user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Support agents can only modify their assigned or unassigned tickets.",
        )


@router.get("", response_model=PaginatedTicketsResponse)
def list_tickets(
    search: Optional[str] = Query(None, max_length=200),
    category: Optional[str] = None,
    priority: Optional[str] = None,
    sentiment: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    assigned_agent_id: Optional[str] = None,
    assigned_to_me: bool = False,
    sort_by: str = Query("created_at", pattern="^(created_at|updated_at|priority|status)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Ticket).options(joinedload(Ticket.assigned_agent)).filter(
        Ticket.organization_id == current_user.organization_id,
        Ticket.is_deleted == False,  # noqa: E712
    )

    if current_user.role == ROLE_AGENT and assigned_to_me:
        q = q.filter(Ticket.assigned_agent_id == current_user.id)

    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Ticket.ticket_number.ilike(term),
                Ticket.subject.ilike(term),
                Ticket.description.ilike(term),
                Ticket.customer_name.ilike(term),
            )
        )
    if category:
        q = q.filter(Ticket.category == category)
    if priority:
        q = q.filter(Ticket.priority == priority)
    if sentiment:
        q = q.filter(Ticket.sentiment == sentiment)
    if status_filter:
        q = q.filter(Ticket.status == status_filter)
    if assigned_agent_id:
        if assigned_agent_id == "unassigned":
            q = q.filter(Ticket.assigned_agent_id.is_(None))
        else:
            q = q.filter(Ticket.assigned_agent_id == assigned_agent_id)

    total = q.count()

    if sort_by == "priority":
        order_expr = case(
            (Ticket.priority == "Critical", 4),
            (Ticket.priority == "High", 3),
            (Ticket.priority == "Medium", 2),
            (Ticket.priority == "Low", 1),
            else_=0,
        )
    else:
        order_expr = getattr(Ticket, sort_by)

    q = q.order_by(desc(order_expr) if sort_order == "desc" else asc(order_expr))
    rows = q.offset((page - 1) * page_size).limit(page_size).all()

    ticket_ids = [r.id for r in rows]
    latest_preds = {}
    if ticket_ids:
        preds = (
            db.query(Prediction)
            .filter(Prediction.ticket_id.in_(ticket_ids))
            .order_by(Prediction.created_at.desc())
            .all()
        )
        for p in preds:
            if p.ticket_id not in latest_preds:
                latest_preds[p.ticket_id] = p

    items = [TicketSummaryResponse(**serialize_ticket_summary(r, latest_preds.get(r.id))) for r in rows]
    return PaginatedTicketsResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)) if total else 1,
    )


@router.post("", response_model=TicketDetailResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER, ROLE_AGENT)),
):
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    ticket = Ticket(
        organization_id=current_user.organization_id,
        ticket_number=generate_ticket_number(db, current_user.organization_id),
        subject=payload.subject.strip(),
        description=payload.description.strip(),
        description_masked=mask_pii(payload.description.strip()),
        customer_id=payload.customer_id,
        customer_name=payload.customer_name,
        customer_email=payload.customer_email,
        channel=payload.channel or "Web",
        category=payload.category,
        priority=payload.priority or "Medium",
        status="New",
        created_by_id=current_user.id,
    )
    db.add(ticket)
    db.flush()
    record_event(db, ticket.id, current_user, "created", new_value=ticket.ticket_number)

    if payload.run_ai and triage_engine.loaded:
        run_and_store_prediction(
            db,
            ticket,
            org=org,
            actor=current_user,
            apply_defaults=True,
        )

    db.commit()
    db.refresh(ticket)
    return get_ticket(ticket.id, db=db, current_user=current_user)


@router.get("/{ticket_id}", response_model=TicketDetailResponse)
def get_ticket(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _get_ticket_or_404(db, ticket_id, current_user)
    latest_pred = (
        db.query(Prediction)
        .filter(Prediction.ticket_id == ticket.id)
        .order_by(Prediction.created_at.desc())
        .first()
    )
    feedback_count = db.query(TicketFeedback).filter(TicketFeedback.ticket_id == ticket.id).count()

    data = serialize_ticket_summary(ticket, latest_pred)
    # Mask email/PII in ticket detail view for analyst role
    is_analyst = current_user.role == ROLE_ANALYST
    if is_analyst:
        data["description"] = ticket.description_masked or mask_pii(ticket.description)
    data.update({
        "description_masked": ticket.description_masked or mask_pii(ticket.description),
        "customer_email": "[REDACTED]" if is_analyst else ticket.customer_email,
        "language": ticket.language,
        "resolution_summary": ticket.resolution_summary,
        "latest_prediction": PredictionResponse.model_validate(latest_pred) if latest_pred else None,
        "comments": [CommentResponse.model_validate(c) for c in ticket.comments],
        "events": [TicketEventResponse.model_validate(e) for e in ticket.events],
        "feedback_count": feedback_count,
    })
    return TicketDetailResponse(**data)


@router.patch("/{ticket_id}", response_model=TicketDetailResponse)
def update_ticket(
    ticket_id: str,
    payload: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER, ROLE_AGENT)),
):
    ticket = _get_ticket_or_404(db, ticket_id, current_user)
    _check_agent_access(ticket, current_user)

    if payload.subject is not None:
        ticket.subject = payload.subject.strip()
    if payload.description is not None:
        ticket.description = payload.description.strip()
        ticket.description_masked = mask_pii(ticket.description)
    if payload.category is not None and payload.category != ticket.category:
        record_event(db, ticket.id, current_user, "updated", old_value=ticket.category, new_value=payload.category, details={"field": "category"})
        ticket.category = payload.category
    if payload.priority is not None and payload.priority != ticket.priority:
        record_event(db, ticket.id, current_user, "updated", old_value=ticket.priority, new_value=payload.priority, details={"field": "priority"})
        ticket.priority = payload.priority
    if payload.resolution_summary is not None:
        ticket.resolution_summary = payload.resolution_summary
    if payload.status is not None and payload.status != ticket.status:
        if payload.status not in TICKET_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid status. Allowed: {', '.join(TICKET_STATUSES)}")
        apply_status_change(db, ticket, payload.status, current_user, payload.resolution_summary)

    db.commit()
    return get_ticket(ticket.id, db=db, current_user=current_user)


@router.delete("/{ticket_id}")
def delete_ticket(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER)),
):
    ticket = _get_ticket_or_404(db, ticket_id, current_user)
    ticket.is_deleted = True
    record_event(db, ticket.id, current_user, "deleted", old_value=ticket.ticket_number, new_value="soft_deleted")
    db.commit()
    return {"message": "Ticket deleted", "id": ticket.id}


@router.post("/{ticket_id}/assign", response_model=TicketDetailResponse)
def assign_ticket(
    ticket_id: str,
    payload: TicketAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER, ROLE_AGENT)),
):
    ticket = _get_ticket_or_404(db, ticket_id, current_user)
    old_name = ticket.assigned_agent.full_name if ticket.assigned_agent else "Unassigned"

    if payload.agent_id:
        agent = db.query(User).filter(
            User.id == payload.agent_id,
            User.organization_id == current_user.organization_id,
            User.is_active == True,  # noqa: E712
        ).first()
        if not agent:
            raise HTTPException(status_code=404, detail="Target agent not found in organization")
        if current_user.role == ROLE_AGENT and agent.id != current_user.id:
            raise HTTPException(status_code=403, detail="Agents can only assign tickets to themselves")
        ticket.assigned_agent_id = agent.id
        new_name = agent.full_name
    else:
        ticket.assigned_agent_id = None
        new_name = "Unassigned"

    record_event(db, ticket.id, current_user, "assigned", old_value=old_name, new_value=new_name)
    db.commit()
    return get_ticket(ticket.id, db=db, current_user=current_user)


@router.post("/{ticket_id}/status", response_model=TicketDetailResponse)
def change_status(
    ticket_id: str,
    payload: TicketStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER, ROLE_AGENT)),
):
    if payload.status not in TICKET_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Allowed: {', '.join(TICKET_STATUSES)}")
    ticket = _get_ticket_or_404(db, ticket_id, current_user)
    _check_agent_access(ticket, current_user)
    apply_status_change(db, ticket, payload.status, current_user, payload.resolution_summary)
    db.commit()
    return get_ticket(ticket.id, db=db, current_user=current_user)


@router.post("/{ticket_id}/comments", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
def add_comment(
    ticket_id: str,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER, ROLE_AGENT)),
):
    ticket = _get_ticket_or_404(db, ticket_id, current_user)
    comment = TicketComment(
        ticket_id=ticket.id,
        author_id=current_user.id,
        author_name=current_user.full_name,
        body=payload.body.strip(),
        is_internal=payload.is_internal,
    )
    db.add(comment)
    record_event(db, ticket.id, current_user, "comment_added", new_value=payload.body.strip()[:120])
    db.commit()
    db.refresh(comment)
    return CommentResponse.model_validate(comment)


@router.get("/{ticket_id}/history", response_model=list[TicketEventResponse])
def get_ticket_history(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _get_ticket_or_404(db, ticket_id, current_user)
    events = (
        db.query(TicketEvent)
        .filter(TicketEvent.ticket_id == ticket.id)
        .order_by(TicketEvent.created_at.desc())
        .all()
    )
    return [TicketEventResponse.model_validate(e) for e in events]
