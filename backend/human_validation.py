import hashlib
import hmac
import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ALLOWED_VALIDATION_STATUSES = {
    "NEEDS_LEGAL_REVIEW": "\u0628\u062d\u0627\u062c\u0629 \u0644\u0645\u0631\u0627\u062c\u0639\u0629 \u0642\u0627\u0646\u0648\u0646\u064a\u0629 \u0628\u0634\u0631\u064a\u0629",
    "APPROVED_BY_LEGAL": "\u0645\u0639\u062a\u0645\u062f \u0645\u0646 \u0645\u062e\u062a\u0635 \u0642\u0627\u0646\u0648\u0646\u064a",
    "LEGAL_RESERVATION": "\u0645\u0644\u062d\u0648\u0638\u0629 / \u062a\u062d\u0641\u0638 \u0642\u0627\u0646\u0648\u0646\u064a",
}

_DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "human_validation.db"


def _get_db_path(db_path: Optional[str | Path] = None) -> Path:
    if db_path:
        target = Path(db_path)
    else:
        env_val = os.environ.get("MEEIAR_VALIDATION_DB_PATH", "").strip()
        target = Path(env_val) if env_val else _DEFAULT_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def _connect_db(db_path: Optional[str | Path] = None) -> sqlite3.Connection:
    conn = sqlite3.connect(str(_get_db_path(db_path)))
    conn.row_factory = sqlite3.Row
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_sessions (
                audit_id TEXT PRIMARY KEY,
                mode TEXT NOT NULL DEFAULT 'contract',
                clause_hash TEXT NOT NULL DEFAULT '',
                compliance_status TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS validation_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                audit_id TEXT NOT NULL,
                validation_status TEXT NOT NULL,
                status_label_ar TEXT NOT NULL,
                reviewer_id TEXT NOT NULL,
                reviewer_name TEXT NOT NULL,
                reviewer_role TEXT NOT NULL,
                notes_ar TEXT NOT NULL,
                previous_decision TEXT,
                new_decision TEXT NOT NULL,
                validated_at TEXT NOT NULL,
                FOREIGN KEY (audit_id) REFERENCES audit_sessions(audit_id)
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_validation_entries_audit_id
            ON validation_entries(audit_id, id)
            """
        )
    return conn


def register_audit_session(
    mode: str,
    clause_text: str,
    compliance_status: str = "",
    db_path: Optional[str | Path] = None,
) -> str:
    audit_id = f"aud_{uuid.uuid4().hex[:16]}"
    clause_hash = hashlib.sha256((clause_text or "").encode("utf-8")).hexdigest()
    now_iso = datetime.now(timezone.utc).isoformat()
    conn = _connect_db(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO audit_sessions (audit_id, mode, clause_hash, compliance_status, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (audit_id, mode or "contract", clause_hash, compliance_status or "", now_iso),
            )
    finally:
        conn.close()
    return audit_id


def ensure_audit_session(
    audit_id: Optional[str],
    db_path: Optional[str | Path] = None,
) -> str:
    clean_id = (audit_id or "").strip()
    now_iso = datetime.now(timezone.utc).isoformat()
    conn = _connect_db(db_path)
    try:
        if clean_id:
            row = conn.execute(
                "SELECT audit_id FROM audit_sessions WHERE audit_id = ?",
                (clean_id,),
            ).fetchone()
            if row:
                return str(row["audit_id"])
            with conn:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO audit_sessions (audit_id, mode, clause_hash, compliance_status, created_at)
                    VALUES (?, 'contract', '', '', ?)
                    """,
                    (clean_id, now_iso),
                )
            return clean_id
        generated = f"aud_{uuid.uuid4().hex[:16]}"
        with conn:
            conn.execute(
                """
                INSERT INTO audit_sessions (audit_id, mode, clause_hash, compliance_status, created_at)
                VALUES (?, 'contract', '', '', ?)
                """,
                (generated, now_iso),
            )
        return generated
    finally:
        conn.close()


def _parse_configured_reviewers() -> Dict[str, Dict[str, str]]:
    """Parse MEEIAR_REVIEWER_TOKENS env var (format: 'token:reviewer_id:name:role;...')
    or MEEIAR_LEGAL_REVIEWER_TOKEN for single-token setups.
    """
    configured: Dict[str, Dict[str, str]] = {}
    raw_multi = os.environ.get("MEEIAR_REVIEWER_TOKENS", "").strip()
    if raw_multi:
        for part in raw_multi.split(";"):
            part = part.strip()
            if not part:
                continue
            pieces = [p.strip() for p in part.split(":")]
            if len(pieces) >= 2 and pieces[0]:
                token = pieces[0]
                rev_id = pieces[1] or f"rev_{hashlib.sha256(token.encode()).hexdigest()[:8]}"
                rev_name = pieces[2] if len(pieces) >= 3 and pieces[2] else rev_id
                rev_role = pieces[3] if len(pieces) >= 4 and pieces[3] else "\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a"
                configured[token] = {
                    "reviewer_id": rev_id,
                    "reviewer_name": rev_name,
                    "reviewer_role": rev_role,
                }
    single_token = os.environ.get("MEEIAR_LEGAL_REVIEWER_TOKEN", "").strip()
    if single_token:
        configured[single_token] = {
            "reviewer_id": "rev_authorized_legal",
            "reviewer_name": os.environ.get("MEEIAR_LEGAL_REVIEWER_NAME", "\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a \u0645\u0639\u062a\u0645\u062f").strip(),
            "reviewer_role": os.environ.get("MEEIAR_LEGAL_REVIEWER_ROLE", "\u0645\u062f\u0642\u0642 \u062a\u0634\u0631\u064a\u0639\u064a").strip(),
        }
    return configured


