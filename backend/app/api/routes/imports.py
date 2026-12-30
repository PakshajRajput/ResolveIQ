import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import ROLE_ADMIN, ROLE_MANAGER, get_current_user, require_roles
from app.core.config import settings
from app.core.database import get_db
from app.models import DatasetImport, ImportErrorRecord, Organization, User
from app.schemas import ImportErrorResponse, ImportResponse
from app.services.import_service import import_csv_tickets

router = APIRouter(prefix="/imports", tags=["Dataset Imports"])


@router.post("", response_model=ImportResponse, status_code=status.HTTP_201_CREATED)
async def upload_csv(
    file: UploadFile = File(...),
    column_mapping: Optional[str] = Form(None),
    run_predictions: bool = Form(True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_MANAGER)),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files (.csv) are supported.")

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB.",
        )

    mapping_dict = None
    if column_mapping:
        try:
            mapping_dict = json.loads(column_mapping)
            if not isinstance(mapping_dict, dict):
                raise ValueError("column_mapping must be a JSON object")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid column_mapping JSON: {e}")

    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    try:
        imp = import_csv_tickets(
            db=db,
            org=org,
            actor=current_user,
            filename=file.filename,
            content_bytes=content,
            column_mapping=mapping_dict,
            run_predictions=run_predictions,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return ImportResponse.model_validate(imp)


@router.get("", response_model=list[ImportResponse])
def list_imports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(DatasetImport)
        .filter(DatasetImport.organization_id == current_user.organization_id)
        .order_by(DatasetImport.created_at.desc())
        .all()
    )
    return [ImportResponse.model_validate(r) for r in rows]


@router.get("/{import_id}", response_model=ImportResponse)
def get_import(
    import_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    imp = (
        db.query(DatasetImport)
        .filter(
            DatasetImport.id == import_id,
            DatasetImport.organization_id == current_user.organization_id,
        )
        .first()
    )
    if not imp:
        raise HTTPException(status_code=404, detail="Import record not found")
    return ImportResponse.model_validate(imp)


@router.get("/{import_id}/errors", response_model=list[ImportErrorResponse])
def get_import_errors(
    import_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    imp = (
        db.query(DatasetImport)
        .filter(
            DatasetImport.id == import_id,
            DatasetImport.organization_id == current_user.organization_id,
        )
        .first()
    )
    if not imp:
        raise HTTPException(status_code=404, detail="Import record not found")

    errors = (
        db.query(ImportErrorRecord)
        .filter(ImportErrorRecord.import_id == imp.id)
        .order_by(ImportErrorRecord.row_number.asc())
        .all()
    )
    return [ImportErrorResponse.model_validate(e) for e in errors]
