from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import ROLE_ADMIN, ROLE_AGENT, ROLE_MANAGER, get_current_user, require_roles
from app.core.database import get_db
from app.ml.preprocessing.ner import extract_entities
from app.models import Organization, Ticket, User
from app.schemas import BatchPredictRequest, EntitiesRequest, SentimentRequest, SimilarRequest, TriageRequest
from app.services.sentiment_service import analyze_sentiment
from app.services.similarity_service import find_similar_tickets
from app.services.ticket_service import run_and_store_prediction
from app.services.triage_service import triage_engine

router = APIRouter(prefix="/nlp", tags=["NLP Intelligence"])


@router.post("/predict")
def predict_ticket(
    payload: TriageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    try:
        result = triage_engine.predict(
            subject=payload.subject,
            description=payload.description,
            high_threshold=org.high_confidence_threshold if org else None,
            medium_threshold=org.medium_confidence_threshold if org else None,
            mask_pii_entities=(current_user.role == "analyst"),
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    similar = find_similar_tickets(
        db=db,
        organization_id=current_user.organization_id,
        subject=payload.subject,
        description=payload.description,
        top_k=payload.top_k_similar,
        exclude_ticket_id=payload.exclude_ticket_id,
    )
    result["similar_tickets"] = similar
    return result


@router.post("/sentiment")
def sentiment_endpoint(
    payload: SentimentRequest,
    current_user: User = Depends(get_current_user),
):
    return analyze_sentiment(payload.text)


@router.post("/entities")
def entities_endpoint(
    payload: EntitiesRequest,
    current_user: User = Depends(get_current_user),
):
    mask = payload.mask_pii or current_user.role == "analyst"
    entities = extract_entities(payload.text, mask_pii=mask)
    return {"entities": entities, "masked": mask}


@router.post("/similar")
def similar_endpoint(
    payload: SimilarRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    matches = find_similar_tickets(
        db=db,
        organization_id=current_user.organization_id,
        subject=payload.subject,
        description=payload.description,
        top_k=payload.top_k,
        category=payload.category,
        status=payload.status,
        exclude_ticket_id=payload.exclude_ticket_id,
    )
    return {"similar_tickets": matches}


@router.post("/batch-predict")
def batch_predict(
    payload: BatchPredictRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER, ROLE_AGENT)),
):
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    tickets = (
        db.query(Ticket)
        .filter(
            Ticket.id.in_(payload.ticket_ids),
            Ticket.organization_id == current_user.organization_id,
            Ticket.is_deleted == False,  # noqa: E712
        )
        .all()
    )
    if not tickets:
        raise HTTPException(status_code=404, detail="No matching tickets found")

    predicted = 0
    for t in tickets:
        run_and_store_prediction(db, t, org=org, actor=current_user, apply_defaults=False)
        predicted += 1
    db.commit()
    return {"predicted_count": predicted, "model_version": triage_engine.model_version}
