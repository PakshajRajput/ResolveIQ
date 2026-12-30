from typing import Any, Dict, List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.ml.preprocessing.text_cleaner import preprocess_for_ml
from app.models import Ticket


def find_similar_tickets(
    db: Session,
    organization_id: str,
    subject: str,
    description: str,
    top_k: int = 5,
    category: Optional[str] = None,
    status: Optional[str] = None,
    exclude_ticket_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    query_text = preprocess_for_ml(f"{subject or ''} {description or ''}".strip())
    if not query_text:
        return []

    q = db.query(Ticket).filter(
        Ticket.organization_id == organization_id,
        Ticket.is_deleted == False,  # noqa: E712
    )
    if exclude_ticket_id:
        q = q.filter(Ticket.id != exclude_ticket_id)
    if category:
        q = q.filter(Ticket.category == category)
    if status:
        q = q.filter(Ticket.status == status)

    candidates = q.order_by(Ticket.created_at.desc()).limit(500).all()
    if not candidates:
        return []

    corpus = [preprocess_for_ml(f"{t.subject} {t.description}") for t in candidates]
    valid_pairs = [(t, txt) for t, txt in zip(candidates, corpus) if txt]
    if not valid_pairs:
        return []

    valid_tickets = [p[0] for p in valid_pairs]
    valid_texts = [p[1] for p in valid_pairs]

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=5000)
    tfidf_matrix = vectorizer.fit_transform(valid_texts + [query_text])
    sims = cosine_similarity(tfidf_matrix[-1], tfidf_matrix[:-1]).flatten()

    ranked_indices = sims.argsort()[::-1][:top_k]
    results = []
    for idx in ranked_indices:
        score = float(sims[idx])
        if score <= 0.01:
            continue
        t = valid_tickets[int(idx)]
        results.append({
            "id": t.id,
            "ticket_number": t.ticket_number,
            "subject": t.subject,
            "category": t.category,
            "priority": t.priority,
            "status": t.status,
            "sentiment": t.sentiment,
            "similarity_score": round(score, 4),
            "similarity_percent": round(score * 100, 1),
            "resolution_summary": t.resolution_summary,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        })
    return results