def authenticate_reviewer(
    reviewer_token: Optional[str],
    requested_name: str = "",
    requested_role: str = "",
    require_for_approval: bool = True,
) -> Tuple[bool, Optional[Dict[str, str]], str]:
    """Authenticate reviewer credentials.
    Returns (is_authenticated, identity_dict, error_message).
    """
    token = (reviewer_token or "").strip()
    configured = _parse_configured_reviewers()

    if configured:
        if not token:
            return False, None, "??? ?????? ??????? ????? ?????? ?? ?????? ?????????."
        for secret, identity in configured.items():
            if hmac.compare_digest(token, secret):
                final_name = identity["reviewer_name"]
                if requested_name.strip() and requested_name.strip() != final_name:
                    return False, None, "??? ??????? ?? ????? ???? ??? ???????? ???????."
                return (
                    True,
                    {
                        "reviewer_id": identity["reviewer_id"],
                        "reviewer_name": final_name,
                        "reviewer_role": (requested_role or "").strip() or identity["reviewer_role"],
                        "authenticated": True,
                    },
                    "",
                )
        return False, None, "??? ?????? ??????? ??? ????."

    # Fallback dev/local token when explicit env tokens are not configured
    dev_token = os.environ.get("MEEIAR_DEV_REVIEWER_TOKEN", "MEEIAR-LEGAL-AUTH-2026")
    if token and hmac.compare_digest(token, dev_token):
        clean_name = (requested_name or "").strip()
        if len(clean_name) < 2:
            return False, None, "??? ??????? ????? ??? ????????."
        rev_id = f"rev_{hashlib.sha256(clean_name.encode('utf-8')).hexdigest()[:10]}"
        return (
            True,
            {
                "reviewer_id": rev_id,
                "reviewer_name": clean_name,
                "reviewer_role": (requested_role or "").strip() or "\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a",
                "authenticated": True,
            },
            "",
        )

    if require_for_approval:
        return False, None, "????? ???????? ???????? (APPROVED_BY_LEGAL) ?????? ????? ????? (reviewer_token)."

    return False, None, "?? ??? ????? ??? ?????? ???? ???????."


