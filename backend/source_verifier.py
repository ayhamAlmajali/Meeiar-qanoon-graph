import re
from urllib.parse import urlparse
from typing import Any, Dict, List, Optional

OFFICIAL_HOSTS = {
    "lob.gov.jo",
    "pm.gov.jo",
    "moj.gov.jo",
    "parliament.jo",
}


def _clean_str(val: Any) -> str:
    return str(val).strip() if val is not None else ""


def _normalize_host(source_url: str) -> str:
    if not source_url:
        return ""
    try:
        parsed = urlparse(source_url)
    except Exception:
        return ""
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    host = parsed.netloc.strip().lower()
    if ":" in host:
        host = host.split(":", 1)[0]
    return host.rstrip(".")


def _is_official_host(host: str) -> bool:
    if not host:
        return False
    return host in OFFICIAL_HOSTS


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


def _has_consistent_legal_reference(
    meta: Dict[str, str],
    article_number: str,
    text_content: str,
    source_url: str,
) -> bool:
    has_identity = bool(
        meta["legislation_title"]
        and (meta["law_number"] or meta["law_year"] or meta["canonical_law_id"])
    )
    if not has_identity:
        return False

    if meta["law_year"]:
        try:
            yr = int(meta["law_year"])
            if yr < 1920 or yr > 2100:
                return False
        except ValueError:
            return False

    if article_number and text_content:
        art_norm = re.sub(r"[^\w\u0600-\u06FF]+", "", article_number)
        if art_norm and len(text_content.strip()) < 10:
            return False

    if source_url and not _is_official_host(_normalize_host(source_url)):
        return False

    return True


def _has_verified_official_proof(
    source_url: str,
    meta: Dict[str, str],
    article_number: str,
    text_content: str,
) -> bool:
    host = _normalize_host(source_url)
    if not _is_official_host(host):
        return False
    return _has_consistent_legal_reference(
        meta=meta,
        article_number=article_number,
        text_content=text_content,
        source_url=source_url,
    )


def verify_official_source(article: Dict[str, Any]) -> Dict[str, Any]:
    meta = _extract_law_meta(article)
    raw_official = _clean_str(article.get("official_source"))
    source_label = _clean_str(article.get("source_label"))
    source_url = _clean_str(article.get("source_url"))
    article_number = _clean_str(article.get("article_number"))
    text_content = _clean_str(
        article.get("text")
        or article.get("article_text")
        or article.get("content")
        or article.get("provision_text")
    )

    has_official_proof = _has_verified_official_proof(
        source_url=source_url,
        meta=meta,
        article_number=article_number,
        text_content=text_content,
    )
    has_file_or_ref = bool(source_label or raw_official or source_url)

    if has_official_proof:
        verification_status = "VERIFIED_OFFICIAL"
        confidence = "HIGH"
        ref_text = source_url or source_label or raw_official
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
        "article_number": article_number,
        "source_label": source_label,
        "source_url": source_url or None,
        "official_source": raw_official or meta["legislation_title"],
    }


def verify_articles_sources(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [verify_official_source(art) for art in articles]
