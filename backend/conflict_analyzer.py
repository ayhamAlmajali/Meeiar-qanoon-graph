import re
from typing import Any, Dict, List, Tuple


DEONTIC_WORDS = {
    "PROHIBITION": [
        "\u064a\u062d\u0638\u0631",
        "\u064a\u0645\u0646\u0639",
        "\u0644\u0627 \u064a\u062c\u0648\u0632",
        "\u0627\u0644 \u064a\u062c\u0648\u0632",
        "\u064a\u0645\u062a\u0646\u0639",
        "\u063a\u064a\u0631 \u062c\u0627\u0626\u0632",
    ],
    "OBLIGATION": [
        "\u064a\u062c\u0628",
        "\u064a\u0644\u062a\u0632\u0645",
        "\u062a\u0644\u062a\u0632\u0645",
        "\u064a\u0641\u0631\u0636",
        "\u0639\u0644\u0649 \u0635\u0627\u062d\u0628 \u0627\u0644\u0639\u0645\u0644",
        "\u0639\u0644\u0649 \u0627\u0644\u0639\u0627\u0645\u0644",
    ],
    "PERMISSION": [
        "\u064a\u062c\u0648\u0632",
        "\u064a\u062d\u0642",
        "\u064a\u0633\u0645\u062d",
        "\u0644\u0644\u0639\u0627\u0645\u0644 \u0627\u0646",
        "\u0644\u0635\u0627\u062d\u0628 \u0627\u0644\u0639\u0645\u0644 \u0627\u0646",
    ],
    "ABROGATION": [
        "\u064a\u0644\u063a\u0649",
        "\u062a\u0644\u063a\u0649",
        "\u0644\u0627 \u064a\u0639\u0645\u0644 \u0628\u0627\u064a \u0646\u0635",
        "\u064a\u062a\u0639\u0627\u0631\u0636 \u0645\u0639 \u0627\u062d\u0643\u0627\u0645",
    ],
}

LEX_SPECIALIS_PHRASES = [
    "\u0639\u0644\u0649 \u0627\u0644\u0631\u063a\u0645 \u0645\u0645\u0627 \u0648\u0631\u062f",
    "\u0645\u0639 \u0645\u0631\u0627\u0639\u0627\u0629 \u0627\u062d\u0643\u0627\u0645",
    "\u0627\u0633\u062a\u062b\u0646\u0627\u0621 \u0645\u0646 \u0627\u062d\u0643\u0627\u0645",
    "\u0628\u0645\u0642\u062a\u0636\u0649 \u0627\u062d\u0643\u0627\u0645",
]

STOPWORDS = {
    "\u0627\u0644\u0639\u0645\u0644",
    "\u0627\u0644\u0639\u0627\u0645\u0644",
    "\u0627\u0644\u0645\u0627\u062f\u0629",
    "\u0627\u062d\u0643\u0627\u0645",
    "\u0642\u0627\u0646\u0648\u0646",
    "\u0646\u0638\u0627\u0645",
    "\u0627\u0644\u0630\u064a",
    "\u0627\u0644\u062a\u064a",
    "\u0639\u0644\u064a\u0647\u0627",
    "\u0628\u0645\u0648\u062c\u0628",
    "\u0635\u0627\u062d\u0628",
    "\u064a\u062c\u0648\u0632",
    "\u064a\u0644\u062a\u0632\u0645",
    "\u062a\u0644\u062a\u0632\u0645",
    "\u064a\u062c\u0628",
    "\u064a\u062d\u0638\u0631",
    "\u064a\u0645\u0646\u0639",
    "\u0627\u0644\u0645\u0624\u0633\u0633\u0627\u062a",
    "\u0627\u0644\u0645\u0621\u0633\u0633\u0627\u062a",
    "\u0627\u0644\u0639\u0627\u0645\u0629",
}