def get_audit_validation_trail(
    audit_id: str,
    db_path: Optional[str | Path] = None,
) -> List[Dict[str, Any]]:
    clean_id = (audit_id or "").strip()
    if not clean_id:
        return []
    conn = _connect_db(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, audit_id, validation_status, status_label_ar, reviewer_id,
                   reviewer_name, reviewer_role, notes_ar, previous_decision,
                   new_decision, validated_at
            FROM validation_entries
            WHERE audit_id = ?
            ORDER BY id ASC
            """,
            (clean_id,),
        ).fetchall()
        trail: List[Dict[str, Any]] = []
        for r in rows:
            entry: Dict[str, Any] = {
                "id": r["id"],
                "audit_id": r["audit_id"],
                "validation_status": r["validation_status"],
                "status_label_ar": r["status_label_ar"],
                "reviewer_id": r["reviewer_id"],
                "reviewer_name": r["reviewer_name"],
                "reviewer_role": r["reviewer_role"],
                "notes_ar": r["notes_ar"],
                "validated_at": r["validated_at"],
            }
            if r["previous_decision"]:
                entry["previous_decision"] = r["previous_decision"]
            if r["new_decision"]:
                entry["new_decision"] = r["new_decision"]
            trail.append(entry)
        return trail
    finally:
        conn.close()


def build_initial_legal_validation(
    actual_conflicts: int,
    overlapping_provisions: int,
    has_amendments: bool = False,
    audit_id: Optional[str] = None,
    db_path: Optional[str | Path] = None,
) -> Dict[str, Any]:
    if actual_conflicts > 0:
        status = "NEEDS_LEGAL_REVIEW"
        reason = (
            f"\u062a\u0645 \u0631\u0635\u062f ({actual_conflicts}) \u062a\u0639\u0627\u0631\u0636 \u0642\u0627\u0646\u0648\u0646\u064a \u0641\u0639\u0644\u064a \u064a\u062a\u0637\u0644\u0628 \u062a\u062f\u0642\u064a\u0642 \u0645\u062e\u062a\u0635 \u0642\u0627\u0646\u0648\u0646\u064a \u0642\u0628\u0644 \u0627\u0644\u0627\u0639\u062a\u0645\u0627\u062f."
        )
    elif has_amendments or overlapping_provisions > 0:
        status = "NEEDS_LEGAL_REVIEW"
        reason = (
            "\u0648\u062c\u0648\u062f \u062a\u062f\u0627\u062e\u0644 \u0645\u0648\u0636\u0648\u0639\u064a \u0623\u0648 \u0639\u0644\u0627\u0642\u0627\u062a \u062a\u0639\u062f\u064a\u0644 \u0645\u0631\u062a\u0628\u0637\u0629 \u064a\u0633\u062a\u062f\u0639\u064a \u0627\u0644\u062a\u062d\u0642\u0642 \u0627\u0644\u0628\u0634\u0631\u064a \u0645\u0646 \u0645\u0646\u0637\u0642 \u0627\u0644\u0646\u0635."
        )
    else:
        status = "NEEDS_LEGAL_REVIEW"
        reason = "\u0627\u0644\u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0622\u0644\u064a \u0627\u0633\u062a\u0631\u0634\u0627\u062f\u064a \u0648\u064a\u062e\u0636\u0639 \u0644\u0644\u0645\u0631\u0627\u062c\u0639\u0629 \u0627\u0644\u0642\u0627\u0646\u0648\u0646\u064a\u0629 \u0627\u0644\u0628\u0634\u0631\u064a\u0629."

    resolved_audit_id = (audit_id or "").strip() or None
    trail = get_audit_validation_trail(resolved_audit_id, db_path=db_path) if resolved_audit_id else []
    latest = trail[-1] if trail else None

    return {
        "audit_id": resolved_audit_id,
        "validation_status": latest["validation_status"] if latest else status,
        "status_label_ar": latest["status_label_ar"] if latest else ALLOWED_VALIDATION_STATUSES[status],
        "reviewer_id": latest["reviewer_id"] if latest else None,
        "reviewer_name": latest["reviewer_name"] if latest else None,
        "reviewer_role": latest["reviewer_role"] if latest else None,
        "notes_ar": latest["notes_ar"] if latest else reason,
        "validated_at": latest["validated_at"] if latest else None,
        "authenticated": bool(latest),
        "audit_trail": trail,
    }


def record_human_legal_validation(
    validation_status: str,
    reviewer_name: str,
    notes_ar: str = "",
    reviewer_role: str = "\u0645\u062d\u0644\u0644 / \u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a",
    existing_trail: Optional[List[Dict[str, Any]]] = None,
    audit_id: Optional[str] = None,
    reviewer_token: Optional[str] = None,
    db_path: Optional[str | Path] = None,
) -> Dict[str, Any]:
    norm_status = (validation_status or "").strip().upper()
    if norm_status not in ALLOWED_VALIDATION_STATUSES:
        raise ValueError(f"Unsupported validation_status: {validation_status}")

    is_auth, identity, auth_err = authenticate_reviewer(
        reviewer_token=reviewer_token,
        requested_name=reviewer_name,
        requested_role=reviewer_role,
        require_for_approval=(norm_status == "APPROVED_BY_LEGAL"),
    )
    if not is_auth or not identity:
        raise PermissionError(auth_err or "Authentication failed for legal reviewer.")

    resolved_audit_id = ensure_audit_session(audit_id, db_path=db_path)
    persisted_trail = get_audit_validation_trail(resolved_audit_id, db_path=db_path)
    previous_decision = persisted_trail[-1]["validation_status"] if persisted_trail else "NEEDS_LEGAL_REVIEW"
    now_iso = datetime.now(timezone.utc).isoformat()
    clean_notes = (notes_ar or "").strip()

    conn = _connect_db(db_path)
    try:
        with conn:
            cur = conn.execute(
                """
                INSERT INTO validation_entries (
                    audit_id, validation_status, status_label_ar, reviewer_id,
                    reviewer_name, reviewer_role, notes_ar, previous_decision,
                    new_decision, validated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    resolved_audit_id,
                    norm_status,
                    ALLOWED_VALIDATION_STATUSES[norm_status],
                    identity["reviewer_id"],
                    identity["reviewer_name"],
                    identity["reviewer_role"],
                    clean_notes,
                    previous_decision,
                    norm_status,
                    now_iso,
                ),
            )
            entry_id = cur.lastrowid
    finally:
        conn.close()

    updated_trail = get_audit_validation_trail(resolved_audit_id, db_path=db_path)
    latest_entry: Dict[str, Any] = {
        "id": entry_id,
        "audit_id": resolved_audit_id,
        "validation_status": norm_status,
        "status_label_ar": ALLOWED_VALIDATION_STATUSES[norm_status],
        "reviewer_id": identity["reviewer_id"],
        "reviewer_name": identity["reviewer_name"],
        "reviewer_role": identity["reviewer_role"],
        "notes_ar": clean_notes,
        "previous_decision": previous_decision,
        "new_decision": norm_status,
        "validated_at": now_iso,
    }
    return {
        **latest_entry,
        "authenticated": True,
        "audit_trail": updated_trail,
    }
