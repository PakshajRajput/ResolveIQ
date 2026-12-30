"""Idempotent seed script for ResolveIQ demonstration environment.

All seeded tickets are run through the ACTUAL trained ML pipeline and VADER sentiment analyzer.
Model version & evaluation records are loaded from actual `evaluation_report.json`.
"""
import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import get_password_hash
from app.ml.preprocessing.text_cleaner import mask_pii
from app.models import (
    Category,
    ModelEvaluation,
    ModelVersion,
    Organization,
    ResponseTemplate,
    Ticket,
    TicketComment,
    TicketFeedback,
    User,
)
from app.services.ticket_service import record_event, run_and_store_prediction
from app.services.triage_service import triage_engine

SEED_CATEGORIES = [
    ("Billing & Payments", "Billing Operations", 24, "#2563eb", "Invoices, duplicate charges, payment gateway errors, receipts."),
    ("Technical Issue", "Engineering Support", 8, "#7c3aed", "API errors, outages, dashboard bugs, integrations, mobile crashes."),
    ("Account & Access", "Identity & Access", 6, "#0891b2", "2FA resets, SSO/SAML, password resets, permissions, security alerts."),
    ("Feature Request", "Product Management", 72, "#059669", "Enhancement ideas, integrations, reporting requests, UX suggestions."),
    ("Shipping & Delivery", "Logistics & Fulfillment", 24, "#d97706", "Delayed parcels, wrong items, carrier tracking, damaged shipments."),
    ("Refund & Cancellation", "Customer Retention", 24, "#dc2626", "Refunds, cancellations, downgrades, prorated seat adjustments."),
]