UNIT_PATTERNS = {
    "hours": r"(\d+(?:\.\d+)?)\s*(?:\u0633\u0627\u0639\u0629|\u0633\u0627\u0639\u0627\u062a)",
    "days": r"(\d+(?:\.\d+)?)\s*(?:\u064a\u0648\u0645|\u0627\u064a\u0627\u0645|\u064a\u0648\u0645\u0627)",
    "months": r"(\d+(?:\.\d+)?)\s*(?:\u0634\u0647\u0631|\u0627\u0634\u0647\u0631|\u0634\u0647\u0648\u0631)",
    "years_age": r"(\d+(?:\.\d+)?)\s*(?:\u0633\u0646\u0629|\u0633\u0646\u0648\u0627\u062a|\u0639\u0627\u0645|\u0627\u0639\u0648\u0627\u0645)",
    "percent": r"(\d+(?:\.\d+)?)\s*%",
}


def normalize_ar(text: str) -> str:
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text or "")
    text = re.sub(r"[\u0625\u0623\u0622\u0627]", "\u0627", text)
    text = text.replace("\u0627\u0627\u0644", "\u0627\u0644")
    text = text.replace("\u0649", "\u064a").replace("\u0624", "\u0621").replace("\u0626", "\u0621")
    return re.sub(r"\s+", " ", text).strip()


def extract_deontic_modality(text: str) -> Dict[str, Any]:
    norm = normalize_ar(text)
    padded = f" {norm} "
    modalities = []
    triggers = []

    for mod, phrases in DEONTIC_WORDS.items():
        for p in phrases:
            np = normalize_ar(p)
            if mod == "PERMISSION" and np == "\u064a\u062c\u0648\u0632":
                pat = r"(?<!\b\u0644\u0627\s)(?<!\b\u0627\u0644\s)\b\u064a\u062c\u0648\u0632\b"
            else:
                pat = r"(?:^|\s)" + re.escape(np) + r"(?:$|\s|,|\u060c)"
            if re.search(pat, padded):
                modalities.append(mod)
                triggers.append(p)

    has_exception = any(normalize_ar(p) in norm for p in LEX_SPECIALIS_PHRASES)

    unit_values: Dict[str, List[str]] = {}
    for unit_name, pat in UNIT_PATTERNS.items():
        found = re.findall(pat, norm)
        if found:
            unit_values[unit_name] = sorted(set(found))

    return {
        "modalities": sorted(set(modalities)),
        "triggers": sorted(set(triggers)),
        "has_exception_clause": has_exception,
        "unit_values": unit_values,
    }


def extract_relevant_clause(text: str, keywords: List[str], max_len: int = 230) -> str:
    sentences = [s.strip() for s in re.split(r"[\.\n\u061b:]", text or "") if len(s.strip()) > 12]
    if not sentences:
        return (text or "")[:max_len]
    norm_kws = [normalize_ar(k) for k in keywords if len(k) >= 3]
    best_sent = sentences[0]
    best_hits = -1
    for s in sentences:
        ns = normalize_ar(s)
        hits = sum(1 for kw in norm_kws if kw in ns)
        if hits > best_hits:
            best_hits = hits
            best_sent = s
    return best_sent[:max_len] + ("..." if len(best_sent) > max_len else "")


