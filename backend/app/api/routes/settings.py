from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import ROLE_ADMIN, ROLE_MANAGER, get_current_user, require_roles
from app.core.database import get_db
from app.core.security import get_password_hash
from app.models import Category, Organization, User
from app.schemas import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    OrganizationSettingsResponse,
    OrganizationSettingsUpdate,
    UserCreate,
    UserResponse,
    UserUpdate,
)

router = APIRouter(tags=["Settings & Users"])


@router.get("/users", response_model=list[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(User)
        .filter(User.organization_id == current_user.organization_id)
        .order_by(User.created_at.asc())
        .all()
    )
    return [UserResponse.model_validate(u) for u in rows]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN)),
):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=409, detail="A user with this email already exists.")
    user = User(
        organization_id=current_user.organization_id,
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=get_password_hash(payload.password),
        role=payload.role,
        department=payload.department,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: str,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN)),
):
    user = (
        db.query(User)
        .filter(User.id == user_id, User.organization_id == current_user.organization_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.role is not None:
        user.role = payload.role
    if payload.department is not None:
        user.department = payload.department
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.get("/categories", response_model=list[CategoryResponse])
def list_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(Category)
        .filter(Category.organization_id == current_user.organization_id)
        .order_by(Category.name.asc())
        .all()
    )
    return [CategoryResponse.model_validate(c) for c in rows]


@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER)),
):
    existing = (
        db.query(Category)
        .filter(Category.organization_id == current_user.organization_id, Category.name == payload.name.strip())
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Category already exists.")
    cat = Category(
        organization_id=current_user.organization_id,
        name=payload.name.strip(),
        description=payload.description,
        department=payload.department,
        sla_hours=payload.sla_hours,
        color=payload.color,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return CategoryResponse.model_validate(cat)


@router.patch("/categories/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: str,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER)),
):
    cat = (
        db.query(Category)
        .filter(Category.id == category_id, Category.organization_id == current_user.organization_id)
        .first()
    )
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    for field in ("name", "description", "department", "sla_hours", "color", "is_active"):
        val = getattr(payload, field)
        if val is not None:
            setattr(cat, field, val)
    db.commit()
    db.refresh(cat)
    return CategoryResponse.model_validate(cat)


@router.get("/settings", response_model=OrganizationSettingsResponse)
def get_settings_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return OrganizationSettingsResponse.model_validate(org)


@router.patch("/settings", response_model=OrganizationSettingsResponse)
def update_settings_endpoint(
    payload: OrganizationSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN)),
):
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    if payload.name is not None:
        org.name = payload.name.strip()
    if payload.high_confidence_threshold is not None:
        org.high_confidence_threshold = payload.high_confidence_threshold
    if payload.medium_confidence_threshold is not None:
        org.medium_confidence_threshold = payload.medium_confidence_threshold
    if org.medium_confidence_threshold >= org.high_confidence_threshold:
        raise HTTPException(
            status_code=400,
            detail="Medium confidence threshold must be lower than high confidence threshold.",
        )
    if payload.priority_rules is not None:
        org.priority_rules = payload.priority_rules
    if payload.settings_json is not None:
        org.settings_json = payload.settings_json

    db.commit()
    db.refresh(org)
    return OrganizationSettingsResponse.model_validate(org)
