from typing import Any, Dict, List


def extract_amendment_history(article: Dict[str, Any], engine: Any = None) -> Dict[str, Any]:
    relations = article.get("relations") or []
    events: List[Dict[str, Any]] = []

    for rel in relations:
        if not isinstance(rel, dict):
            continue
        rel_type = str(rel.get("relation_type") or rel.get("type") or "").strip()
        target_ref = str(rel.get("target_ref") or rel.get("target_id") or "").strip()
        note = str(rel.get("note") or rel.get("description") or "").strip()
        rel_upper = rel_type.upper()

        if any(k in rel_upper for k in ("AMEND", "REPEAL", "SUPERSED", "ABROGAT", "MODIF", "REPLACE")):
            role = "AMENDMENT_OR_ABROGATION"
        else:
            role = "CROSS_REFERENCE"

        target_article_meta = None
        if engine is not None and target_ref and hasattr(engine, "articles_by_id"):
            tgt = engine.articles_by_id.get(target_ref)
            if isinstance(tgt, dict):
                target_article_meta = {
                    "id": tgt.get("id"),
                    "legislation_title": tgt.get("legislation_title"),
                    "article_number": tgt.get("article_number"),
                    "status": tgt.get("status"),
                }

        events.append({
            "relation_type": rel_type,
            "role": role,
            "target_ref": target_ref,
            "note": note,
            "target_article": target_article_meta,
        })

    amendment_events = [e for e in events if e["role"] == "AMENDMENT_OR_ABROGATION"]
    is_amended_or_linked = len(amendment_events) > 0

    if amendment_events:
        summary_ar = (
            f"\u062a\u0631\u062a\u0628\u0637 \u0647\u0630\u0647 \u0627\u0644\u0645\u0627\u062f\u0629 \u0628\u0640 ({len(amendment_events)}) "
            "\u0639\u0644\u0627\u0642\u0629 \u062a\u0639\u062f\u064a\u0644/\u0625\u0644\u063a\u0627\u0621 \u0641\u064a \u0627\u0644\u0631\u0633\u0645 \u0627\u0644\u0628\u064a\u0627\u0646\u064a \u0627\u0644\u062a\u0634\u0631\u064a\u0639\u064a."
        )
    elif events:
        summary_ar = (
            f"\u0644\u0647\u0630\u0647 \u0627\u0644\u0645\u0627\u062f\u0629 ({len(events)}) "
            "\u0625\u062d\u0627\u0644\u0629/\u0639\u0644\u0627\u0642\u0629 \u0645\u0631\u062c\u0639\u064a\u0629 \u0645\u0633\u062c\u0644\u0629 \u062f\u0648\u0646 \u062a\u0639\u062f\u064a\u0644 \u0645\u0628\u0627\u0634\u0631 \u0645\u0633\u062c\u0644."
        )
    else:
        summary_ar = "\u0644\u0627 \u062a\u0648\u062c\u062f \u0639\u0644\u0627\u0642\u0627\u062a \u062a\u0639\u062f\u064a\u0644 \u0645\u0633\u062c\u0644\u0629 \u0644\u0647\u0630\u0647 \u0627\u0644\u0645\u0627\u062f\u0629."

    return {
        "article_id": article.get("id"),
        "article_number": str(article.get("article_number") or ""),
        "legislation_title": str(article.get("legislation_title") or ""),
        "version_label": (
            f"\u0646\u0633\u062e\u0629 \u0645\u062a\u0627\u0628\u0639\u0629 \u0627\u0644\u062a\u0639\u062f\u064a\u0644 ({article.get('law_year') or '\u0633\u0627\u0631\u064a'})"
            if is_amended_or_linked
            else f"\u0627\u0644\u0646\u0633\u062e\u0629 \u0627\u0644\u0645\u0641\u0647\u0631\u0633\u0629 ({article.get('law_year') or '\u0633\u0627\u0631\u064a'})"
        ),
        "has_amendment_history": is_amended_or_linked,
        "amendment_count": len(amendment_events),
        "total_relations": len(events),
        "events": events,
        "summary_ar": summary_ar,
    }


def extract_articles_amendment_histories(articles: List[Dict[str, Any]], engine: Any = None) -> List[Dict[str, Any]]:
    return [extract_amendment_history(art, engine=engine) for art in articles]