def classify_legal_relationship(
    draft_text: str,
    existing_article: Dict[str, Any],
    similarity_score: float,
) -> Dict[str, Any]:
    existing_text = (
        existing_article.get("text")
        or existing_article.get("content")
        or existing_article.get("body")
        or ""
    )

    draft_meta = extract_deontic_modality(draft_text)
    exist_meta = extract_deontic_modality(existing_text)

    draft_words = {w for w in re.findall(r"[\u0600-\u06FF]{4,}", normalize_ar(draft_text)) if w not in STOPWORDS}
    exist_words = {w for w in re.findall(r"[\u0600-\u06FF]{4,}", normalize_ar(existing_text)) if w not in STOPWORDS}
    shared_terms = sorted(draft_words & exist_words)

    draft_mods = set(draft_meta["modalities"])
    exist_mods = set(exist_meta["modalities"])

    norm_draft = normalize_ar(draft_text)
    norm_exist = normalize_ar(existing_text)
    exceeds_limit = any(k in norm_draft for k in ("تتجاوز", "تزيد عن", "اكثر من", "دون قيود"))
    polarity_clash = (
        ("PROHIBITION" in draft_mods and "PERMISSION" in exist_mods)
        or ("PROHIBITION" in exist_mods and "PERMISSION" in draft_mods)
        or ("PROHIBITION" in exist_mods and "PERMISSION" in draft_mods and exceeds_limit)
    )

    # Compare quantitative thresholds ONLY when sharing the exact same unit of measurement
    unit_discrepancies: List[Tuple[str, List[str], List[str]]] = []
    for unit_name, d_vals in draft_meta["unit_values"].items():
        e_vals = exist_meta["unit_values"].get(unit_name)
        if e_vals and set(d_vals) != set(e_vals):
            unit_discrepancies.append((unit_name, d_vals, e_vals))

    numeric_mismatch = bool(unit_discrepancies) and len(shared_terms) >= 2
    explicit_abrogation = "ABROGATION" in draft_mods

    # Check lex specialis only in the relevant matched sentence rather than across an entire multi-paragraph article
    relevant_exist_sent = normalize_ar(extract_relevant_clause(existing_text, shared_terms, max_len=400))
    local_exist_exception = any(normalize_ar(p) in relevant_exist_sent for p in LEX_SPECIALIS_PHRASES)
    is_lex_specialis = draft_meta["has_exception_clause"] or local_exist_exception

    # General Legal Rule A: Condition-Negation Clash (existing text permits with mandatory condition, draft permits without that condition)
    exist_has_condition = any(k in norm_exist for k in ("بشرط", "شريطة", "بموافقة", "بموافقته", "لا يقل عن", "بعد الحصول على"))
    draft_negates_condition = any(k in norm_draft for k in ("دون موافقة", "دون موافقته", "بدون موافقة", "دون صرف", "دون اجر", "بدون اجر", "بغير موافقة", "بلا مقابل"))
    condition_negation_clash = ("PERMISSION" in draft_mods) and exist_has_condition and draft_negates_condition and len(shared_terms) >= 2

    # General Legal Rule B: Rights-Deprivation Clash (draft permits depriving/reducing statutory minimum rights/wages/leaves)
    draft_deprives_rights = ("PERMISSION" in draft_mods) and any(
        k in norm_draft for k in ("حرمان", "حرمانه", "تخفيض اجر", "عن الحد الادنى", "اسقاط حق", "التنازل عن حقوق")
    )
    exist_protects_rights = ("PROHIBITION" in exist_mods) and any(
        k in norm_exist for k in ("المساس", "الحد الادنى", "الحقوق", "حقوق", "اجر", "اجور")
    )
    rights_deprivation_clash = draft_deprives_rights and exist_protects_rights and len(shared_terms) >= 2

    topic_clash = polarity_clash and exceeds_limit and len(shared_terms) >= 1 and ("PROHIBITION" in exist_mods or "PROHIBITION" in draft_mods)
    if (
        ((polarity_clash or numeric_mismatch or explicit_abrogation or condition_negation_clash or rights_deprivation_clash) and len(shared_terms) >= 2 and not is_lex_specialis)
        or (topic_clash and not is_lex_specialis)
    ):
        category = "ACTUAL_LEGAL_CONFLICT"
        severity = "HIGH"
        reasons = []
        if polarity_clash:
            reasons.append(
                "\u062a\u0636\u0627\u0631\u0628 \u0641\u064a \u0627\u0644\u0642\u0637\u0628 \u0627\u0644\u0625\u0644\u0632\u0627\u0645\u064a (Deontic Polarity Clash): "
                f"\u0627\u0644\u0646\u0635 \u0627\u0644\u0645\u0642\u062a\u0631\u062d \u064a\u0633\u062a\u062e\u062f\u0645 ({', '.join(draft_meta['triggers'])}) "
                f"\u0628\u064a\u0646\u0645\u0627 \u0627\u0644\u0646\u0635 \u0627\u0644\u0646\u0627\u0641\u0630 \u064a\u0633\u062a\u062e\u062f\u0645 ({', '.join(exist_meta['triggers'])}) "
                "\u062d\u0648\u0644 \u0646\u0641\u0633 \u0627\u0644\u0648\u0627\u0642\u0639\u0629 \u0627\u0644\u0642\u0627\u0646\u0648\u0646\u064a\u0629."
            )
        if numeric_mismatch:
            disc_desc = "; ".join(
                f"{u}: ({', '.join(dv)}) vs ({', '.join(ev)})" for u, dv, ev in unit_discrepancies
            )
            reasons.append(
                "\u062a\u0636\u0627\u0631\u0628 \u0641\u064a \u0627\u0644\u062d\u062f\u0648\u062f \u0627\u0644\u0631\u0642\u0645\u064a\u0629/\u0627\u0644\u0632\u0645\u0646\u064a\u0629 \u0644\u0630\u0627\u062a \u0627\u0644\u0648\u062d\u062f\u0629: "
                f"[{disc_desc}]."
            )
        if explicit_abrogation:
            reasons.append("\u064a\u062a\u0636\u0645\u0646 \u0627\u0644\u0646\u0635 \u0627\u0644\u0645\u0642\u062a\u0631\u062d \u0635\u064a\u0627\u063a\u0629 \u0625\u0644\u063a\u0627\u0621 \u0623\u0648 \u062a\u0639\u0637\u064a\u0644 \u0635\u0631\u064a\u062d \u0644\u0623\u062d\u0643\u0627\u0645 \u0646\u0627\u0641\u0630\u0629.")
        if condition_negation_clash:
            reasons.append("نفي الشرط القانوني المقيد للإباحة (Condition-Negation Clash): النص النافذ يعلّق الإباحة على شرط إلزامي بينما النص المقترح يجيز الفعل مع إسقاط ذلك الشرط.")
        if rights_deprivation_clash:
            reasons.append("تعارض انتقاص الحقوق والضمانات الإلزامية: النص المقترح يجيز الحرمان أو النزول عن الحد الأدنى المقرر قانوناً بينما يحظر النص النافذ المساس بتلك الحقوق.")
        explanation = " ".join(reasons)
    elif len(shared_terms) >= 3 or (len(shared_terms) >= 2 and similarity_score >= 0.55):
        category = "OVERLAPPING_PROVISION"
        severity = "MEDIUM" if is_lex_specialis else "LOW"
        if is_lex_specialis:
            explanation = (
                "\u062a\u062f\u0627\u062e\u0644 \u0645\u0648\u0636\u0648\u0639\u064a \u0645\u0639 \u062a\u062e\u0635\u064a\u0635 \u0642\u0627\u0646\u0648\u0646\u064a \u0645\u0634\u0631\u0648\u0639 (Lex Specialis): "
                f"\u064a\u062a\u0646\u0627\u0648\u0644 \u0627\u0644\u0646\u0635\u0627\u0646 \u0630\u0627\u062a \u0627\u0644\u0645\u0648\u0636\u0648\u0639 ({', '.join(shared_terms[:5])}) \u0645\u0639 \u0648\u062c\u0648\u062f \u0623\u062f\u0627\u0629 \u0627\u0633\u062a\u062b\u0646\u0627\u0621/\u062a\u062e\u0635\u064a\u0635 \u062a\u0645\u0646\u0639 \u0627\u0644\u062a\u0639\u0627\u0631\u0636 \u0627\u0644\u0641\u0639\u0644\u064a."
            )
        else:
            explanation = (
                "\u062a\u062f\u0627\u062e\u0644 \u0645\u0648\u0636\u0648\u0639\u064a \u0645\u062a\u0648\u0627\u0641\u0642 (Overlapping Legal Provision): "
                f"\u064a\u0646\u0638\u0645 \u0627\u0644\u0646\u0635\u0627\u0646 \u0630\u0627\u062a \u0627\u0644\u0648\u0627\u0642\u0639\u0629 ({', '.join(shared_terms[:5])}) "
                "\u062f\u0648\u0646 \u062a\u0646\u0627\u0642\u0636 \u0628\u064a\u0646 \u0627\u0644\u062d\u0638\u0631 \u0648\u0627\u0644\u0625\u0628\u0627\u062d\u0629 \u0623\u0648 \u062a\u0636\u0627\u0631\u0628 \u0631\u0642\u0645\u064a."
            )
    else:
        category = "SEMANTIC_SIMILARITY_ONLY"
        severity = "NONE"
        explanation = (
            "\u062a\u0634\u0627\u0628\u0647 \u062f\u0644\u0627\u0644\u064a \u0639\u0627\u0645 \u0641\u0642\u0637 (Semantic Similarity Only): "
            f"\u064a\u0634\u062a\u0631\u0643 \u0627\u0644\u0646\u0635\u0627\u0646 \u0641\u064a \u0627\u0644\u0633\u064a\u0627\u0642 \u0627\u0644\u0625\u062f\u0627\u0631\u064a \u0627\u0644\u0639\u0627\u0645 (\u062f\u0631\u062c\u0629 \u0627\u0644\u062a\u0634\u0627\u0628\u0647: {similarity_score:.3f}) "
            "\u062f\u0648\u0646 \u062a\u0646\u0638\u064a\u0645 \u0646\u0641\u0633 \u0627\u0644\u0648\u0627\u0642\u0639\u0629 \u0627\u0644\u0642\u0627\u0646\u0648\u0646\u064a\u0629 \u0623\u0648 \u0648\u062c\u0648\u062f \u0623\u064a \u062a\u0639\u0627\u0631\u0636."
        )

    return {
        "classification": category,
        "severity": severity,
        "semantic_similarity": round(float(similarity_score), 3),
        "explanation_ar": explanation,
        "legal_diagnostics": {
            "draft_modality": draft_meta["modalities"],
            "draft_triggers": draft_meta["triggers"],
            "existing_modality": exist_meta["modalities"],
            "existing_triggers": exist_meta["triggers"],
            "polarity_clash": polarity_clash,
            "numeric_mismatch": numeric_mismatch,
            "unit_discrepancies": [
                {"unit": u, "draft": dv, "existing": ev} for u, dv, ev in unit_discrepancies
            ],
            "lex_specialis_exception": is_lex_specialis,
            "shared_legal_terms": shared_terms[:8],
        },
        "evidence": {
            "article_id": existing_article.get("id"),
            "legislation_title": existing_article.get("legislation_title") or existing_article.get("title"),
            "article_number": existing_article.get("article_number"),
            "article_status": existing_article.get("status", "active"),
            "draft_clause_evidence": extract_relevant_clause(draft_text, shared_terms),
            "existing_clause_evidence": extract_relevant_clause(existing_text, shared_terms),
        },
    }


