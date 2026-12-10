import re
from datetime import date, datetime
from typing import Any, Dict, List, Optional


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
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def track_effective_date(article: Dict[str, Any], reference_date: Optional[date] = None) -> Dict[str, Any]:
    ref_dt = reference_date or date.today()
    status_raw = str(article.get("status") or "").strip()
    status_norm = status_raw.lower()
    eff_raw = article.get("effective_date")
    eff_dt = _parse_iso_date(eff_raw)

    is_repealed = any(tok in status_norm for tok in ("???", "repeal", "abrogat", "????")) or any(
        tok in str(article.get("text") or "") for tok in ("????", "?????")
    ) and "???" in status_norm

    if is_repealed:
        validity_state = "REPEALED_OR_EXPIRED"
        is_enforceable = False
        warning_ar = "\u062a\u0646\u0628\u064a\u0647: \u0647\u0630\u0647 \u0627\u0644\u0645\u0627\u062f\u0629 \u0645\u0644\u063a\u0627\u0629 \u0623\u0648 \u063a\u064a\u0631 \u0646\u0627\u0641\u0630\u0629 \u0641\u064a \u0627\u0644\u062d\u0627\u0644\u0629 \u0627\u0644\u0631\u0627\u0647\u0646\u0629."
    elif eff_dt and eff_dt > ref_dt:
        validity_state = "NOT_YET_IN_FORCE"
        is_enforceable = False
        warning_ar = f"\u062a\u0646\u0628\u064a\u0647: \u062a\u0627\u0631\u064a\u062e \u0646\u0641\u0627\u0630 \u0647\u0630\u0647 \u0627\u0644\u0645\u0627\u062f\u0629 ({eff_dt.isoformat()}) \u0644\u0627\u062d\u0642 \u0644\u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0641\u062d\u0635 ({ref_dt.isoformat()})."
    elif eff_dt and eff_dt <= ref_dt:
        validity_state = "IN_FORCE"
        is_enforceable = True
        warning_ar = None
    else:
        # Fallback to explicit status or law year when granular day-level effective_date is null
        law_yr = str(article.get("law_year") or "").strip()
        if not law_yr:
            m_yr = re.search(r"\u0644\u0633\u0646\u0629\s*(\d{4})", str(article.get("legislation_title") or ""))
            if m_yr:
                law_yr = m_yr.group(1)
        _st_clean = re.sub(r"[\u064B-\u065F\u0670]", "", status_norm).replace("\u0649", "\u064a").replace("\u0623", "\u0627").replace("\u0625", "\u0627").strip()
        if _st_clean in ("????", "?????", "????", "?????", "active", "in_force"):
            validity_state = "IN_FORCE"
            is_enforceable = True
            warning_ar = None
        else:
            validity_state = "EFFECTIVE_DATE_UNSPECIFIED"
            is_enforceable = True
            warning_ar = "\u0645\u0644\u0627\u062d\u0638\u0629: \u0644\u0645 \u064a\u064f\u062d\u062f\u062f \u062a\u0627\u0631\u064a\u062e \u0646\u0641\u0627\u0630 \u064a\u0648\u0645\u064a \u0645\u0633\u062a\u0642\u0644 \u0644\u0647\u0630\u0647 \u0627\u0644\u0645\u0627\u062f\u0629."

    effective_date_display = eff_dt.isoformat() if eff_dt else (str(article.get("law_year") or "\u063a\u064a\u0631 \u0645\u062d\u062f\u062f"))

    return {
        "article_id": article.get("id"),
        "article_number": str(article.get("article_number") or ""),
        "legislation_title": str(article.get("legislation_title") or ""),
        "validity_state": validity_state,
        "is_enforceable": is_enforceable,
        "status": status_raw or ("\u0633\u0627\u0631\u064a" if is_enforceable else "\u063a\u064a\u0631 \u0646\u0627\u0641\u0630"),
        "effective_date": effective_date_display,
        "reference_date": ref_dt.isoformat(),
        "warning_ar": warning_ar,
    }


def track_articles_effective_dates(articles: List[Dict[str, Any]], reference_date: Optional[date] = None) -> List[Dict[str, Any]]:
    return [track_effective_date(art, reference_date=reference_date) for art in articles]
