from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import Ticket, TicketFeedback, User


def _apply_filters(
    q,
    organization_id: str,
    days: Optional[int] = None,
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    agent_id: Optional[str] = None,
):
    q = q.filter(Ticket.organization_id == organization_id, Ticket.is_deleted == False)  # noqa: E712
    if days and days > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        q = q.filter(Ticket.created_at >= cutoff)
    if category:
        q = q.filter(Ticket.category == category)
    if priority:
        q = q.filter(Ticket.priority == priority)
    if status:
        q = q.filter(Ticket.status == status)
    if agent_id:
        q = q.filter(Ticket.assigned_agent_id == agent_id)
    return q


def _hours_between(start: Optional[datetime], end: Optional[datetime]) -> Optional[float]:
    if not start or not end:
        return None
    s = start if start.tzinfo else start.replace(tzinfo=timezone.utc)
    e = end if end.tzinfo else end.replace(tzinfo=timezone.utc)
    diff = (e - s).total_seconds() / 3600.0
    return diff if diff >= 0 else None


def get_overview(
    db: Session,
    organization_id: str,
    days: Optional[int] = None,
    category: Optional[str] = None,
    priority: Optional[str] = None,
    status: Optional[str] = None,
    agent_id: Optional[str] = None,
) -> Dict[str, Any]:
    tickets = _apply_filters(db.query(Ticket), organization_id, days, category, priority, status, agent_id).all()
    total = len(tickets)
    open_statuses = {"New", "Open", "In Progress", "Waiting for Customer", "Escalated"}
    open_count = sum(1 for t in tickets if t.status in open_statuses)
    resolved_count = sum(1 for t in tickets if t.status in ("Resolved", "Closed"))
    critical_count = sum(1 for t in tickets if t.priority == "Critical" and t.status in open_statuses)
    neg_count = sum(1 for t in tickets if t.sentiment == "Negative")
    escalated_count = sum(1 for t in tickets if t.status == "Escalated")

    res_hours = [h for t in tickets if (h := _hours_between(t.created_at, t.resolved_at)) is not None]
    fr_hours = [h for t in tickets if (h := _hours_between(t.created_at, t.first_response_at)) is not None]

    avg_res = round(sum(res_hours) / len(res_hours), 1) if res_hours else None
    avg_fr = round(sum(fr_hours) / len(fr_hours), 1) if fr_hours else None

    status_counts = Counter(t.status for t in tickets)
    feedback_total = db.query(TicketFeedback).filter(TicketFeedback.organization_id == organization_id).count()

    return {
        "total_tickets": total,
        "open_tickets": open_count,
        "resolved_tickets": resolved_count,
        "critical_tickets": critical_count,
        "escalated_tickets": escalated_count,
        "negative_sentiment_pct": round((neg_count / total) * 100, 1) if total else 0.0,
        "avg_resolution_hours": avg_res,
        "avg_first_response_hours": avg_fr,
        "tickets_by_status": [{"name": k, "count": v} for k, v in status_counts.most_common()],
        "total_feedback": feedback_total,
    }


def get_category_breakdown(db: Session, organization_id: str, **filters) -> List[Dict[str, Any]]:
    tickets = _apply_filters(db.query(Ticket), organization_id, **filters).all()
    buckets = defaultdict(list)
    for t in tickets:
        buckets[t.category or "Uncategorized"].append(t)

    result = []
    for name, items in sorted(buckets.items(), key=lambda kv: len(kv[1]), reverse=True):
        res_h = [h for t in items if (h := _hours_between(t.created_at, t.resolved_at)) is not None]
        neg = sum(1 for t in items if t.sentiment == "Negative")
        result.append({
            "name": name,
            "count": len(items),
            "avg_resolution_hours": round(sum(res_h) / len(res_h), 1) if res_h else 0.0,
            "negative_pct": round((neg / len(items)) * 100, 1) if items else 0.0,
        })
    return result


def get_priority_breakdown(db: Session, organization_id: str, **filters) -> List[Dict[str, Any]]:
    tickets = _apply_filters(db.query(Ticket), organization_id, **filters).all()
    counts = Counter(t.priority or "Medium" for t in tickets)
    order = ["Critical", "High", "Medium", "Low"]
    return [{"name": p, "count": counts.get(p, 0)} for p in order]


def get_sentiment_breakdown(db: Session, organization_id: str, **filters) -> List[Dict[str, Any]]:
    tickets = _apply_filters(db.query(Ticket), organization_id, **filters).all()
    counts = Counter(t.sentiment or "Neutral" for t in tickets)
    order = ["Positive", "Neutral", "Negative"]
    return [{"name": s, "count": counts.get(s, 0)} for s in order]


def get_trends(db: Session, organization_id: str, days: int = 30, **filters) -> List[Dict[str, Any]]:
    tickets = _apply_filters(db.query(Ticket), organization_id, days=days, **filters).all()
    created_map = defaultdict(int)
    resolved_map = defaultdict(int)
    negative_map = defaultdict(int)

    for t in tickets:
        if t.created_at:
            d = t.created_at.strftime("%Y-%m-%d")
            created_map[d] += 1
            if t.sentiment == "Negative":
                negative_map[d] += 1
        if t.resolved_at:
            rd = t.resolved_at.strftime("%Y-%m-%d")
            resolved_map[rd] += 1

    all_dates = sorted(set(created_map.keys()) | set(resolved_map.keys()))
    if not all_dates:
        return []
    return [
        {
            "date": d,
            "created": created_map.get(d, 0),
            "resolved": resolved_map.get(d, 0),
            "negative": negative_map.get(d, 0),
        }
        for d in all_dates
    ]


def get_agent_workload(db: Session, organization_id: str, **filters) -> List[Dict[str, Any]]:
    tickets = _apply_filters(db.query(Ticket), organization_id, **filters).all()
    agents = {
        u.id: u for u in db.query(User).filter(User.organization_id == organization_id).all()
    }
    stats = defaultdict(lambda: {"assigned": 0, "open": 0, "resolved": 0, "critical": 0, "res_hours": []})
    for t in tickets:
        key = t.assigned_agent_id or "unassigned"
        stats[key]["assigned"] += 1
        if t.status in ("Resolved", "Closed"):
            stats[key]["resolved"] += 1
            h = _hours_between(t.created_at, t.resolved_at)
            if h is not None:
                stats[key]["res_hours"].append(h)
        else:
            stats[key]["open"] += 1
            if t.priority == "Critical":
                stats[key]["critical"] += 1

    rows = []
    for key, val in stats.items():
        if key == "unassigned":
            name = "Unassigned"
            role = "queue"
        else:
            u = agents.get(key)
            name = u.full_name if u else "Former Agent"
            role = u.role if u else "agent"
        rh = val["res_hours"]
        rows.append({
            "agent_id": None if key == "unassigned" else key,
            "agent_name": name,
            "role": role,
            "assigned": val["assigned"],
            "open": val["open"],
            "resolved": val["resolved"],
            "critical": val["critical"],
            "avg_resolution_hours": round(sum(rh) / len(rh), 1) if rh else None,
        })
    rows.sort(key=lambda r: r["assigned"], reverse=True)
    return rows