def _extract_score(cand: Dict[str, Any]) -> float:
    for key in ("final_score", "combined_score", "rerank_score", "semantic_score", "similarity", "score"):
        val = cand.get(key)
        if isinstance(val, (int, float)) and val > 0:
            return float(val)
    return 0.0


def analyze_draft_against_candidates(draft_text: str, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    priority = {"ACTUAL_LEGAL_CONFLICT": 0, "OVERLAPPING_PROVISION": 1, "SEMANTIC_SIMILARITY_ONLY": 2}
    results = []
    for cand in candidates:
        sim = _extract_score(cand)
        results.append(classify_legal_relationship(draft_text, cand, sim))
    results.sort(key=lambda x: (priority.get(x["classification"], 9), -x["semantic_similarity"]))
    return results


def run_deterministic_audit_pipeline(eng: Any, clause_text: str, limit: int = 8) -> List[Dict[str, Any]]:
    """Shared deterministic retrieval + conflict classification pipeline used by both /audit and benchmark_eval."""
    clean_q = (clause_text or "").strip()
    if not clean_q:
        return []
    candidates = eng.search_articles(clean_q, min_score=2.0)[:limit]
    for cand in candidates:
        if not cand.get("similarity") and hasattr(eng, "compute_cosine_similarity"):
            cand["similarity"] = round(float(eng.compute_cosine_similarity(clean_q, cand)), 4)
        elif cand.get("cosine_similarity") and not cand.get("similarity"):
            cand["similarity"] = round(float(cand["cosine_similarity"]), 4)
    return analyze_draft_against_candidates(clean_q, candidates)
