from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ml.preprocessing.text_cleaner import mask_pii
from app.models import Organization, Prediction, Ticket, TicketEvent, User
from app.services.triage_service import DEPARTMENT_MAP, triage_engine


def generate_ticket_number(db: Session, organization_id: str) -> str:
    count = (
        db.query(func.count(Ticket.id))
        .filter(Ticket.organization_id == organization_id)
        .scalar()
        or 0
    )
    return f"RIQ-{1001 + count}"


def record_event(
    db: Session,
    ticket_id: str,
    actor: Optional[User],
    event_type: str,
    old_value: Optional[str] = None,
    new_value: Optional[str] = None,
    details: Optional[dict] = None,
) -> TicketEvent:
    ev = TicketEvent(
        ticket_id=ticket_id,
        actor_id=actor.id if actor else None,
        actor_name=actor.full_name if actor else "ResolveIQ System",
        event_type=event_type,
        old_value=old_value,
        new_value=new_value,
        details=details,
    )
    db.add(ev)
    return ev


def run_and_store_prediction(
    db: Session,
    ticket: Ticket,
    org: Optional[Organization] = None,
    actor: Optional[User] = None,
    apply_defaults: bool = True,
) -> Prediction:
    hi = org.high_confidence_threshold if org else None
    med = org.medium_confidence_threshold if org else None

    result = triage_engine.predict(
        subject=ticket.subject,
        description=ticket.description,
        high_threshold=hi,
        medium_threshold=med,
        mask_pii_entities=False,
    )
    sent = result["sentiment"]

    pred = Prediction(
        organization_id=ticket.organization_id,
        ticket_id=ticket.id,
        model_version=result["model_version"],
        predicted_category=result["predicted_category"],
        category_confidence=result["category_confidence"],
        category_probabilities=result["category_probabilities"],
        predicted_priority=result["predicted_priority"],
        priority_confidence=result["priority_confidence"],
        priority_probabilities=result["priority_probabilities"],
        sentiment_label=sent["label"],
        sentiment_compound=sent["compound"],
        sentiment_pos=sent["pos"],
        sentiment_neu=sent["neu"],
        sentiment_neg=sent["neg"],
        confidence_band=result["confidence_band"],
        recommended_department=result["recommended_department"],
        top_features=result["top_features"],
        entities=result["entities"],
        keywords=result["keywords"],
        language=result["language"],
    )
    db.add(pred)

    ticket.sentiment = sent["label"]
    ticket.sentiment_score = sent["compound"]
    ticket.language = result["language"]
    ticket.recommended_department = result["recommended_department"]
    if not ticket.description_masked:
        ticket.description_masked = mask_pii(ticket.description)

    if apply_defaults:
        if not ticket.category:
            ticket.category = result["predicted_category"]
        if not ticket.priority:
            ticket.priority = result["predicted_priority"]
        if not ticket.recommended_department:
            ticket.recommended_department = DEPARTMENT_MAP.get(ticket.category, "General Support")

    record_event(
        db,
        ticket.id,
        actor,
        "ai_predicted",
        new_value=f"{result['predicted_category']} ({round(result['category_confidence']*100)}%)",
        details={
            "model_version": result["model_version"],
            "confidence_band": result["confidence_band"],
            "predicted_priority": result["predicted_priority"],
            "sentiment": sent["label"],
        },
    )
    return pred


def serialize_ticket_summary(ticket: Ticket, latest_pred: Optional[Prediction] = None) -> dict:
    return {
        "id": ticket.id,
        "ticket_number": ticket.ticket_number,
        "subject": ticket.subject,
        "description": ticket.description,
        "customer_id": ticket.customer_id,
        "customer_name": ticket.customer_name,
        "channel": ticket.channel,
        "category": ticket.category,
        "priority": ticket.priority,
        "sentiment": ticket.sentiment,
        "sentiment_score": ticket.sentiment_score,
        "status": ticket.status,
        "recommended_department": ticket.recommended_department,
        "assigned_agent_id": ticket.assigned_agent_id,
        "assigned_agent_name": ticket.assigned_agent.full_name if ticket.assigned_agent else None,
        "confidence_band": latest_pred.confidence_band if latest_pred else None,
        "category_confidence": latest_pred.category_confidence if latest_pred else None,
        "created_at": ticket.created_at,
        "updated_at": ticket.updated_at,
        "resolved_at": ticket.resolved_at,
    }


def apply_status_change(
    db: Session,
    ticket: Ticket,
    new_status: str,
    actor: User,
    resolution_summary: Optional[str] = None,
) -> None:
    old_status = ticket.status
    ticket.status = new_status
    if resolution_summary is not None:
        ticket.resolution_summary = resolution_summary
    if new_status in ("Resolved", "Closed") and not ticket.resolved_at:
        ticket.resolved_at = datetime.now(timezone.utc)
    if new_status in ("Open", "In Progress", "Escalated", "Waiting for Customer") and not ticket.first_response_at:
        ticket.first_response_at = datetime.now(timezone.utc)
    record_event(db, ticket.id, actor, "status_changed", old_value=old_status, new_value=new_status)
