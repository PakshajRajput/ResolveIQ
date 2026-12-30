import csv
import io
import json
from datetime import datetime, timezone
from typing import Dict, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ml.preprocessing.text_cleaner import detect_language, mask_pii, normalize_whitespace
from app.models import DatasetImport, ImportErrorRecord, Organization, Ticket, User
from app.services.ticket_service import record_event, run_and_store_prediction
from app.services.triage_service import triage_engine

VALID_PRIORITIES = {"Low", "Medium", "High", "Critical"}
VALID_STATUSES = {"New", "Open", "In Progress", "Waiting for Customer", "Escalated", "Resolved", "Closed"}


def _safe_str(val) -> str:
    if val is None:
        return ""
    return normalize_whitespace(str(val))


def _parse_dt(val: str) -> Optional[datetime]:
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def import_csv_tickets(
    db: Session,
    org: Organization,
    actor: User,
    filename: str,
    content_bytes: bytes,
    column_mapping: Optional[Dict[str, str]] = None,
    run_predictions: bool = True,
) -> DatasetImport:
    text = content_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV file appears empty or missing header row.")

    mapping = column_mapping or {
        "subject": "subject",
        "description": "description",
        "category": "category",
        "priority": "priority",
        "customer_id": "customer_id",
        "customer_name": "customer_name",
        "customer_email": "customer_email",
        "channel": "channel",
        "status": "status",
        "resolution_summary": "resolution_summary",
        "created_at": "created_at",
    }

    existing_keys = {
        (t.subject.strip().lower(), t.description[:120].strip().lower())
        for t in db.query(Ticket.subject, Ticket.description)
        .filter(Ticket.organization_id == org.id, Ticket.is_deleted == False)  # noqa: E712
        .all()
    }
    base_count = (
        db.query(func.count(Ticket.id))
        .filter(Ticket.organization_id == org.id)
        .scalar()
        or 0
    )

    imp = DatasetImport(
        organization_id=org.id,
        uploaded_by_id=actor.id,
        uploaded_by_name=actor.full_name,
        filename=filename,
        status="completed",
        column_mapping=mapping,
    )
    db.add(imp)
    db.flush()

    total = imported = rejected = duplicates = missing_desc = missing_labels = unsupported_lang = preds_count = 0
    seen_in_file = set()

    for idx, row in enumerate(reader, start=2):
        total += 1
        subject = _safe_str(row.get(mapping.get("subject", "subject"), ""))
        description = _safe_str(row.get(mapping.get("description", "description"), ""))
        category = _safe_str(row.get(mapping.get("category", "category"), "")) or None
        priority_raw = _safe_str(row.get(mapping.get("priority", "priority"), ""))
        priority = priority_raw.title() if priority_raw else None
        status_raw = _safe_str(row.get(mapping.get("status", "status"), ""))
        status = status_raw if status_raw in VALID_STATUSES else "New"

        if not subject:
            rejected += 1
            db.add(ImportErrorRecord(
                import_id=imp.id,
                row_number=idx,
                reason="Missing required field: subject",
                raw_snippet={k: str(v)[:100] for k, v in list(row.items())[:5]},
            ))
            continue

        if not description:
            missing_desc += 1
            rejected += 1
            db.add(ImportErrorRecord(
                import_id=imp.id,
                row_number=idx,
                reason="Missing required field: description",
                raw_snippet={k: str(v)[:100] for k, v in list(row.items())[:5]},
            ))
            continue

        if not category or not priority:
            missing_labels += 1

        if priority and priority not in VALID_PRIORITIES:
            rejected += 1
            db.add(ImportErrorRecord(
                import_id=imp.id,
                row_number=idx,
                reason=f"Invalid priority label '{priority_raw}'. Expected one of Low, Medium, High, Critical.",
                raw_snippet={"subject": subject[:80], "priority": priority_raw},
            ))
            continue

        dedup_key = (subject.lower(), description[:120].lower())
        if dedup_key in existing_keys or dedup_key in seen_in_file:
            duplicates += 1
            rejected += 1
            db.add(ImportErrorRecord(
                import_id=imp.id,
                row_number=idx,
                reason="Duplicate ticket record detected (matching subject and description).",
                raw_snippet={"subject": subject[:80]},
            ))
            continue
        seen_in_file.add(dedup_key)

        lang, is_supported = detect_language(f"{subject} {description}")
        if not is_supported:
            unsupported_lang += 1

        created_at = _parse_dt(_safe_str(row.get(mapping.get("created_at", "created_at"), ""))) or datetime.now(timezone.utc)
        base_count += 1
        ticket = Ticket(
            organization_id=org.id,
            ticket_number=f"RIQ-{1000 + base_count}",
            subject=subject[:300],
            description=description,
            description_masked=mask_pii(description),
            customer_id=_safe_str(row.get(mapping.get("customer_id", "customer_id"), "")) or None,
            customer_name=_safe_str(row.get(mapping.get("customer_name", "customer_name"), "")) or None,
            customer_email=_safe_str(row.get(mapping.get("customer_email", "customer_email"), "")) or None,
            channel=_safe_str(row.get(mapping.get("channel", "channel"), "")) or "CSV Import",
            language=lang,
            category=category,
            priority=priority or "Medium",
            status=status,
            resolution_summary=_safe_str(row.get(mapping.get("resolution_summary", "resolution_summary"), "")) or None,
            created_by_id=actor.id,
            import_id=imp.id,
            created_at=created_at,
        )
        db.add(ticket)
        db.flush()
        record_event(db, ticket.id, actor, "created", new_value=f"Imported from {filename}")

        if run_predictions and triage_engine.loaded:
            run_and_store_prediction(db, ticket, org=org, actor=actor, apply_defaults=(category is None))
            preds_count += 1

        imported += 1

    imp.total_records = total
    imp.imported_records = imported
    imp.rejected_records = rejected
    imp.duplicate_records = duplicates
    imp.missing_descriptions = missing_desc
    imp.missing_labels = missing_labels
    imp.unsupported_language_records = unsupported_lang
    imp.predictions_generated = preds_count
    if imported == 0 and total > 0:
        imp.status = "failed"
    elif rejected > 0:
        imp.status = "partial"
    else:
        imp.status = "completed"

    db.commit()
    db.refresh(imp)
    return imp
