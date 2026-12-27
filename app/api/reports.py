"""Evidence vault export and PDF/CSV/XLSX report generation API routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Conversation, EvidenceExport
from app.schemas import EvidenceExportOut
from app.security import resolve_safe_storage_path, verify_investigator_key
from app.services.evidence_service import export_conversation_evidence
from app.services.report_service import generate_csv_report, generate_pdf_report, generate_xlsx_report

router = APIRouter(tags=["Evidence & Reports"], dependencies=[Depends(verify_investigator_key)])


@router.post("/api/evidence/{conversation_id}/export", response_model=EvidenceExportOut)
def export_evidence(conversation_id: int, db: Session = Depends(get_db)) -> EvidenceExport:
    convo = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not convo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return export_conversation_evidence(db, conversation_id, exported_by="investigator")


@router.get("/api/evidence/{conversation_id}/exports", response_model=list[EvidenceExportOut])
def list_evidence_exports(conversation_id: int, db: Session = Depends(get_db)) -> list[EvidenceExport]:
    return (
        db.query(EvidenceExport)
        .filter(EvidenceExport.conversation_id == conversation_id)
        .order_by(EvidenceExport.id.desc())
        .all()
    )


@router.post("/api/reports/{case_id}/pdf")
def export_pdf_report(case_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return generate_pdf_report(db, case_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/api/reports/{case_id}/csv")
def export_csv_report(case_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return generate_csv_report(db, case_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/api/reports/{case_id}/xlsx")
def export_xlsx_report(case_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return generate_xlsx_report(db, case_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/api/files/download")
def download_generated_file(path: str = Query(..., description="Absolute path returned by export/report endpoint")) -> FileResponse:
    safe_path = resolve_safe_storage_path(path)
    return FileResponse(path=safe_path, filename=safe_path.name)
