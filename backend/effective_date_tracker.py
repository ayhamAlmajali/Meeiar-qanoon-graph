import re
from datetime import date, datetime
from typing import Any, Dict, List, Optional


_ARABIC_DIACRITICS_RE = re.compile(r"[ً-ٰٟ]")
_LAW_YEAR_RE = re.compile(r"لسنة\s*(\d{4})")
_ISO_DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def normalize_legislation_status(status: Any) -> str:
    """Normalize Arabic or English legislative status strings into canonical keys:
    'repealed', 'amended', 'active', 'draft', or 'unknown'.
    """
    raw = str(status or "").strip().lower()
    if not raw:
        return "unknown"

    cleaned = _ARABIC_DIACRITICS_RE.sub("", raw)
    cleaned = (
        cleaned.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ى", "ي")
        .replace("ة", "ه")
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if any(
        tok in cleaned
        for tok in (
            "ملغي",      # ???? / ???? / ????? (??? ???????)
            "ملغاه",  # ?????
            "منسوخ",  # ?????
            "الغاء",  # ?????
            "repeal",
            "abrogat",
            "annul",
            "void",
        )
    ):
        return "repealed"

    if any(
        tok in cleaned
        for tok in (
            "معدل",      # ???? / ????? / ?????
            "تعديل",  # ?????
            "amend",
        )
    ):
        return "amended"

    if any(
        tok in cleaned
        for tok in (
            "مسوده",  # ?????
            "draft",
            "propos",
        )
    ):
        return "draft"

    if any(
        tok in cleaned
        for tok in (
            "ساري",      # ????
            "نافذ",      # ????
            "فعال",      # ????
            "active",
            "in_force",
            "in force",
            "effective",
            "valid",
        )
    ):
        return "active"

    return "unknown"


def _parse_iso_date(val: Any) -> Optional[date]:
    if not val:
        return None
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    if isinstance(val, datetime):
        return val.date()
    s = str(val).strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    m = _ISO_DATE_RE.search(s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def track_effective_date(article: Dict[str, Any], reference_date: Optional[date] = None) -> Dict[str, Any]:
    ref_dt = reference_date or date.today()
    status_raw = str(article.get("status") or "").strip()
    normalized_status = normalize_legislation_status(status_raw)
    eff_raw = article.get("effective_date")
    eff_dt = _parse_iso_date(eff_raw)

    if normalized_status == "repealed":
        validity_state = "REPEALED_OR_EXPIRED"
        is_enforceable = False
        warning_ar = (
            "تنبيه: هذه المادة ملغاة "
            "وليست سارية في الحالة الراهنة."
        )
    elif eff_dt and eff_dt > ref_dt:
        validity_state = "NOT_YET_IN_FORCE"
        is_enforceable = False
        warning_ar = (
            f"تنبيه: تاريخ نفاذ هذه المادة "
            f"({eff_dt.isoformat()}) لاحق لتاريخ الفحص ({ref_dt.isoformat()})."
        )
    elif normalized_status == "unknown" and not eff_dt:
        validity_state = "UNKNOWN"
        is_enforceable = False
        warning_ar = (
            "تنبيه: حالة سريان المادة غير معروفة (UNKNOWN) ولم يتم التحقق من نفاذها بعد."
        )
    elif eff_dt and eff_dt <= ref_dt:
        validity_state = "IN_FORCE"
        is_enforceable = True
        warning_ar = None
    elif normalized_status in ("active", "amended"):
        validity_state = "IN_FORCE"
        is_enforceable = True
        warning_ar = None
    else:
        validity_state = "EFFECTIVE_DATE_UNSPECIFIED"
        is_enforceable = False
        warning_ar = (
            "ملاحظة: لم يُحدد تاريخ نفاذ يومي "
            "مستقل أو حالة سريان صريحة لهذه المادة."
        )

    law_yr = str(article.get("law_year") or "").strip()
    if not law_yr:
        m_yr = _LAW_YEAR_RE.search(str(article.get("legislation_title") or ""))
        if m_yr:
            law_yr = m_yr.group(1)

    effective_date_display = eff_dt.isoformat() if eff_dt else (law_yr or "غير محدد")

    if status_raw:
        status_display = status_raw
    elif normalized_status == "repealed":
        status_display = "ملغى"
    elif normalized_status == "unknown":
        status_display = "غير معروف"
    elif is_enforceable:
        status_display = "ساري"
    else:
        status_display = "غير نافذ"

    return {
        "article_id": article.get("id"),
        "article_number": str(article.get("article_number") or ""),
        "legislation_title": str(article.get("legislation_title") or ""),
        "normalized_status": normalized_status,
        "validity_state": validity_state,
        "is_enforceable": is_enforceable,
        "status": status_display,
        "effective_date": effective_date_display,
        "reference_date": ref_dt.isoformat(),
        "warning_ar": warning_ar,
    }


def track_articles_effective_dates(articles: List[Dict[str, Any]], reference_date: Optional[date] = None) -> List[Dict[str, Any]]:
    return [track_effective_date(art, reference_date=reference_date) for art in articles]
