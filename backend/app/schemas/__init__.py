from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Auth & Users ---

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    organization_name: Optional[str] = Field(None, max_length=120)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    email: str
    full_name: str
    role: str
    department: Optional[str] = None
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field(..., pattern="^(admin|manager|agent|analyst)$")
    department: Optional[str] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    role: Optional[str] = Field(None, pattern="^(admin|manager|agent|analyst)$")
    department: Optional[str] = None
    is_active: Optional[bool] = None


# --- Categories & Org Settings ---

class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    department: Optional[str] = None
    sla_hours: int = Field(24, ge=1, le=720)
    color: str = Field("#2563eb", max_length=20)


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = None
    department: Optional[str] = None
    sla_hours: Optional[int] = Field(None, ge=1, le=720)
    color: Optional[str] = None
    is_active: Optional[bool] = None


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: Optional[str] = None
    department: Optional[str] = None
    sla_hours: int
    color: str
    is_active: bool


class OrganizationSettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    high_confidence_threshold: float
    medium_confidence_threshold: float
    priority_rules: Dict[str, Any] = {}
    settings_json: Dict[str, Any] = {}


class OrganizationSettingsUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    high_confidence_threshold: Optional[float] = Field(None, ge=0.5, le=0.99)
    medium_confidence_threshold: Optional[float] = Field(None, ge=0.2, le=0.95)
    priority_rules: Optional[Dict[str, Any]] = None
    settings_json: Optional[Dict[str, Any]] = None


# --- Predictions & NLP ---

class PredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_id: str
    model_version: str
    predicted_category: str
    category_confidence: float
    category_probabilities: Optional[Dict[str, float]] = None
    predicted_priority: str
    priority_confidence: float
    priority_probabilities: Optional[Dict[str, float]] = None
    sentiment_label: str
    sentiment_compound: float
    sentiment_pos: float
    sentiment_neu: float
    sentiment_neg: float
    confidence_band: str
    recommended_department: Optional[str] = None
    top_features: Optional[List[Dict[str, Any]]] = None
    entities: Optional[List[Dict[str, Any]]] = None
    keywords: Optional[List[str]] = None
    language: str
    created_at: datetime


class TriageRequest(BaseModel):
    subject: str = Field(..., min_length=1, max_length=300)
    description: str = Field(..., min_length=1, max_length=10000)
    top_k_similar: int = Field(5, ge=1, le=20)
    exclude_ticket_id: Optional[str] = None


class SentimentRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000)


class EntitiesRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000)
    mask_pii: bool = False


class SimilarRequest(BaseModel):
    subject: str = ""
    description: str = Field(..., min_length=1, max_length=10000)
    top_k: int = Field(5, ge=1, le=20)
    category: Optional[str] = None
    status: Optional[str] = None
    exclude_ticket_id: Optional[str] = None


class BatchPredictRequest(BaseModel):
    ticket_ids: List[str] = Field(..., min_length=1, max_length=200)


# --- Tickets ---

TICKET_STATUSES = [
    "New",
    "Open",
    "In Progress",
    "Waiting for Customer",
    "Escalated",
    "Resolved",
    "Closed",
]
TICKET_PRIORITIES = ["Low", "Medium", "High", "Critical"]


class TicketCreate(BaseModel):
    subject: str = Field(..., min_length=3, max_length=300)
    description: str = Field(..., min_length=5, max_length=10000)
    customer_id: Optional[str] = None
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    channel: Optional[str] = "Web"
    category: Optional[str] = None
    priority: Optional[str] = None
    run_ai: bool = True


class TicketUpdate(BaseModel):
    subject: Optional[str] = Field(None, min_length=3, max_length=300)
    description: Optional[str] = Field(None, min_length=5, max_length=10000)
    category: Optional[str] = None
    priority: Optional[str] = Field(None, pattern="^(Low|Medium|High|Critical)$")
    status: Optional[str] = None
    resolution_summary: Optional[str] = None


class TicketAssignRequest(BaseModel):
    agent_id: Optional[str] = None


class TicketStatusRequest(BaseModel):
    status: str
    resolution_summary: Optional[str] = None


class CommentCreate(BaseModel):
    body: str = Field(..., min_length=1, max_length=4000)
    is_internal: bool = True


class CommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_id: str
    author_id: Optional[str] = None
    author_name: str
    body: str
    is_internal: bool
    created_at: datetime


class TicketEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_id: str
    actor_name: str
    event_type: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    created_at: datetime


class TicketSummaryResponse(BaseModel):
    id: str
    ticket_number: str
    subject: str
    description: str
    customer_id: Optional[str] = None
    customer_name: Optional[str] = None
    channel: Optional[str] = None
    category: Optional[str] = None
    priority: str
    sentiment: Optional[str] = None
    sentiment_score: Optional[float] = None
    status: str
    recommended_department: Optional[str] = None
    assigned_agent_id: Optional[str] = None
    assigned_agent_name: Optional[str] = None
    confidence_band: Optional[str] = None
    category_confidence: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None


class TicketDetailResponse(TicketSummaryResponse):
    description_masked: Optional[str] = None
    customer_email: Optional[str] = None
    language: str = "en"
    resolution_summary: Optional[str] = None
    latest_prediction: Optional[PredictionResponse] = None
    comments: List[CommentResponse] = []
    events: List[TicketEventResponse] = []
    feedback_count: int = 0


class PaginatedTicketsResponse(BaseModel):
    items: List[TicketSummaryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# --- Feedback ---

class FeedbackCreate(BaseModel):
    ticket_id: str
    prediction_id: Optional[str] = None
    corrected_category: Optional[str] = None
    corrected_priority: Optional[str] = Field(None, pattern="^(Low|Medium|High|Critical)$")
    reason: Optional[str] = Field(None, max_length=1000)
    accepted: bool = False


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_id: str
    prediction_id: Optional[str] = None
    reviewer_name: str
    original_category: Optional[str] = None
    corrected_category: Optional[str] = None
    original_priority: Optional[str] = None
    corrected_priority: Optional[str] = None
    confidence_at_prediction: Optional[float] = None
    model_version: Optional[str] = None
    reason: Optional[str] = None
    accepted: bool
    created_at: datetime


# --- Imports ---

class ImportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    status: str
    uploaded_by_name: str
    column_mapping: Optional[Dict[str, str]] = None
    total_records: int
    imported_records: int
    rejected_records: int
    duplicate_records: int
    missing_descriptions: int
    missing_labels: int
    unsupported_language_records: int
    predictions_generated: int
    created_at: datetime


class ImportErrorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    row_number: int
    reason: str
    raw_snippet: Optional[Dict[str, Any]] = None
    created_at: datetime
