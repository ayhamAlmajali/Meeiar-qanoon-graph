import re
import unicodedata
from urllib.parse import unquote, urlparse
from typing import Any, Dict, List

OFFICIAL_HOSTS = {
    "lob.gov.jo",
    "pm.gov.jo",
    "moj.gov.jo",
    "parliament.jo",
}

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_STOPWORDS = {"قانون", "نظام", "تعليمات", "رقم", "لسنة", "وتعديلاته", "الأردني", "الاردني", "في", "من", "على", "عن"}


def _clean_str(val: Any) -> str:
    return str(val).strip() if val is not None else ""


def _norm_ar(text: str) -> str:
    s = unicodedata.normalize("NFKC", _clean_str(text)).translate(_ARABIC_DIGITS).lower()
    s = re.sub(r"[\u064B-\u065F\u0670]", "", s)
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", " ", s).strip()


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
    return bool(host and host in OFFICIAL_HOSTS)


def _has_document_path(source_url: str) -> bool:
    if not source_url:
        return False
    try:
        parsed = urlparse(source_url)
    except Exception:
        return False
    path = unquote(parsed.path or "").strip("/")
    query = (parsed.query or "").strip()
    return bool((path and len(path) >= 3) or (query and len(query) >= 2))


def _extract_law_meta(article: Dict[str, Any]) -> Dict[str, str]:
    title = _clean_str(article.get("legislation_title") or article.get("title"))
    norm_title = _norm_ar(title)
    law_num = _clean_str(article.get("law_number")).translate(_ARABIC_DIGITS)
    law_year = _clean_str(article.get("law_year")).translate(_ARABIC_DIGITS)

    if not law_num:
        m_num = re.search(r"\(\s*(\d+)\s*\)", norm_title)
        if m_num:
            law_num = m_num.group(1)

    if not law_year:
        m_yr = re.search(r"لسنه\s*(\d{4})", norm_title)
        if m_yr:
            law_year = m_yr.group(1)

    return {
        "legislation_title": title,
        "law_number": law_num,
        "law_year": law_year,
        "canonical_law_id": _clean_str(article.get("canonical_law_id")),
    }


def _document_matches_source(
    meta: Dict[str, str],
    source_label: str,
    raw_official: str,
    source_url: str,
) -> bool:
    title = meta["legislation_title"]
    if not title:
        return False

    has_identity = bool(meta["law_number"] or meta["law_year"] or meta["canonical_law_id"])
    if not has_identity:
        return False

    if meta["law_year"]:
        try:
            yr = int(meta["law_year"])
            if yr < 1920 or yr > 2100:
                return False
        except ValueError:
            return False

    ref_pool = _norm_ar(" ".join(x for x in (source_label, raw_official, unquote(source_url)) if x))
    if not ref_pool:
        return False

    if meta["law_year"] and re.search(r"\b\d{4}\b", ref_pool) and meta["law_year"] not in ref_pool:
        return False
    if meta["law_number"] and re.search(r"\(\s*\d+\s*\)|رقم\s*\d+", ref_pool):
        if not re.search(rf"(?:\(|رقم\s*){re.escape(meta['law_number'])}(?:\)|\b)", ref_pool):
            return False

    title_tokens = [
        tok for tok in re.findall(r"[\u0600-\u06FF]{3,}", _norm_ar(title))
        if tok not in _STOPWORDS
    ]
    if not title_tokens:
        return True
    matched_tokens = sum(1 for tok in title_tokens if tok in ref_pool)
    return matched_tokens >= min(2, len(title_tokens))


def _article_matches_provision(article_number: str, text_content: str) -> bool:
    art_norm = re.sub(r"[^\w\u0600-\u06FF]+", "", _norm_ar(article_number))
    if not art_norm:
        return False
    clean_body = _norm_ar(text_content)
    if len(clean_body) < 10:
        return False

    m_head = re.match(r"^(?:الماده|ماده)\s*\(?\s*(\d+)\s*\)?", clean_body)
    m_arg = re.match(r"^(\d+)", art_norm)
    if m_head and m_arg and m_head.group(1) != m_arg.group(1):
        return False
    return True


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

    host = _normalize_host(source_url)
    official_host_ok = _is_official_host(host)
    doc_path_ok = _has_document_path(source_url)
    doc_matched = _document_matches_source(
        meta=meta,
        source_label=source_label,
        raw_official=raw_official,
        source_url=source_url,
    )
    art_matched = _article_matches_provision(article_number=article_number, text_content=text_content)

    has_official_proof = official_host_ok and doc_path_ok and doc_matched and art_matched
    has_file_or_ref = bool(source_label or raw_official or source_url)

    if has_official_proof:
        verification_status = "VERIFIED_OFFICIAL"
        confidence = "HIGH"
        ref_text = source_url or source_label or raw_official
        summary_ar = (
            f"مصدر رسمي مثبت ومطابق للوثيقة والمادة: {meta['legislation_title']}"
            + (f" رقم ({meta['law_number']})" if meta["law_number"] else "")
            + (f" لسنة {meta['law_year']}" if meta["law_year"] else "")
            + (f" — مادة ({article_number})" if article_number else "")
            + f" — المرجع: {ref_text}"
        )
    elif (doc_matched and art_matched) or has_file_or_ref or meta["legislation_title"]:
        verification_status = "PARTIAL_SOURCE"
        confidence = "MEDIUM" if (doc_matched and art_matched) else "LOW"
        summary_ar = (
            f"مصدر جزئي (مطابق للوثيقة محلياً دون رابط بوابة رسمية مباشر): {meta['legislation_title'] or 'تشريع غير مسمى'} "
            "(يُنصح بمطابقة نصه مع الجريدة الرسمية)."
        )
    else:
        verification_status = "UNVERIFIED_SOURCE"
        confidence = "NONE"
        summary_ar = "لم يتم تحديد مصدر رسمي موثق أو مطابقة صالحة لهذه المادة."

    return {
        "verification_status": verification_status,
        "confidence": confidence,
        "document_verified": doc_matched,
        "article_verified": art_matched,
        "has_document_path": doc_path_ok,
        "verification_checks": {
            "official_host": official_host_ok,
            "document_path": doc_path_ok,
            "document_match": doc_matched,
            "article_match": art_matched,
        },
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
