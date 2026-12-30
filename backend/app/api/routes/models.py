from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import ROLE_ADMIN, ROLE_AGENT, ROLE_MANAGER, get_current_user, require_roles
from app.core.database import get_db
from app.models import ModelEvaluation, ModelVersion, Prediction, Ticket, TicketFeedback, User
from app.schemas import FeedbackCreate, FeedbackResponse
from app.services.ticket_service import record_event
from app.services.triage_service import triage_engine

router = APIRouter(prefix="/models", tags=["Model Intelligence"])


@router.get("")
def list_models(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.query(ModelVersion).order_by(ModelVersion.trained_at.desc()).all()
    return [
        {
            "id": m.id,
            "version": m.version,
            "algorithm": m.algorithm,
            "task": m.task,
            "dataset_name": m.dataset_name,
            "dataset_size": m.dataset_size,
            "is_active": m.is_active,
            "metadata": m.metadata_json,
            "trained_at": m.trained_at.isoformat() if m.trained_at else None,
        }
        for m in rows
    ]


@router.get("/active")
def active_model(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    mv = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()  # noqa: E712
    feedback_total = db.query(TicketFeedback).filter(TicketFeedback.organization_id == current_user.organization_id).count()
    overridden = (
        db.query(TicketFeedback)
        .filter(TicketFeedback.organization_id == current_user.organization_id, TicketFeedback.accepted == False)  # noqa: E712
        .count()
    )
    accepted = feedback_total - overridden
    agreement_rate = round((accepted / feedback_total) * 100, 1) if feedback_total else None

    return {
        "loaded": triage_engine.loaded,
        "version": mv.version if mv else triage_engine.model_version,
        "algorithm": mv.algorithm if mv else triage_engine.metadata.get("category_algorithm", "Logistic Regression"),
        "metadata": triage_engine.metadata or (mv.metadata_json if mv else {}),
        "feedback_stats": {
            "total_reviews": feedback_total,
            "accepted": accepted,
            "overridden": overridden,
            "agreement_rate_pct": agreement_rate,
        },
    }


@router.get("/evaluations")
def evaluations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if triage_engine.evaluation_report:
        return triage_engine.evaluation_report

    rows = db.query(ModelEvaluation).all()
    if not rows:
        return {"category": {"models": []}, "priority": {"models": []}}
    grouped = {"category": {"models": []}, "priority": {"models": []}}
    for r in rows:
        grouped.setdefault(r.task, {"models": []})["models"].append({
            "algorithm": r.algorithm,
            "accuracy": r.accuracy,
            "macro_precision": r.macro_precision,
            "macro_recall": r.macro_recall,
            "macro_f1": r.macro_f1,
            "weighted_f1": r.weighted_f1,
            "report": r.report_json,
            "confusion_matrix": r.confusion_matrix,
            "labels": r.labels,
            "is_selected": r.is_selected,
        })
    return grouped


@router.get("/metrics")
def metrics_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = triage_engine.evaluation_report
    if not report:
        return {"loaded": triage_engine.loaded, "category": None, "priority": None}

    def selected(task_key):
        models = report.get(task_key, {}).get("models", [])
        for m in models:
            if m.get("is_selected"):
                return m
        return models[0] if models else None

    return {
        "model_version": report.get("model_version"),
        "trained_at": report.get("trained_at"),
        "dataset_size": report.get("dataset_size"),
        "test_size": report.get("test_size"),
        "category": selected("category"),
        "priority": selected("priority"),
    }


@router.get("/feedback", response_model=list[FeedbackResponse])
def list_feedback(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(TicketFeedback)
        .filter(TicketFeedback.organization_id == current_user.organization_id)
        .order_by(TicketFeedback.created_at.desc())
        .limit(100)
        .all()
    )
    return [FeedbackResponse.model_validate(r) for r in rows]


@router.post("/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER, ROLE_AGENT)),
):
    ticket = (
        db.query(Ticket)
        .filter(
            Ticket.id == payload.ticket_id,
            Ticket.organization_id == current_user.organization_id,
            Ticket.is_deleted == False,  # noqa: E712
        )
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    pred = None
    if payload.prediction_id:
        pred = db.query(Prediction).filter(Prediction.id == payload.prediction_id, Prediction.ticket_id == ticket.id).first()
    if not pred:
        pred = (
            db.query(Prediction)
            .filter(Prediction.ticket_id == ticket.id)
            .order_by(Prediction.created_at.desc())
            .first()
        )

    fb = TicketFeedback(
        organization_id=current_user.organization_id,
        ticket_id=ticket.id,
        prediction_id=pred.id if pred else None,
        reviewer_id=current_user.id,
        reviewer_name=current_user.full_name,
        original_category=pred.predicted_category if pred else ticket.category,
        corrected_category=payload.corrected_category or (pred.predicted_category if pred else ticket.category),
        original_priority=pred.predicted_priority if pred else ticket.priority,
        corrected_priority=payload.corrected_priority or (pred.predicted_priority if pred else ticket.priority),
        confidence_at_prediction=pred.category_confidence if pred else None,
        model_version=pred.model_version if pred else triage_engine.model_version,
        reason=payload.reason,
        accepted=payload.accepted,
    )
    db.add(fb)

    # Apply human override to the ticket WITHOUT modifying the original Prediction row
    if not payload.accepted:
        if payload.corrected_category:
            ticket.category = payload.corrected_category
        if payload.corrected_priority:
            ticket.priority = payload.corrected_priority
        record_event(
            db,
            ticket.id,
            current_user,
            "feedback_submitted",
            old_value=f"{fb.original_category} / {fb.original_priority}",
            new_value=f"{fb.corrected_category} / {fb.corrected_priority}",
            details={"reason": payload.reason, "accepted": False},
        )
    else:
        record_event(
            db,
            ticket.id,
            current_user,
            "feedback_submitted",
            new_value="Accepted AI prediction",
            details={"accepted": True},
        )

    db.commit()
    db.refresh(fb)
    return FeedbackResponse.model_validate(fb)
