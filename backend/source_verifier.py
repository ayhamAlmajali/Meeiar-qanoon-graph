import re
from urllib.parse import urlparse
from typing import Any, Dict, List


def _clean_str(val: Any) -> str:
    return str(val).strip() if val is not None else ""


def _extract_law_meta(article: Dict[str, Any]) -> Dict[str, str]:
    title = _clean_str(article.get("legislation_title") or article.get("title"))
    law_num = _clean_str(article.get("law_number"))
    law_year = _clean_str(article.get("law_year"))

    if not law_num:
        m_num = re.search(r"\(\s*(\d+)\s*\)", title)
        if m_num:
            law_num = m_num.group(1)

    if not law_year:
        m_yr = re.search(r"\u0644\u0633\u0646\u0629\s*(\d{4})", title)
        if m_yr:
            law_year = m_yr.group(1)

    return {
        "legislation_title": title,
        "law_number": law_num,
        "law_year": law_year,
        "canonical_law_id": _clean_str(article.get("canonical_law_id")),
    }


def _has_verified_official_proof(
    raw_official: str,
    source_label: str,
    source_url: str,
    law_title: str,
) -> bool:
    """Return True only when an official source/gazette/URL is explicitly substantiated
    rather than merely repeating the legislation title or an unverified local filename.
    """
    if source_url:
        try:
            parsed = urlparse(source_url)
            if parsed.scheme in {"http", "https"} and parsed.netloc:
                host = parsed.netloc.lower()
                if ".gov.jo" in host or "gazette" in host or "lob.gov.jo" in host:
                    return True
        except Exception:
            pass

    combined_refs = " ".join(x for x in (raw_official, source_label) if x).strip()
    if not combined_refs:
        return False

    # Guard against treating a bare copy of the legislation title as official proof
    norm_ref = re.sub(r"\s+", " ", combined_refs).strip().lower()
    norm_title = re.sub(r"\s+", " ", law_title).strip().lower()
    if norm_title and norm_ref == norm_title:
        return False

    # Require explicit official gazette / official source indicators
    official_patterns = [
        r"\u0627\u0644\u062c\u0631\u064a\u062f\u0629\s*\u0627\u0644\u0631\u0633\u0645\u064a\u0629",
        r"\u062c\u0631\u064a\u062f\u0629\s*\u0631\u0633\u0645\u064a\u0629",
        r"\u0645\u0635\u062f\u0631\s*\u0631\u0633\u0645\u064a\s*\u0645\u0648\u062b\u0642",
        r"\u062f\u064a\u0648\u0627\u0646\s*\u0627\u0644\u062a\u0634\u0631\u064a\u0639",
        r"\bofficial\s+gazette\b",
        r"\b\.gov\.jo\b",
    ]
    return any(re.search(pat, combined_refs, flags=re.IGNORECASE) for pat in official_patterns)


def verify_official_source(article: Dict[str, Any]) -> Dict[str, Any]:
    meta = _extract_law_meta(article)
    raw_official = _clean_str(article.get("official_source"))
    source_label = _clean_str(article.get("source_label"))
    source_url = _clean_str(article.get("source_url"))

    has_law_identity = bool(
        meta["legislation_title"]
        and (meta["law_number"] or meta["law_year"] or meta["canonical_law_id"])
    )
    has_official_proof = _has_verified_official_proof(
        raw_official=raw_official,
        source_label=source_label,
        source_url=source_url,
        law_title=meta["legislation_title"],
    )
    has_file_or_ref = bool(source_label or raw_official or source_url)

    if has_law_identity and has_official_proof:
        verification_status = "VERIFIED_OFFICIAL"
        confidence = "HIGH" if source_url else "MEDIUM"
        ref_text = source_label or raw_official or source_url
        summary_ar = (
            f"\u0645\u0635\u062f\u0631 \u0631\u0633\u0645\u064a \u0645\u062b\u0628\u062a: {meta['legislation_title']}"
            + (f" \u0631\u0642\u0645 ({meta['law_number']})" if meta["law_number"] else "")
            + (f" \u0644\u0633\u0646\u0629 {meta['law_year']}" if meta["law_year"] else "")
            + f" \u2014 \u0627\u0644\u0645\u0631\u062c\u0639: {ref_text}"
        )
    elif has_file_or_ref or meta["legislation_title"]:
        verification_status = "PARTIAL_SOURCE"
        confidence = "LOW"
        summary_ar = (
            f"\u0645\u0635\u062f\u0631 \u062c\u0632\u0626\u064a (\u063a\u064a\u0631 \u0645\u062b\u0628\u062a \u0631\u0633\u0645\u064a\u0627\u064b): {meta['legislation_title'] or '\u062a\u0634\u0631\u064a\u0639 \u063a\u064a\u0631 \u0645\u0633\u0645\u0649'} "
            "(\u064a\u0646\u0635\u062d \u0628\u0645\u0637\u0627\u0628\u0642\u0629 \u0646\u0635\u0647 \u0645\u0639 \u0627\u0644\u062c\u0631\u064a\u062f\u0629 \u0627\u0644\u0631\u0633\u0645\u064a\u0629)."
        )
    else:
        verification_status = "UNVERIFIED_SOURCE"
        confidence = "NONE"
        summary_ar = "\u0644\u0645 \u064a\u062a\u0645 \u062a\u062d\u062f\u064a\u062f \u0645\u0635\u062f\u0631 \u0631\u0633\u0645\u064a \u0645\u0648\u062b\u0642 \u0644\u0647\u0630\u0647 \u0627\u0644\u0645\u0627\u062f\u0629."

    return {
        "verification_status": verification_status,
        "confidence": confidence,
        "summary_ar": summary_ar,
        "legislation_title": meta["legislation_title"],
        "law_number": meta["law_number"],
        "law_year": meta["law_year"],
        "canonical_law_id": meta["canonical_law_id"],
        "article_number": _clean_str(article.get("article_number")),
        "source_label": source_label,
        "source_url": source_url or None,
        "official_source": raw_official or meta["legislation_title"],
    }


def verify_articles_sources(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [verify_official_source(art) for art in articles]
