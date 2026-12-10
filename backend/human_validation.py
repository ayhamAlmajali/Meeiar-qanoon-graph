from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

ALLOWED_VALIDATION_STATUSES = {
    "NEEDS_LEGAL_REVIEW": "\u0628\u062d\u0627\u062c\u0629 \u0644\u0645\u0631\u0627\u062c\u0639\u0629 \u0642\u0627\u0646\u0648\u0646\u064a\u0629 \u0628\u0634\u0631\u064a\u0629",
    "APPROVED_BY_LEGAL": "\u0645\u0639\u062a\u0645\u062f \u0645\u0646 \u0645\u062e\u062a\u0635 \u0642\u0627\u0646\u0648\u0646\u064a",
    "LEGAL_RESERVATION": "\u0645\u0644\u062d\u0648\u0638\u0629 / \u062a\u062d\u0641\u0638 \u0642\u0627\u0646\u0648\u0646\u064a",
}


def build_initial_legal_validation(
    actual_conflicts: int,
    overlapping_provisions: int,
    has_amendments: bool = False,
) -> Dict[str, Any]:
    if actual_conflicts > 0:
        status = "NEEDS_LEGAL_REVIEW"
        reason = (
            f"\u062a\u0645 \u0631\u0635\u062f ({actual_conflicts}) \u062a\u0639\u0627\u0631\u0636 \u0642\u0627\u0646\u0648\u0646\u064a \u0641\u0639\u0644\u064a \u064a\u062a\u0637\u0644\u0628 \u062a\u062f\u0642\u064a\u0642 \u0645\u062e\u062a\u0635 \u0642\u0627\u0646\u0648\u0646\u064a \u0642\u0628\u0644 \u0627\u0644\u0627\u0639\u062a\u0645\u0627\u062f."
        )
    elif has_amendments or overlapping_provisions > 0:
        status = "NEEDS_LEGAL_REVIEW"
        reason = (
            "\u0648\u062c\u0648\u062f \u062a\u062f\u0627\u062e\u0644 \u0645\u0648\u0636\u0648\u0639\u064a \u0623\u0648 \u0639\u0644\u0627\u0642\u0627\u062a \u062a\u0639\u062f\u064a\u0644 \u0645\u0631\u062a\u0628\u0637\u0629 \u064a\u0633\u062a\u062f\u0639\u064a \u0627\u0644\u062a\u062d\u0642\u0642 \u0627\u0644\u0628\u0634\u0631\u064a \u0645\u0646 \u0645\u0646\u0637\u0648\u0642 \u0627\u0644\u0646\u0635."
        )
    else:
        status = "NEEDS_LEGAL_REVIEW"
        reason = "\u0627\u0644\u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0622\u0644\u064a \u0627\u0633\u062a\u0631\u0634\u0627\u062f\u064a \u0648\u064a\u062e\u0636\u0639 \u0644\u0644\u0645\u0631\u0627\u062c\u0639\u0629 \u0627\u0644\u0642\u0627\u0646\u0648\u0646\u064a\u0629 \u0627\u0644\u0628\u0634\u0631\u064a\u0629."

    return {
        "validation_status": status,
        "status_label_ar": ALLOWED_VALIDATION_STATUSES[status],
        "reviewer_name": None,
        "reviewer_role": None,
        "notes_ar": reason,
        "validated_at": None,
        "audit_trail": [],
    }


def record_human_legal_validation(
    validation_status: str,
    reviewer_name: str,
    notes_ar: str = "",
    reviewer_role: str = "\u0645\u062d\u0644\u0644 / \u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a",
    existing_trail: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    norm_status = (validation_status or "").strip().upper()
    if norm_status not in ALLOWED_VALIDATION_STATUSES:
        raise ValueError(f"Unsupported validation_status: {validation_status}")
    clean_reviewer = (reviewer_name or "").strip()
    if not clean_reviewer:
        raise ValueError("reviewer_name is required for human legal validation")

    now_iso = datetime.now(timezone.utc).isoformat()
    entry = {
        "validation_status": norm_status,
        "status_label_ar": ALLOWED_VALIDATION_STATUSES[norm_status],
        "reviewer_name": clean_reviewer,
        "reviewer_role": (reviewer_role or "").strip() or "\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a",
        "notes_ar": (notes_ar or "").strip(),
        "validated_at": now_iso,
    }
    trail = list(existing_trail or []) + [entry]
    return {
        **entry,
        "audit_trail": trail,
    }
