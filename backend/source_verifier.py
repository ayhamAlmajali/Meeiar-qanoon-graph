import re
import unicodedata
from difflib import SequenceMatcher
import os
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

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
    """Verify explicit provision header in text_content matches article_number strictly."""
    art_norm = re.sub(r"[^\w\u0600-\u06FF]+", "", _norm_ar(article_number))
    if not art_norm:
        return False
    clean_body = _norm_ar(text_content)
    if len(clean_body) < 15:
        return False

    m_arg = re.search(r"(\d+)", art_norm)
    if not m_arg:
        return False
    expected_num = m_arg.group(1)

    # Require explicit article/clause header at the beginning of the text matching expected_num
    m_head = re.match(
        r"^(?:الماده|ماده|البند|بند)\s*\(?\s*(\d+)\s*\)?",
        clean_body,
    )
    if not m_head:
        return False
    return m_head.group(1) == expected_num


def _strip_html(raw_html: str) -> str:
    cleaned = re.sub(r"<script[\s\S]*?</script>", " ", raw_html, flags=re.IGNORECASE)
    cleaned = re.sub(r"<style[\s\S]*?</style>", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


_OFFICIAL_DOC_CACHE: Dict[str, Tuple[float, Tuple[bool, str, str]]] = {}
_CACHE_TTL_SECONDS = float(os.getenv("MEEIAR_SOURCE_CACHE_TTL", "900"))
_CACHE_MAX_ENTRIES = 256


def clear_official_doc_cache() -> None:
    """Clear in-memory official document fetch cache."""
    _OFFICIAL_DOC_CACHE.clear()


def _format_connection_error(exc: Exception) -> str:
    if isinstance(exc, HTTPError):
        return f"استجابة غير ناجحة من البوابة الرسمية (HTTP {exc.code}: {exc.reason})."
    if isinstance(exc, TimeoutError):
        return "انتهت مهلة الاتصال بالبوابة الرسمية أثناء جلب النص."
    if isinstance(exc, URLError):
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, TimeoutError):
            return "انتهت مهلة الاتصال بالبوابة الرسمية أثناء جلب النص."
        return f"تعذر الوصول إلى البوابة الرسمية ({reason})."
    if isinstance(exc, (UnicodeDecodeError, OSError, ValueError)):
        return f"تعذر قراءة أو معالجة استجابة البوابة الرسمية ({exc})."
    return f"تعذر الاتصال بالبوابة الرسمية لجلب النص ({exc})."


def fetch_official_document_text(
    source_url: str,
    timeout: float = 5.0,
    use_cache: bool = True,
) -> Tuple[bool, str, str]:
    """Fetch official document text from an allowlisted Jordanian legislative host with TTL cache."""
    host = _normalize_host(source_url)
    if not _is_official_host(host) or not _has_document_path(source_url):
        return False, "", "الرابط لا ينتمي لبوابة تشريعية رسمية معتمدة أو يفتقر لمسار وثيقة."

    now = time.monotonic()
    if use_cache and _CACHE_TTL_SECONDS > 0:
        cached = _OFFICIAL_DOC_CACHE.get(source_url)
        if cached is not None:
            expires_at, payload = cached
            if expires_at > now:
                return payload
            _OFFICIAL_DOC_CACHE.pop(source_url, None)

    try:
        req = Request(
            source_url,
            headers={"User-Agent": "Meeiar-Legislative-Verifier/1.0 (+https://github.com/ayhamAlmajali/Meeiar-qanoon-graph)"},
        )
        with urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            if status != 200:
                result = (False, "", f"فشل جلب الوثيقة الرسمية (HTTP {status}).")
            else:
                raw_bytes = resp.read(1_500_000)
                decoded = raw_bytes.decode("utf-8", errors="replace")
                plain = _strip_html(decoded)
                if len(plain) < 40:
                    result = (False, "", "المحتوى المجلوب من الرابط الرسمي فارغ أو غير قابل للقراءة النصية.")
                else:
                    result = (True, plain, "")
    except Exception as exc:
        result = (False, "", _format_connection_error(exc))

    if use_cache and _CACHE_TTL_SECONDS > 0:
        if len(_OFFICIAL_DOC_CACHE) >= _CACHE_MAX_ENTRIES:
            oldest_key = min(_OFFICIAL_DOC_CACHE.keys(), key=lambda k: _OFFICIAL_DOC_CACHE[k][0])
            _OFFICIAL_DOC_CACHE.pop(oldest_key, None)
        _OFFICIAL_DOC_CACHE[source_url] = (now + _CACHE_TTL_SECONDS, result)

    return result