DEMO_USERS = [
    ("admin@resolveiq.ai", "Aarav Mehta", "Admin@123", "admin", "Platform Operations"),
    ("manager@resolveiq.ai", "Priya Nair", "Manager@123", "manager", "Support Operations"),
    ("agent@resolveiq.ai", "Liam Brooks", "Agent@123", "agent", "Engineering Support"),
    ("agent2@resolveiq.ai", "Sofia Rivera", "Agent@123", "agent", "Billing Operations"),
    ("analyst@resolveiq.ai", "Rohan Kulkarni", "Analyst@123", "analyst", "Data & Analytics"),
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        triage_engine.load()

        org = db.query(Organization).filter(Organization.slug == "resolveiq-demo").first()
        if not org:
            org = Organization(
                name="ResolveIQ Demo Corp",
                slug="resolveiq-demo",
                high_confidence_threshold=0.75,
                medium_confidence_threshold=0.50,
                priority_rules={
                    "auto_escalate_critical_negative": True,
                    "sla_hours_by_priority": {"Critical": 2, "High": 6, "Medium": 24, "Low": 72},
                },
                settings_json={"demo_environment": True, "pii_masking_default_for_analysts": True},
            )
            db.add(org)
            db.flush()

        users_by_email = {}
        for email, name, pw, role, dept in DEMO_USERS:
            u = db.query(User).filter(User.email == email).first()
            if not u:
                u = User(
                    organization_id=org.id,
                    email=email,
                    full_name=name,
                    hashed_password=get_password_hash(pw),
                    role=role,
                    department=dept,
                    is_active=True,
                )
                db.add(u)
                db.flush()
            users_by_email[email] = u

        for name, dept, sla, color, desc in SEED_CATEGORIES:
            exists = db.query(Category).filter(Category.organization_id == org.id, Category.name == name).first()
            if not exists:
                db.add(Category(
                    organization_id=org.id,
                    name=name,
                    department=dept,
                    sla_hours=sla,
                    color=color,
                    description=desc,
                ))

        # Seed Response Templates
        if db.query(ResponseTemplate).filter(ResponseTemplate.organization_id == org.id).count() == 0:
            db.add_all([
                ResponseTemplate(
                    organization_id=org.id,
                    category="Billing & Payments",
                    title="Duplicate Charge Reversal Confirmation",
                    body="Hi {{customer_name}}, we verified the duplicate charge on your statement and have initiated a reversal. Funds typically settle within 3-5 business days.",
                ),
                ResponseTemplate(
                    organization_id=org.id,
                    category="Technical Issue",
                    title="Incident Investigation Acknowledgment",
                    body="Hi {{customer_name}}, our Engineering Support team is actively investigating this issue with high priority. We will provide an update shortly.",
                ),
                ResponseTemplate(
                    organization_id=org.id,
                    category="Account & Access",
                    title="Identity Verification for MFA Reset",
                    body="Hi {{customer_name}}, for your account security we need to confirm your identity before resetting 2FA. Please reply from your verified admin email.",
                ),
            ])

        # Register ModelVersion & ModelEvaluations from actual evaluation_report.json
        eval_path = settings.artifacts_path / "evaluation_report.json"
        if eval_path.exists():
            report = json.loads(eval_path.read_text(encoding="utf-8"))
            ver = report.get("model_version", "v1.0.0")
            mv = db.query(ModelVersion).filter(ModelVersion.version == ver).first()
            if not mv:
                mv = ModelVersion(
                    version=ver,
                    algorithm=f"TF-IDF + {report['category']['selected_algorithm']}",
                    task="category+priority",
                    dataset_name=report.get("dataset_name", "support_tickets_dataset.csv"),
                    dataset_size=report.get("dataset_size", 0),
                    is_active=True,
                    metadata_json=triage_engine.metadata,
                )
                db.add(mv)
                db.flush()
                for task_name in ("category", "priority"):
                    for m in report.get(task_name, {}).get("models", []):
                        db.add(ModelEvaluation(
                            model_version_id=mv.id,
                            task=task_name,
                            algorithm=m["algorithm"],
                            accuracy=m["accuracy"],
                            macro_precision=m["macro_precision"],
                            macro_recall=m["macro_recall"],
                            macro_f1=m["macro_f1"],
                            weighted_f1=m["weighted_f1"],
                            report_json=m.get("report"),
                            confusion_matrix=m.get("confusion_matrix"),
                            labels=m.get("labels"),
                            is_selected=m.get("is_selected", False),
                        ))

        # Seed 80 realistic tickets from dataset if DB is empty
        existing_tickets = db.query(Ticket).filter(Ticket.organization_id == org.id).count()
        if existing_tickets == 0:
            data_path = Path(__file__).resolve().parents[1] / "data" / "support_tickets_dataset.csv"
            if data_path.exists():
                rng = random.Random(42)
                agents = [users_by_email["agent@resolveiq.ai"], users_by_email["agent2@resolveiq.ai"]]
                manager = users_by_email["manager@resolveiq.ai"]
                now = datetime.now(timezone.utc)

                with data_path.open("r", encoding="utf-8") as f:
                    rows = list(csv.DictReader(f))[:80]

                statuses_pool = ["New", "Open", "In Progress", "Waiting for Customer", "Escalated", "Resolved", "Closed"]
                status_weights = [0.10, 0.22, 0.20, 0.08, 0.08, 0.18, 0.14]

                for i, row in enumerate(rows, start=1):
                    created_at = now - timedelta(days=rng.randint(0, 29), hours=rng.randint(0, 23))
                    st = rng.choices(statuses_pool, weights=status_weights, k=1)[0]
                    assigned = rng.choice(agents) if st != "New" else None
                    resolved_at = None
                    first_resp_at = None
                    if st != "New":
                        first_resp_at = created_at + timedelta(hours=round(rng.uniform(0.5, 5.0), 1))
                    if st in ("Resolved", "Closed"):
                        resolved_at = created_at + timedelta(hours=round(rng.uniform(2.0, 42.0), 1))
                        if resolved_at > now:
                            resolved_at = now - timedelta(minutes=rng.randint(15, 180))

                    t = Ticket(
                        organization_id=org.id,
                        ticket_number=f"RIQ-{1000 + i}",
                        subject=row["subject"],
                        description=row["description"],
                        description_masked=mask_pii(row["description"]),
                        customer_id=row.get("customer_id"),
                        customer_name=row.get("customer_name"),
                        customer_email=row.get("customer_email"),
                        channel=row.get("channel") or "Web",
                        category=row["category"],
                        priority=row["priority"],
                        status=st,
                        resolution_summary=row.get("resolution_summary") if st in ("Resolved", "Closed") else None,
                        assigned_agent_id=assigned.id if assigned else None,
                        created_by_id=manager.id,
                        first_response_at=first_resp_at,
                        resolved_at=resolved_at,
                        created_at=created_at,
                    )
                    db.add(t)
                    db.flush()
                    record_event(db, t.id, manager, "created", new_value=t.ticket_number)

                    pred = None
                    if triage_engine.loaded:
                        pred = run_and_store_prediction(db, t, org=org, actor=manager, apply_defaults=False)

                    if assigned:
                        record_event(db, t.id, manager, "assigned", old_value="Unassigned", new_value=assigned.full_name)

                    if i % 7 == 0 and assigned:
                        db.add(TicketComment(
                            ticket_id=t.id,
                            author_id=assigned.id,
                            author_name=assigned.full_name,
                            body="Reviewed AI triage signals and verified customer account history. Following up per SLA.",
                            is_internal=True,
                        ))

                    if i % 10 == 0 and pred:
                        db.add(TicketFeedback(
                            organization_id=org.id,
                            ticket_id=t.id,
                            prediction_id=pred.id,
                            reviewer_id=manager.id,
                            reviewer_name=manager.full_name,
                            original_category=pred.predicted_category,
                            corrected_category=t.category,
                            original_priority=pred.predicted_priority,
                            corrected_priority=t.priority,
                            confidence_at_prediction=pred.category_confidence,
                            model_version=pred.model_version,
                            reason="Verified during QA review." if pred.predicted_category == t.category else "Adjusted after reviewing full context.",
                            accepted=(pred.predicted_category == t.category and pred.predicted_priority == t.priority),
                        ))

        db.commit()
        print("[ResolveIQ Seed] Completed successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
