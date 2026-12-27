"""Case management API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Case, Finding
from app.schemas import CaseCreate, CaseOut, FindingOut
from app.security import verify_investigator_key
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/cases", tags=["Cases"], dependencies=[Depends(verify_investigator_key)])


@router.post("", response_model=CaseOut, status_code=status.HTTP_201_CREATED)
def create_case(payload: CaseCreate, db: Session = Depends(get_db)) -> Case:
    existing = db.query(Case).filter(Case.case_ref == payload.case_ref.strip()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Case ref '{payload.case_ref}' already exists.")

    case = Case(
        case_ref=payload.case_ref.strip(),
        crime_category=payload.crime_category.strip(),
        background=payload.background.strip(),
    )
    db.add(case)
    db.commit()
    db.refresh(case)

    log_audit(
        db,
        actor="investigator",
        action="case_created",
        case_id=case.id,
        details={"case_ref": case.case_ref, "crime_category": case.crime_category},
    )
    return case


@router.get("", response_model=list[CaseOut])
def list_cases(db: Session = Depends(get_db)) -> list[Case]:
    return db.query(Case).order_by(Case.id.desc()).all()


@router.get("/{case_id}", response_model=CaseOut)
def get_case(case_id: int, db: Session = Depends(get_db)) -> Case:
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")
    return case


@router.get("/{case_id}/findings", response_model=list[FindingOut])
def list_case_findings(case_id: int, db: Session = Depends(get_db)) -> list[Finding]:
    return db.query(Finding).filter(Finding.case_id == case_id).order_by(Finding.id.desc()).all()
