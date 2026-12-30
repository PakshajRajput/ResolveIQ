import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(String(36), primary_key=True, default=new_uuid)
    name = Column(String(120), nullable=False, unique=True)
    slug = Column(String(120), nullable=False, unique=True, index=True)
    high_confidence_threshold = Column(Float, nullable=False, default=0.75)
    medium_confidence_threshold = Column(Float, nullable=False, default=0.50)
    priority_rules = Column(JSON, nullable=False, default=dict)
    settings_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    categories = relationship("Category", back_populates="organization", cascade="all, delete-orphan")
    tickets = relationship("Ticket", back_populates="organization", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="agent")  # admin, manager, agent, analyst
    department = Column(String(80), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    organization = relationship("Organization", back_populates="users")
    assigned_tickets = relationship("Ticket", back_populates="assigned_agent", foreign_keys="Ticket.assigned_agent_id")


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (
        UniqueConstraint("organization_id", "name", name="uq_org_category_name"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    department = Column(String(100), nullable=True)
    sla_hours = Column(Integer, nullable=False, default=24)
    color = Column(String(20), nullable=False, default="#2563eb")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    organization = relationship("Organization", back_populates="categories")


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (
        UniqueConstraint("organization_id", "ticket_number", name="uq_org_ticket_number"),
        Index("ix_tickets_org_status_priority", "organization_id", "status", "priority"),
        Index("ix_tickets_org_category", "organization_id", "category"),
        Index("ix_tickets_org_created_at", "organization_id", "created_at"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    ticket_number = Column(String(32), nullable=False, index=True)
    subject = Column(String(300), nullable=False)
    description = Column(Text, nullable=False)
    description_masked = Column(Text, nullable=True)
    customer_id = Column(String(100), nullable=True, index=True)
    customer_name = Column(String(120), nullable=True)
    customer_email = Column(String(255), nullable=True)
    channel = Column(String(40), nullable=True, default="Web")
    language = Column(String(16), nullable=False, default="en")

    category = Column(String(100), nullable=True, index=True)
    priority = Column(String(24), nullable=False, default="Medium", index=True)  # Low, Medium, High, Critical
    sentiment = Column(String(24), nullable=True, index=True)  # Positive, Neutral, Negative
    sentiment_score = Column(Float, nullable=True)
    status = Column(String(40), nullable=False, default="New", index=True)
    # New, Open, In Progress, Waiting for Customer, Escalated, Resolved, Closed

    recommended_department = Column(String(100), nullable=True)
    resolution_summary = Column(Text, nullable=True)
    assigned_agent_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    import_id = Column(String(36), ForeignKey("dataset_imports.id", ondelete="SET NULL"), nullable=True)

    is_deleted = Column(Boolean, default=False, nullable=False, index=True)
    first_response_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    organization = relationship("Organization", back_populates="tickets")
    assigned_agent = relationship("User", foreign_keys=[assigned_agent_id], back_populates="assigned_tickets")
    comments = relationship("TicketComment", back_populates="ticket", cascade="all, delete-orphan", order_by="TicketComment.created_at")
    events = relationship("TicketEvent", back_populates="ticket", cascade="all, delete-orphan", order_by="TicketEvent.created_at.desc()")
    predictions = relationship("Prediction", back_populates="ticket", cascade="all, delete-orphan", order_by="Prediction.created_at.desc()")
    feedbacks = relationship("TicketFeedback", back_populates="ticket", cascade="all, delete-orphan", order_by="TicketFeedback.created_at.desc()")


class TicketComment(Base):
    __tablename__ = "ticket_comments"

    id = Column(String(36), primary_key=True, default=new_uuid)
    ticket_id = Column(String(36), ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    author_name = Column(String(120), nullable=False)
    body = Column(Text, nullable=False)
    is_internal = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    ticket = relationship("Ticket", back_populates="comments")


class TicketEvent(Base):
    __tablename__ = "ticket_events"

    id = Column(String(36), primary_key=True, default=new_uuid)
    ticket_id = Column(String(36), ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_name = Column(String(120), nullable=False)
    event_type = Column(String(64), nullable=False)  # created, status_changed, assigned, updated, ai_predicted, feedback_submitted, comment_added
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    ticket = relationship("Ticket", back_populates="events")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    ticket_id = Column(String(36), ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    model_version = Column(String(64), nullable=False, index=True)

    predicted_category = Column(String(100), nullable=False)
    category_confidence = Column(Float, nullable=False)
    category_probabilities = Column(JSON, nullable=True)

    predicted_priority = Column(String(24), nullable=False)
    priority_confidence = Column(Float, nullable=False)
    priority_probabilities = Column(JSON, nullable=True)

    sentiment_label = Column(String(24), nullable=False)
    sentiment_compound = Column(Float, nullable=False)
    sentiment_pos = Column(Float, nullable=False, default=0.0)
    sentiment_neu = Column(Float, nullable=False, default=0.0)
    sentiment_neg = Column(Float, nullable=False, default=0.0)

    confidence_band = Column(String(24), nullable=False, default="medium")  # high, medium, low
    recommended_department = Column(String(100), nullable=True)
    top_features = Column(JSON, nullable=True)
    entities = Column(JSON, nullable=True)
    keywords = Column(JSON, nullable=True)
    language = Column(String(16), nullable=False, default="en")

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    ticket = relationship("Ticket", back_populates="predictions")


class TicketFeedback(Base):
    __tablename__ = "ticket_feedback"

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    ticket_id = Column(String(36), ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    prediction_id = Column(String(36), ForeignKey("predictions.id", ondelete="SET NULL"), nullable=True)
    reviewer_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewer_name = Column(String(120), nullable=False)

    original_category = Column(String(100), nullable=True)
    corrected_category = Column(String(100), nullable=True)
    original_priority = Column(String(24), nullable=True)
    corrected_priority = Column(String(24), nullable=True)
    confidence_at_prediction = Column(Float, nullable=True)
    model_version = Column(String(64), nullable=True)
    reason = Column(Text, nullable=True)
    accepted = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    ticket = relationship("Ticket", back_populates="feedbacks")


class DatasetImport(Base):
    __tablename__ = "dataset_imports"

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    uploaded_by_name = Column(String(120), nullable=False)
    filename = Column(String(255), nullable=False)
    status = Column(String(32), nullable=False, default="completed")  # completed, failed, partial
    column_mapping = Column(JSON, nullable=True)

    total_records = Column(Integer, nullable=False, default=0)
    imported_records = Column(Integer, nullable=False, default=0)
    rejected_records = Column(Integer, nullable=False, default=0)
    duplicate_records = Column(Integer, nullable=False, default=0)
    missing_descriptions = Column(Integer, nullable=False, default=0)
    missing_labels = Column(Integer, nullable=False, default=0)
    unsupported_language_records = Column(Integer, nullable=False, default=0)
    predictions_generated = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    errors = relationship("ImportErrorRecord", back_populates="dataset_import", cascade="all, delete-orphan")


class ImportErrorRecord(Base):
    __tablename__ = "import_errors"

    id = Column(String(36), primary_key=True, default=new_uuid)
    import_id = Column(String(36), ForeignKey("dataset_imports.id", ondelete="CASCADE"), nullable=False, index=True)
    row_number = Column(Integer, nullable=False)
    reason = Column(String(255), nullable=False)
    raw_snippet = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    dataset_import = relationship("DatasetImport", back_populates="errors")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(String(36), primary_key=True, default=new_uuid)
    version = Column(String(64), nullable=False, unique=True, index=True)
    algorithm = Column(String(120), nullable=False)
    task = Column(String(40), nullable=False, default="category+priority")
    dataset_name = Column(String(200), nullable=False)
    dataset_size = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, default=False, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    trained_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    evaluations = relationship("ModelEvaluation", back_populates="model_version_rel", cascade="all, delete-orphan")


class ModelEvaluation(Base):
    __tablename__ = "model_evaluations"

    id = Column(String(36), primary_key=True, default=new_uuid)
    model_version_id = Column(String(36), ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    task = Column(String(40), nullable=False)  # category, priority
    algorithm = Column(String(120), nullable=False)
    accuracy = Column(Float, nullable=False)
    macro_precision = Column(Float, nullable=False)
    macro_recall = Column(Float, nullable=False)
    macro_f1 = Column(Float, nullable=False)
    weighted_f1 = Column(Float, nullable=False)
    report_json = Column(JSON, nullable=True)
    confusion_matrix = Column(JSON, nullable=True)
    labels = Column(JSON, nullable=True)
    is_selected = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    model_version_rel = relationship("ModelVersion", back_populates="evaluations")


class ResponseTemplate(Base):
    __tablename__ = "response_templates"

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    title = Column(String(150), nullable=False)
    body = Column(Text, nullable=False)
    is_approved = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
