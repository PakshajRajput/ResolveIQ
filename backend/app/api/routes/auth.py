import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import ROLE_ADMIN, get_current_user
from app.core.database import get_db
from app.core.security import create_access_token, get_password_hash, verify_password
from app.models import Category, Organization, User
from app.schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])

DEFAULT_CATEGORIES = [
    ("Billing & Payments", "Billing Operations", 24, "#2563eb", "Invoices, charges, payment errors, and receipts."),
    ("Technical Issue", "Engineering Support", 8, "#7c3aed", "Bugs, outages, API errors, and integrations."),
    ("Account & Access", "Identity & Access", 6, "#0891b2", "Logins, 2FA, SSO, passwords, and permissions."),
    ("Feature Request", "Product Management", 72, "#059669", "Enhancement ideas and product suggestions."),
    ("Shipping & Delivery", "Logistics & Fulfillment", 24, "#d97706", "Delayed parcels, tracking, and deliveries."),
    ("Refund & Cancellation", "Customer Retention", 24, "#dc2626", "Refunds, cancellations, and plan changes."),
]


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "workspace"
    return f"{base[:40]}-{uuid.uuid4().hex[:6]}"


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please sign in instead.",
        )

    first_name = payload.full_name.strip().split()[0]
    org_name = (payload.organization_name or "").strip() or f"{first_name}'s Workspace"
    # Ensure unique org name if someone picks an existing name
    if db.query(Organization).filter(Organization.name == org_name).first():
        org_name = f"{org_name} ({uuid.uuid4().hex[:4]})"

    org = Organization(
        name=org_name,
        slug=_slugify(org_name),
        high_confidence_threshold=0.75,
        medium_confidence_threshold=0.50,
        priority_rules={
            "auto_escalate_critical_negative": True,
            "sla_hours_by_priority": {"Critical": 2, "High": 6, "Medium": 24, "Low": 72},
        },
        settings_json={"demo_environment": False, "pii_masking_default_for_analysts": True},
    )
    db.add(org)
    db.flush()

    for name, dept, sla, color, desc in DEFAULT_CATEGORIES:
        db.add(Category(
            organization_id=org.id,
            name=name,
            department=dept,
            sla_hours=sla,
            color=color,
            description=desc,
        ))

    user = User(
        organization_id=org.id,
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=get_password_hash(payload.password),
        role=ROLE_ADMIN,
        department="Administration",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": user.id, "role": user.role, "org_id": user.organization_id})
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled. Please contact your administrator.",
        )

    token = create_access_token({"sub": user.id, "role": user.role, "org_id": user.organization_id})
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    return {"message": "Successfully logged out", "user_id": current_user.id}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)