def _compare_provision_against_official_text(
    article_number: str,
    local_text: str,
    official_doc_text: str,
    min_similarity: float = 0.85,
) -> Tuple[bool, float]:
    """Compare normalized local provision text against fetched/supplied official document text."""
    norm_local = re.sub(r"[^\w\u0600-\u06FF\s]+", " ", _norm_ar(local_text))
    norm_local = re.sub(r"\s+", " ", norm_local).strip()
    norm_doc = re.sub(r"[^\w\u0600-\u06FF\s]+", " ", _norm_ar(official_doc_text))
    norm_doc = re.sub(r"\s+", " ", norm_doc).strip()

    if len(norm_local) < 15 or len(norm_doc) < 15:
        return False, 0.0

    # Exact substring containment after Arabic normalization
    if norm_local in norm_doc:
        return True, 1.0

    # Extract target article slice from official document if possible
    m_arg = re.search(r"(\d+)", _norm_ar(article_number))
    candidate_slice = norm_doc
    if m_arg:
        art_num = m_arg.group(1)
        m_slice = re.search(
            rf"(?:الماده|ماده)\s*{re.escape(art_num)}\b([\s\S]{{15,{len(norm_local) + 250}}})",
            norm_doc,
        )
        if m_slice:
            candidate_slice = m_slice.group(0)[: len(norm_local) + 120]

    ratio = SequenceMatcher(None, norm_local, candidate_slice).ratio()
    return ratio >= min_similarity, round(float(ratio), 4)


def verify_official_source(
    article: Dict[str, Any],
    fetch_official: bool = False,
    official_text: Optional[str] = None,
) -> Dict[str, Any]:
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

    # Real content comparison against fetched or explicitly provided official document text
    supplied_official_text = _clean_str(official_text or article.get("official_text") or article.get("fetched_official_text"))
    fetch_error = ""
    if not supplied_official_text and fetch_official and official_host_ok and doc_path_ok:
        fetched_ok, fetched_body, fetch_error = fetch_official_document_text(source_url)
        if fetched_ok:
            supplied_official_text = fetched_body

    content_matched = False
    content_similarity = 0.0
    if supplied_official_text and art_matched:
        content_matched, content_similarity = _compare_provision_against_official_text(
            article_number=article_number,
            local_text=text_content,
            official_doc_text=supplied_official_text,
        )

    # VERIFIED_OFFICIAL requires official host + document path + metadata match + strict article header + real content match
    has_full_official_proof = (
        official_host_ok
        and doc_path_ok
        and doc_matched
        and art_matched
        and content_matched
    )
    has_file_or_ref = bool(source_label or raw_official or source_url)

    if has_full_official_proof:
        verification_status = "VERIFIED_OFFICIAL"
        confidence = "HIGH"
        ref_text = source_url or source_label or raw_official
        summary_ar = (
            f"مصدر رسمي موثق ومطابق نصياً للوثيقة الرسمية: {meta['legislation_title']}"
            + (f" رقم ({meta['law_number']})" if meta["law_number"] else "")
            + (f" لسنة {meta['law_year']}" if meta["law_year"] else "")
            + (f" — مادة ({article_number})" if article_number else "")
            + f" (نسبة مطابقة النص الرسمي: {int(content_similarity * 100)}%) — المرجع: {ref_text}"
        )
    elif (official_host_ok and doc_path_ok and doc_matched and art_matched) or (doc_matched and art_matched) or has_file_or_ref or meta["legislation_title"]:
        verification_status = "PARTIAL_SOURCE"
        if official_host_ok and doc_path_ok and doc_matched and art_matched:
            confidence = "MEDIUM"
            reason_note = (
                f"تعذر جلب النص الرسمي للمقارنة ({fetch_error})"
                if fetch_error
                else "لم يتم جلب نص المادة من البوابة الرسمية ومطابقته حرفياً بعد"
            )
            summary_ar = (
                f"مصدر جزئي (رابط رسمي مطابق لهوية التشريع لكن {reason_note}): "
                f"{meta['legislation_title'] or 'تشريع غير مسمى'}."
            )
        else:
            confidence = "MEDIUM" if (doc_matched and art_matched) else "LOW"
            summary_ar = (
                f"مصدر جزئي (مطابق للوثيقة محلياً دون جلب ومطابقة نص البوابة الرسمية): {meta['legislation_title'] or 'تشريع غير مسمى'} "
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
        "content_verified": content_matched,
        "content_similarity": content_similarity,
        "has_document_path": doc_path_ok,
        "verification_checks": {
            "official_host": official_host_ok,
            "document_path": doc_path_ok,
            "document_match": doc_matched,
            "article_match": art_matched,
            "content_match": content_matched,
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


def verify_articles_sources(
    articles: List[Dict[str, Any]],
    fetch_official: bool = False,
) -> List[Dict[str, Any]]:
    return [verify_official_source(art, fetch_official=fetch_official) for art in articles]
