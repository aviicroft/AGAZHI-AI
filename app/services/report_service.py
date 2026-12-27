"""Report generation service: PDF (ReportLab), CSV, and XLSX (openpyxl)."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.agents.profiling_agent import ProfilingAgent
from app.config import settings
from app.models import (
    Case,
    Conversation,
    CorrelationMatch,
    EvidenceExport,
    Finding,
    Indicator,
    Message,
)
from app.security import sanitize_filename
from app.services.audit_service import log_audit
from app.services.evidence_service import export_conversation_evidence

_profiler = ProfilingAgent()


def _ensure_evidence_hashes(db: Session, case_id: int) -> list[EvidenceExport]:
    exports = (
        db.query(EvidenceExport)
        .filter(EvidenceExport.case_id == case_id)
        .order_by(EvidenceExport.id.desc())
        .all()
    )
    if exports:
        return exports

    # Auto-export evidence snapshots for conversations that have none yet so reports always cite SHA-256
    convos = db.query(Conversation).filter(Conversation.case_id == case_id).all()
    created: list[EvidenceExport] = []
    for convo in convos:
        created.append(export_conversation_evidence(db, convo.id, exported_by="system_report_bundle"))
    return created


def _gather_case_data(db: Session, case_id: int) -> dict[str, Any]:
    case = db.query(Case).filter(Case.id == case_id).first()
    if not case:
        raise ValueError(f"Case {case_id} not found")
    convos = db.query(Conversation).filter(Conversation.case_id == case_id).order_by(Conversation.id).all()
    messages = (
        db.query(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .filter(Conversation.case_id == case_id)
        .order_by(Message.timestamp, Message.id)
        .all()
    )
    indicators = db.query(Indicator).filter(Indicator.case_id == case_id).order_by(Indicator.id).all()
    findings = db.query(Finding).filter(Finding.case_id == case_id).order_by(Finding.id).all()
    correlations = (
        db.query(CorrelationMatch)
        .filter((CorrelationMatch.source_case_id == case_id) | (CorrelationMatch.target_case_id == case_id))
        .order_by(CorrelationMatch.id)
        .all()
    )
    evidence_exports = _ensure_evidence_hashes(db, case_id)
    profiles = [_profiler.build_profile(db, c.id) for c in convos]
    return {
        "case": case,
        "conversations": convos,
        "messages": messages,
        "indicators": indicators,
        "findings": findings,
        "correlations": correlations,
        "evidence_exports": evidence_exports,
        "profiles": profiles,
    }


def _esc(text: Any) -> str:
    return (
        str(text if text is not None else "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def generate_pdf_report(db: Session, case_id: int, actor: str = "investigator") -> dict[str, Any]:
    """Generate a comprehensive court-ready-style investigative lead PDF with evidence SHA-256."""
    settings.ensure_dirs()
    data = _gather_case_data(db, case_id)
    case: Case = data["case"]
    ts_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_name = sanitize_filename(f"report_{case.case_ref}_{ts_tag}.pdf")
    file_path = settings.reports_dir / file_name

    doc = SimpleDocTemplate(
        str(file_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleDark", parent=styles["Title"], textColor=colors.HexColor("#0f172a"), fontSize=18)
    h2_style = ParagraphStyle("H2Dark", parent=styles["Heading2"], textColor=colors.HexColor("#1e3a5f"), fontSize=12, spaceBefore=10)
    small_style = ParagraphStyle("SmallText", parent=styles["Normal"], fontSize=8.5, leading=11)
    notice_style = ParagraphStyle(
        "Notice",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#92400e"),
        backColor=colors.HexColor("#fef3c7"),
        borderPadding=6,
    )

    story: list[Any] = []
    story.append(Paragraph("AGAZHI AI — Investigative Lead Report", title_style))
    story.append(
        Paragraph(
            f"Generated UTC: {datetime.now(timezone.utc).isoformat()} | Case Ref: <b>{_esc(case.case_ref)}</b>",
            small_style,
        )
    )
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "NOTICE: AI inferences, fraud classifications, and cross-case account associations are "
            "investigative leads only — NOT conclusive identification. Raw conversation records are "
            "preserved separately in hashed evidence vault JSON exports.",
            notice_style,
        )
    )
    story.append(Spacer(1, 8))

    # 1. Case Info
    story.append(Paragraph("1. Case Information", h2_style))
    case_rows = [
        ["Case Reference", _esc(case.case_ref)],
        ["Crime Category (Intake)", _esc(case.crime_category)],
        ["Created At (UTC)", case.created_at.isoformat()],
        ["Background", _esc(case.background or "—")],
    ]
    t = Table(case_rows, colWidths=[48 * mm, 130 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e2e8f0")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(t)

    # 2. Platforms & Accounts
    story.append(Paragraph("2. Platforms & Monitored Accounts", h2_style))
    convo_rows = [["Conv ID", "Platform", "Account Identifier", "Status", "AI Stopped", "Website URL"]]
    for c in data["conversations"]:
        convo_rows.append(
            [
                str(c.id),
                _esc(c.platform),
                _esc(c.account_identifier),
                _esc(c.status),
                "Yes" if c.ai_stopped else "No",
                _esc(c.website_url or "—"),
            ]
        )
    if len(convo_rows) == 1:
        convo_rows.append(["—", "No conversations recorded", "", "", "", ""])
    ct = Table(convo_rows, colWidths=[16 * mm, 24 * mm, 44 * mm, 30 * mm, 20 * mm, 44 * mm], repeatRows=1)
    ct.setStyle(_header_table_style())
    story.append(ct)

    # 3. Suggested Fraud Classification & Profiles
    story.append(Paragraph("3. AI Profiling Summary (Investigative Leads)", h2_style))
    for prof in data["profiles"]:
        sugg = prof["suggested_fraud_classification"]
        story.append(
            Paragraph(
                f"<b>Conversation #{prof['conversation_id']} ({_esc(prof['platform'])})</b> — "
                f"Suggested Fraud Classification: <b>{_esc(sugg['label'])}</b><br/>"
                f"Basis: {_esc(sugg['basis'])}<br/>"
                f"Messages: {prof['message_stats']['total']} total "
                f"({prof['message_stats']['incoming']} incoming / {prof['message_stats']['outgoing']} outgoing, "
                f"{prof['message_stats']['failed_deliveries']} failed)",
                small_style,
            )
        )
        story.append(Spacer(1, 3))

    # 4. Extracted Indicators with Source Message Links
    story.append(Paragraph("4. Extracted Indicators (Linked to Source Messages)", h2_style))
    ind_rows = [["ID", "Type", "Value", "Src Msg", "Class.", "Status"]]
    for ind in data["indicators"]:
        ind_rows.append(
            [
                str(ind.id),
                _esc(ind.indicator_type),
                _esc(ind.value)[:48],
                str(ind.source_message_id or "—"),
                _esc(ind.classification),
                _esc(ind.verification_status),
            ]
        )
    if len(ind_rows) == 1:
        ind_rows.append(["—", "—", "No indicators extracted", "—", "—", "—"])
    it = Table(ind_rows, colWidths=[12 * mm, 20 * mm, 76 * mm, 18 * mm, 24 * mm, 28 * mm], repeatRows=1)
    it.setStyle(_header_table_style())
    story.append(it)

    # 5. Cross-Case Correlations
    story.append(Paragraph("5. Correlated Accounts & Cross-Case Leads", h2_style))
    corr_rows = [["Match", "Cases", "Type", "Source -> Target", "Match Kind", "Approval"]]
    for cm in data["correlations"]:
        corr_rows.append(
            [
                str(cm.id),
                f"{cm.source_case_id} <-> {cm.target_case_id}",
                _esc(cm.indicator_type),
                _esc(f"{cm.source_value} / {cm.target_value}")[:42],
                _esc(cm.match_type),
                _esc(cm.status),
            ]
        )
    if len(corr_rows) == 1:
        corr_rows.append(["—", "—", "—", "No cross-case correlations detected", "—", "—"])
    mt = Table(corr_rows, colWidths=[14 * mm, 24 * mm, 18 * mm, 68 * mm, 30 * mm, 24 * mm], repeatRows=1)
    mt.setStyle(_header_table_style())
    story.append(mt)

    # 6. Supporting Timeline (Raw Messages Excerpt)
    story.append(Paragraph("6. Supporting Conversation Timeline (Raw Records)", h2_style))
    msg_rows = [["Msg ID", "Conv", "Dir/Role", "Timestamp", "Content (excerpt)"]]
    for m in data["messages"][:40]:
        msg_rows.append(
            [
                str(m.id),
                str(m.conversation_id),
                f"{m.direction}/{m.sender_role}",
                m.timestamp.strftime("%Y-%m-%d %H:%M"),
                _esc(m.content[:110]),
            ]
        )
    if len(msg_rows) == 1:
        msg_rows.append(["—", "—", "—", "—", "No messages recorded"])
    msgt = Table(msg_rows, colWidths=[14 * mm, 12 * mm, 28 * mm, 30 * mm, 94 * mm], repeatRows=1)
    msgt.setStyle(_header_table_style())
    story.append(msgt)

    # 7. Unverified Info & Contradictions / Recommended Follow-up
    story.append(Paragraph("7. Unverified Claims, Contradictions & Recommended Follow-Up", h2_style))
    unverified = [i for i in data["indicators"] if i.verification_status == "PENDING" or i.classification in {"claim", "inference"}]
    story.append(
        Paragraph(
            f"<b>Unverified indicators pending human review:</b> {len(unverified)} "
            f"(treat claims and AI inferences as uncorroborated until lawfully verified).",
            small_style,
        )
    )
    for f in data["findings"][:20]:
        story.append(Paragraph(f"• [{_esc(f.finding_type)} / {_esc(f.severity)}] {_esc(f.content)}", small_style))
    follow_ups: list[str] = []
    for p in data["profiles"]:
        follow_ups.extend(p.get("unresolved_questions", []))
    for q in dict.fromkeys(follow_ups):
        story.append(Paragraph(f"• Follow-up: {_esc(q)}", small_style))

    # 8. Evidence Integrity Hashes (SHA-256)
    story.append(Paragraph("8. Evidence Vault Integrity References (SHA-256)", h2_style))
    ev_rows = [["Export ID", "Conv", "File Name", "SHA-256 Digest"]]
    for ev in data["evidence_exports"]:
        ev_rows.append([str(ev.id), str(ev.conversation_id), _esc(ev.file_name)[:34], ev.sha256_hash])
    evt = Table(ev_rows, colWidths=[18 * mm, 12 * mm, 56 * mm, 92 * mm], repeatRows=1)
    evt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("FONTSIZE", (0, 0), (-1, -1), 6.5),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(evt)

    doc.build(story)

    log_audit(
        db,
        actor=actor,
        action="pdf_report_generated",
        case_id=case.id,
        details={
            "file_name": file_name,
            "evidence_sha256_refs": [ev.sha256_hash for ev in data["evidence_exports"]],
        },
    )
    return {
        "case_id": case.id,
        "case_ref": case.case_ref,
        "file_name": file_name,
        "file_path": str(file_path),
        "evidence_sha256_refs": [
            {"export_id": ev.id, "conversation_id": ev.conversation_id, "sha256_hash": ev.sha256_hash}
            for ev in data["evidence_exports"]
        ],
    }


def generate_csv_report(db: Session, case_id: int, actor: str = "investigator") -> dict[str, Any]:
    """Generate structured CSV intelligence export including SHA-256 evidence references."""
    settings.ensure_dirs()
    data = _gather_case_data(db, case_id)
    case: Case = data["case"]
    ts_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_name = sanitize_filename(f"report_{case.case_ref}_{ts_tag}.csv")
    file_path = settings.reports_dir / file_name

    latest_hash_by_conv = {}
    for ev in reversed(data["evidence_exports"]):
        latest_hash_by_conv[ev.conversation_id] = ev.sha256_hash

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "case_ref",
            "crime_category",
            "conversation_id",
            "indicator_id",
            "indicator_type",
            "indicator_value",
            "normalized_value",
            "source_message_id",
            "classification",
            "verification_status",
            "confidence",
            "evidence_sha256",
            "lead_notice",
        ]
    )
    for ind in data["indicators"]:
        writer.writerow(
            [
                case.case_ref,
                case.crime_category,
                ind.conversation_id or "",
                ind.id,
                ind.indicator_type,
                ind.value,
                ind.normalized_value,
                ind.source_message_id or "",
                ind.classification,
                ind.verification_status,
                ind.confidence,
                latest_hash_by_conv.get(ind.conversation_id, ""),
                "Investigative lead only - not conclusive identity",
            ]
        )

    file_path.write_text(buf.getvalue(), encoding="utf-8")

    log_audit(
        db,
        actor=actor,
        action="csv_report_generated",
        case_id=case.id,
        details={"file_name": file_name, "row_count": len(data["indicators"])},
    )
    return {
        "case_id": case.id,
        "case_ref": case.case_ref,
        "file_name": file_name,
        "file_path": str(file_path),
        "row_count": len(data["indicators"]),
        "evidence_sha256_refs": [
            {"export_id": ev.id, "conversation_id": ev.conversation_id, "sha256_hash": ev.sha256_hash}
            for ev in data["evidence_exports"]
        ],
    }


def generate_xlsx_report(db: Session, case_id: int, actor: str = "investigator") -> dict[str, Any]:
    """Generate multi-sheet Excel workbook (Indicators, Messages, Correlations, EvidenceHashes)."""
    settings.ensure_dirs()
    data = _gather_case_data(db, case_id)
    case: Case = data["case"]
    ts_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_name = sanitize_filename(f"report_{case.case_ref}_{ts_tag}.xlsx")
    file_path = settings.reports_dir / file_name

    wb = Workbook()
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    def _style_headers(ws) -> None:
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font

    ws_ind = wb.active
    ws_ind.title = "Indicators"
    ws_ind.append(["Case Ref", "Conv ID", "ID", "Type", "Value", "Normalized", "Source Msg ID", "Classification", "Status", "Confidence"])
    for ind in data["indicators"]:
        ws_ind.append([
            case.case_ref, ind.conversation_id, ind.id, ind.indicator_type, ind.value,
            ind.normalized_value, ind.source_message_id, ind.classification, ind.verification_status, ind.confidence,
        ])
    _style_headers(ws_ind)

    ws_msg = wb.create_sheet("RawMessages")
    ws_msg.append(["Msg DB ID", "Conv ID", "Direction", "Role", "Delivery Status", "Message ID", "Timestamp", "Content"])
    for m in data["messages"]:
        ws_msg.append([m.id, m.conversation_id, m.direction, m.sender_role, m.delivery_status, m.message_id, m.timestamp.isoformat(), m.content])
    _style_headers(ws_msg)

    ws_corr = wb.create_sheet("Correlations")
    ws_corr.append(["ID", "Source Case", "Target Case", "Type", "Source Value", "Target Value", "Match Type", "Status", "Reason"])
    for cm in data["correlations"]:
        ws_corr.append([cm.id, cm.source_case_id, cm.target_case_id, cm.indicator_type, cm.source_value, cm.target_value, cm.match_type, cm.status, cm.similarity_reason])
    _style_headers(ws_corr)

    ws_ev = wb.create_sheet("EvidenceHashes")
    ws_ev.append(["Export ID", "Conv ID", "File Name", "SHA-256", "Size Bytes", "Exported At"])
    for ev in data["evidence_exports"]:
        ws_ev.append([ev.id, ev.conversation_id, ev.file_name, ev.sha256_hash, ev.file_size_bytes, ev.exported_at.isoformat()])
    _style_headers(ws_ev)

    wb.save(file_path)

    log_audit(
        db,
        actor=actor,
        action="xlsx_report_generated",
        case_id=case.id,
        details={"file_name": file_name},
    )
    return {
        "case_id": case.id,
        "case_ref": case.case_ref,
        "file_name": file_name,
        "file_path": str(file_path),
        "evidence_sha256_refs": [
            {"export_id": ev.id, "conversation_id": ev.conversation_id, "sha256_hash": ev.sha256_hash}
            for ev in data["evidence_exports"]
        ],
    }


def _header_table_style() -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 3.5),
        ]
    )
