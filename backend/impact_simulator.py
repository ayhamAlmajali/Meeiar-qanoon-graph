from __future__ import annotations

from typing import Any
from conflict_analyzer import analyze_draft_against_candidates


SEVERITY_ORDER = {
    "CRITICAL_REVIEW": 0,
    "HIGH_REVIEW": 1,
    "ADVISORY_REVIEW": 2,
}


def _resolve_target_node(engine: Any, node_id: str | None, article_number: str | None, legislation_title: str | None) -> dict[str, Any] | None:
    if node_id and node_id in engine.nodes:
        return engine.nodes[node_id]

    clean_num = (article_number or "").strip()
    clean_title = (legislation_title or "").strip()

    if clean_num:
        for node in engine.nodes.values():
            art_num = str(node.get("article_number", "")).strip()
            leg_title = str(node.get("legislation_title", "")).strip()
            if art_num == clean_num and (not clean_title or clean_title in leg_title):
                return node

    if node_id:
        return engine.get_article_by_id_or_number(node_id)
    if clean_num:
        return engine.get_article_by_id_or_number(clean_num)
    return None


def simulate_legislative_impact(
    engine: Any,
    node_id: str | None = None,
    article_number: str | None = None,
    legislation_title: str | None = None,
    proposed_amendment_text: str = "",
    max_depth: int = 3,
) -> dict[str, Any]:
    target = _resolve_target_node(engine, node_id, article_number, legislation_title)
    if not target:
        raise ValueError("تعذر العثور على المادة المستهدفة بالتعديل في قاعدة البيانات التشريعية.")

    tid = target["id"]
    chain = engine.trace_impact_chain(tid, max_depth=max_depth)

    # Collect direct references/implements neighbors as well so executive instruments are never missed
    candidates: dict[str, dict[str, Any]] = {}
    for n in chain.get("impacted_nodes", []):
        candidates[n["id"]] = {"node": n, "relations": set(), "depth": 1, "notes": []}

    for p in chain.get("impact_paths", []):
        for nid, entry in candidates.items():
            if entry["node"].get("label") == p.get("to") or nid == p.get("to"):
                entry["relations"].add(p.get("relation_type", "related"))
                entry["depth"] = min(entry["depth"], int(p.get("depth", 1)))
                if p.get("note"):
                    entry["notes"].append(p["note"])

    for edge in engine.adjacency.get(tid, []):
        nxt = edge.get("target")
        if nxt and nxt in engine.nodes and nxt != tid:
            entry = candidates.setdefault(
                nxt,
                {"node": engine.nodes[nxt], "relations": set(), "depth": 1, "notes": []},
            )
            entry["relations"].add(edge.get("relation_type", "references"))
            if edge.get("note"):
                entry["notes"].append(edge["note"])

    # Optional deontic conflict check if proposed amendment text is provided
    conflict_by_id: dict[str, dict[str, Any]] = {}
    clean_amendment = (proposed_amendment_text or "").strip()
    if clean_amendment and candidates:
        cand_articles = [entry["node"] for entry in candidates.values()]
        deontic_res = analyze_draft_against_candidates(clean_amendment, cand_articles)
        findings = deontic_res if isinstance(deontic_res, list) else deontic_res.get("findings", [])
        for item in findings:
            aid = item.get("article_id") or item.get("id")
            if aid:
                conflict_by_id[aid] = item

    impacted_items: list[dict[str, Any]] = []
    for nid, entry in candidates.items():
        node = entry["node"]
        rels = sorted(entry["relations"])
        deontic_finding = conflict_by_id.get(nid)
        has_deontic_clash = bool(deontic_finding and deontic_finding.get("classification") == "ACTUAL_LEGAL_CONFLICT")

        if has_deontic_clash or "incoming_issued_under" in rels or "implements" in rels:
            severity = "CRITICAL_REVIEW"
            action_ar = "مراجعة إلزامية: تعديل المادة الأساسية يؤثر مباشرة على السند التنفيذي أو ينشئ تعارضاً قانونياً."
        elif any(r in rels for r in ("amends", "repeals", "contradicts", "possible_implicit_repeal", "references")):
            severity = "HIGH_REVIEW"
            action_ar = "مراجعة صياغية: يوجد إحالة أو تعديل مرتبط يستوجب تحديث الإحالات التشريعية."
        else:
            severity = "ADVISORY_REVIEW"
            action_ar = "مراجعة استشارية: تقاطع موضوعي مع المادة المستهدفة بالتعديل."

        impacted_items.append({
            "article_id": nid,
            "article_number": node.get("article_number"),
            "legislation_title": node.get("legislation_title"),
            "legislation_type": node.get("legislation_type"),
            "status": node.get("status", "active"),
            "severity": severity,
            "relation_types": rels,
            "hop_depth": entry["depth"],
            "recommended_action_ar": action_ar,
            "deontic_conflict": deontic_finding,
            "excerpt": (node.get("text") or "")[:240],
        })

    impacted_items.sort(key=lambda x: (SEVERITY_ORDER.get(x["severity"], 9), x["hop_depth"], str(x["article_number"])))

    critical_count = sum(1 for i in impacted_items if i["severity"] == "CRITICAL_REVIEW")
    high_count = sum(1 for i in impacted_items if i["severity"] == "HIGH_REVIEW")
    advisory_count = sum(1 for i in impacted_items if i["severity"] == "ADVISORY_REVIEW")

    summary_ar = (
        f"محاكاة تعديل المادة ({target.get('article_number')}) من ({target.get('legislation_title')}): "
        f"تم رصد ({len(impacted_items)}) مادة/نظام مرتبط يستحق المراجعة "
        f"({critical_count} حرجة، {high_count} عالية الأولوية، {advisory_count} استشارية)."
    )

    return {
        "scenario": "WHAT_HAPPENS_IF",
        "target_article": {
            "id": tid,
            "article_number": target.get("article_number"),
            "legislation_title": target.get("legislation_title"),
            "legislation_type": target.get("legislation_type"),
            "status": target.get("status", "active"),
            "text": target.get("text", ""),
        },
        "proposed_amendment_text": clean_amendment,
        "summary_ar": summary_ar,
        "metrics": {
            "total_impacted": len(impacted_items),
            "critical_review": critical_count,
            "high_review": high_count,
            "advisory_review": advisory_count,
            "max_depth": max_depth,
        },
        "impacted_provisions": impacted_items,
        "impact_paths": chain.get("impact_paths", []),
    }
