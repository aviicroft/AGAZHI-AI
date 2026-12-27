"""Indicator verification and cross-case correlation API routes."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.correlation_agent import CorrelationAgent
from app.database import get_db
from app.models import Case, CorrelationMatch, Indicator
from app.schemas import (
    CorrelationDecisionRequest,
    CorrelationMatchOut,
    IndicatorOut,
    IndicatorUpdate,
)
from app.security import verify_investigator_key
from app.services.audit_service import log_audit

router = APIRouter(tags=["Indicators & Correlation"], dependencies=[Depends(verify_investigator_key)])
_correlator = CorrelationAgent()


@router.get("/api/indicators", response_model=list[IndicatorOut])
def list_indicators(
    case_id: int | None = Query(default=None),
    conversation_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Indicator]:
    q = db.query(Indicator)
    if case_id is not None:
        q = q.filter(Indicator.case_id == case_id)
    if conversation_id is not None:
        q = q.filter(Indicator.conversation_id == conversation_id)
    return q.order_by(Indicator.id.desc()).all()


@router.patch("/api/indicators/{indicator_id}", response_model=IndicatorOut)
def update_indicator(
    indicator_id: int,
    payload: IndicatorUpdate,
    db: Session = Depends(get_db),
) -> Indicator:
    ind = db.query(Indicator).filter(Indicator.id == indicator_id).first()
    if not ind:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Indicator not found.")

    changes: dict[str, str] = {}
    if payload.verification_status is not None:
        ind.verification_status = payload.verification_status
        changes["verification_status"] = payload.verification_status
    if payload.classification is not None:
        ind.classification = payload.classification
        changes["classification"] = payload.classification
    if payload.notes is not None:
        ind.notes = payload.notes
        changes["notes"] = payload.notes

    db.commit()
    db.refresh(ind)

    log_audit(
        db,
        actor="investigator",
        action="indicator_updated",
        case_id=ind.case_id,
        conversation_id=ind.conversation_id,
        details={"indicator_id": ind.id, "actor_name": payload.actor_name, "changes": changes},
    )
    return ind


@router.get("/api/correlation/{case_id}")
def get_correlation(case_id: int, db: Session = Depends(get_db)) -> dict:
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found.")

    _correlator.correlate_case(db, case_id)
    matches = (
        db.query(CorrelationMatch)
        .filter((CorrelationMatch.source_case_id == case_id) | (CorrelationMatch.target_case_id == case_id))
        .order_by(CorrelationMatch.match_type, CorrelationMatch.id.desc())
        .all()
    )
    return {
        "case_id": case.id,
        "case_ref": case.case_ref,
        "disclaimer": (
            "Cross-case correlations are investigative leads only. "
            "Never conclude same person without lawful corroboration and investigator approval."
        ),
        "exact_matches": [CorrelationMatchOut.model_validate(m) for m in matches if m.match_type == "exact"],
        "weak_similarity_matches": [
            CorrelationMatchOut.model_validate(m) for m in matches if m.match_type == "weak_similarity"
        ],
    }


@router.post("/api/correlation/{match_id}/decision", response_model=CorrelationMatchOut)
def decide_correlation(
    match_id: int,
    payload: CorrelationDecisionRequest,
    db: Session = Depends(get_db),
) -> CorrelationMatch:
    match = db.query(CorrelationMatch).filter(CorrelationMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Correlation match not found.")

    match.status = payload.decision
    match.reviewed_by = payload.reviewed_by
    match.decision_note = payload.note
    match.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(match)

    log_audit(
        db,
        actor="investigator",
        action=f"correlation_{payload.decision.lower()}",
        case_id=match.source_case_id,
        details={
            "match_id": match.id,
            "target_case_id": match.target_case_id,
            "indicator_type": match.indicator_type,
            "match_type": match.match_type,
            "reviewed_by": payload.reviewed_by,
            "note": payload.note,
        },
    )
    return match
