from __future__ import annotations

import os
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
        matches = []
        for node in engine.nodes.values():
            art_num = str(node.get("article_number", "")).strip()
            leg_title = str(node.get("legislation_title", "")).strip()
            if art_num == clean_num and (not clean_title or clean_title in leg_title):
                matches.append((len(engine.adjacency.get(node["id"], [])), node))
        if matches:
            matches.sort(key=lambda x: x[0], reverse=True)
            return matches[0][1]

    if node_id:
        return engine.get_article_by_id_or_number(node_id)
    if clean_num:
        return engine.get_article_by_id_or_number(clean_num)
    return None


def _synthesize_impact_brief_ar(
    target: dict[str, Any],
    proposed_amendment: str,
    impacted_items: list[dict[str, Any]],
) -> str:
    critical = [i for i in impacted_items if i["severity"] == "CRITICAL_REVIEW"]
    high = [i for i in impacted_items if i["severity"] == "HIGH_REVIEW"]
    advisory = [i for i in impacted_items if i["severity"] == "ADVISORY_REVIEW"]

    api_key = (os.getenv("GROQ_API_KEY") or "").strip()
    if api_key and impacted_items:
        try:
            from groq import Groq
            client = Groq(api_key=api_key)
            top_lines = "\n".join(
                f"- {i['legislation_title']} (\u0627\u0644\u0645\u0627\u062f\u0629 {i['article_number']}): \u062a\u0635\u0646\u064a\u0641 {i['severity']}\u060c \u0639\u0644\u0627\u0642\u0627\u062a {','.join(i['relation_types'])}"
                for i in impacted_items[:8]
            )
            prompt = (
                "\u0623\u0646\u062a \u0645\u0633\u062a\u0634\u0627\u0631 \u062a\u0634\u0631\u064a\u0639\u064a \u0623\u0631\u062f\u0646\u064a \u062e\u0628\u064a\u0631. \u0627\u0643\u062a\u0628 \u062a\u062d\u0644\u064a\u0644\u0627\u064b \u062a\u0646\u0641\u064a\u0630\u064a\u0627\u064b \u0645\u0648\u062c\u0632\u0627\u064b (3 \u0625\u0644\u0649 4 \u062c\u0645\u0644 \u0639\u0631\u0628\u064a\u0629 \u062f\u0642\u064a\u0642\u0629) \u064a\u0634\u0631\u062d \u0623\u062b\u0631 \u062a\u0639\u062f\u064a\u0644 \u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0645\u0633\u062a\u0647\u062f\u0641\u0629 \u0639\u0644\u0649 \u0627\u0644\u0645\u0646\u0638\u0648\u0645\u0629 \u0627\u0644\u062a\u0634\u0631\u064a\u0639\u064a\u0629 \u0627\u0644\u0645\u0631\u062a\u0628\u0637\u0629.\n"
                f"\u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0645\u0633\u062a\u0647\u062f\u0641\u0629: \u0627\u0644\u0645\u0627\u062f\u0629 ({target.get('article_number')}) \u0645\u0646 {target.get('legislation_title')}\n"
                f"\u0646\u0635\u0647\u0627 \u0627\u0644\u062d\u0627\u0644\u064a: {(target.get('text') or '')[:350]}\n"
                f"\u0646\u0635 \u0627\u0644\u062a\u0639\u062f\u064a\u0644 \u0627\u0644\u0645\u0642\u062a\u0631\u062d: {proposed_amendment or '\u062a\u0639\u062f\u064a\u0644 \u062a\u0634\u0631\u064a\u0639\u064a \u0639\u0627\u0645 \u0639\u0644\u0649 \u0623\u062d\u0643\u0627\u0645 \u0627\u0644\u0645\u0627\u062f\u0629'}\n"
                f"\u0623\u0628\u0631\u0632 \u0627\u0644\u0645\u0648\u0627\u062f \u0648\u0627\u0644\u0623\u0646\u0638\u0645\u0629 \u0627\u0644\u0645\u062a\u0623\u062b\u0631\u0629 ({len(impacted_items)} \u0625\u062c\u0645\u0627\u0644\u0627\u064b):\n{top_lines}\n"
                "\u0627\u0630\u0643\u0631 \u0628\u0648\u0636\u0648\u062d: (1) \u0627\u0644\u0645\u062e\u0627\u0637\u0631 \u0639\u0644\u0649 \u0627\u0644\u0623\u0646\u0638\u0645\u0629/\u0627\u0644\u062a\u0639\u0644\u064a\u0645\u0627\u062a \u0627\u0644\u062a\u0646\u0641\u064a\u0630\u064a\u0629 \u0623\u0648 \u0627\u0644\u0645\u0648\u0627\u062f \u0627\u0644\u0645\u062d\u064a\u0644\u0629\u060c (2) \u0627\u0644\u0625\u062c\u0631\u0627\u0621 \u0627\u0644\u062a\u0634\u0631\u064a\u0639\u064a \u0627\u0644\u0648\u0627\u062c\u0628 \u0627\u062a\u062e\u0627\u0630\u0647 \u0642\u0628\u0644 \u0625\u0642\u0631\u0627\u0631 \u0627\u0644\u062a\u0639\u062f\u064a\u0644."
            )
            resp = client.chat.completions.create(
                model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=320,
            )
            text = (resp.choices[0].message.content or "").strip()
            if text:
                return text
        except Exception:
            pass

    if not impacted_items:
        return (
            f"\u062a\u0639\u062f\u064a\u0644 \u0627\u0644\u0645\u0627\u062f\u0629 ({target.get('article_number')}) \u0645\u0646 ({target.get('legislation_title')}) \u0644\u0627 \u064a\u0638\u0647\u0631 \u0627\u0631\u062a\u0628\u0627\u0637\u0627\u062a \u062a\u0634\u0631\u064a\u0639\u064a\u0629 \u0645\u0628\u0627\u0634\u0631\u0629 \u0641\u064a \u0627\u0644\u0631\u0633\u0645 \u0627\u0644\u0628\u064a\u0627\u0646\u064a \u0627\u0644\u062d\u0627\u0644\u064a\u060c "
            "\u0648\u0645\u0639 \u0630\u0644\u0643 \u064a\u064f\u0648\u0635\u0649 \u0628\u0645\u0631\u0627\u062c\u0639\u0629 \u0627\u0644\u0642\u0631\u0627\u0631\u0627\u062a \u0627\u0644\u0648\u0632\u0627\u0631\u064a\u0629 \u0630\u0627\u062a \u0627\u0644\u0635\u0644\u0629 \u0642\u0628\u0644 \u0627\u0644\u0646\u0634\u0631 \u0641\u064a \u0627\u0644\u062c\u0631\u064a\u062f\u0629 \u0627\u0644\u0631\u0633\u0645\u064a\u0629."
        )

    parts = [
        f"\u064a\u0643\u0634\u0641 \u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0623\u062b\u0631 \u0627\u0644\u062a\u0634\u0631\u064a\u0639\u064a \u0644\u062a\u0639\u062f\u064a\u0644 \u0627\u0644\u0645\u0627\u062f\u0629 ({target.get('article_number')}) \u0645\u0646 ({target.get('legislation_title')}) \u0639\u0646 \u062a\u0623\u062b\u0631 ({len(impacted_items)}) \u0646\u0635 \u062a\u0634\u0631\u064a\u0639\u064a \u0645\u0631\u062a\u0628\u0637."
    ]
    if critical:
        sample = "\u060c ".join(f"\u0627\u0644\u0645\u0627\u062f\u0629 ({x['article_number']}) \u0645\u0646 {x['legislation_title']}" for x in critical[:2])
        parts.append(f"\u062a\u0648\u062c\u062f ({len(critical)}) \u062d\u0627\u0644\u0629 \u062d\u0631\u062c\u0629 \u062a\u0633\u062a\u0648\u062c\u0628 \u062a\u062f\u062e\u0644\u0627\u064b \u0625\u0644\u0632\u0627\u0645\u064a\u0627\u064b \u0644\u0623\u0646\u0647\u0627 \u062a\u0633\u062a\u0646\u062f \u062a\u0646\u0641\u064a\u0630\u064a\u0627\u064b \u0625\u0644\u0649 \u0647\u0630\u0647 \u0627\u0644\u0645\u0627\u062f\u0629 \u0623\u0648 \u062a\u062a\u0639\u0627\u0631\u0636 \u0645\u0639 \u0627\u0644\u062a\u0639\u062f\u064a\u0644 \u0627\u0644\u0645\u0642\u062a\u0631\u062d\u060c \u0623\u0628\u0631\u0632\u0647\u0627: {sample}.")
    if high:
        parts.append(f"\u0643\u0645\u0627 \u0631\u064f\u0635\u062f\u062a ({len(high)}) \u0645\u0627\u062f\u0629 \u0630\u0627\u062a \u0623\u0648\u0644\u0648\u064a\u0629 \u0639\u0627\u0644\u064a\u0629 \u062a\u062a\u0636\u0645\u0646 \u0625\u062d\u0627\u0644\u0627\u062a \u0635\u0631\u064a\u062d\u0629 \u0623\u0648 \u062a\u0639\u062f\u064a\u0644\u0627\u062a \u0645\u062a\u0628\u0627\u062f\u0644\u0629 \u062a\u0633\u062a\u0648\u062c\u0628 \u062a\u0648\u062d\u064a\u062f \u0627\u0644\u0635\u064a\u0627\u063a\u0629.")
    if advisory and not critical and not high:
        parts.append(f"\u062c\u0645\u064a\u0639 \u0627\u0644\u0627\u0631\u062a\u0628\u0627\u0637\u0627\u062a \u0627\u0644\u0645\u0631\u0635\u0648\u062f\u0629 ({len(advisory)}) \u062a\u0645\u062b\u0644 \u062a\u0642\u0627\u0637\u0639\u0627\u062a \u0645\u0648\u0636\u0648\u0639\u064a\u0629 \u062a\u0633\u062a\u062f\u0639\u064a \u0645\u0631\u0627\u062c\u0639\u0629 \u0627\u0633\u062a\u0634\u0627\u0631\u064a\u0629 \u0644\u0636\u0645\u0627\u0646 \u0627\u0646\u0633\u062c\u0627\u0645 \u0627\u0644\u0646\u0635\u0648\u0635.")
    return " ".join(parts)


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
        raise ValueError("\u062a\u0639\u0630\u0631 \u0627\u0644\u0639\u062b\u0648\u0631 \u0639\u0644\u0649 \u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0645\u0633\u062a\u0647\u062f\u0641\u0629 \u0628\u0627\u0644\u062a\u0639\u062f\u064a\u0644 \u0641\u064a \u0642\u0627\u0639\u062f\u0629 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u062a\u0634\u0631\u064a\u0639\u064a\u0629.")

    tid = target["id"]
    chain = engine.trace_impact_chain(tid, max_depth=max_depth)

    def _canon_rel(rel: str) -> str:
        return rel.removeprefix("incoming_") if rel else "related"

    def _pair_key(a: str, b: str, rel: str) -> tuple:
        crel = _canon_rel(rel)
        # Symmetric relations like overlaps_with should never appear twice in opposite directions
        if crel == "overlaps_with":
            return (tuple(sorted((a, b))), crel)
        return ((a, b), crel)

    candidates: dict[str, dict[str, Any]] = {}
    paths: list[dict[str, Any]] = []
    seen_path_keys: set[tuple] = set()

    for n in chain.get("impacted_nodes", []):
        candidates[n["id"]] = {"node": n, "relations": set(), "depth": 1, "notes": []}

    for p in chain.get("impact_paths", []):
        src_lbl = (p.get("from") or "").strip()
        tgt_lbl = (p.get("to") or "").strip()
        rtype = p.get("relation_type", "related")
        pkey = _pair_key(src_lbl, tgt_lbl, rtype)
        if pkey not in seen_path_keys:
            seen_path_keys.add(pkey)
            paths.append({
                "from": src_lbl,
                "to": tgt_lbl,
                "relation_type": rtype,
                "note": p.get("note", ""),
                "depth": int(p.get("depth", 1)),
            })
        for nid, entry in candidates.items():
            if entry["node"].get("label") == tgt_lbl or nid == tgt_lbl:
                entry["relations"].add(rtype)
                entry["depth"] = min(entry["depth"], int(p.get("depth", 1)))
                if p.get("note"):
                    entry["notes"].append(p["note"])

    for edge in engine.adjacency.get(tid, []):
        nxt = edge.get("target")
        if nxt and nxt in engine.nodes and nxt != tid:
            rtype = edge.get("relation_type", "references")
            entry = candidates.setdefault(
                nxt,
                {"node": engine.nodes[nxt], "relations": set(), "depth": 1, "notes": []},
            )
            entry["relations"].add(rtype)
            if edge.get("note"):
                entry["notes"].append(edge["note"])

            src_lbl = (edge.get("source_label") or target.get("label") or tid).strip()
            tgt_lbl = (edge.get("target_label") or engine.nodes[nxt].get("label") or nxt).strip()
            pkey = _pair_key(src_lbl, tgt_lbl, rtype)
            if pkey not in seen_path_keys:
                seen_path_keys.add(pkey)
                paths.append({
                    "from": src_lbl,
                    "to": tgt_lbl,
                    "relation_type": rtype,
                    "note": edge.get("note", ""),
                    "depth": 1,
                })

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

        if has_deontic_clash or any(r in rels for r in ("incoming_implements", "implements", "incoming_issued_under")):
            severity = "CRITICAL_REVIEW"
            if has_deontic_clash:
                expl = deontic_finding.get("explanation_ar") or "\u064a\u062c\u0628 \u062a\u0639\u062f\u064a\u0644 \u0627\u0644\u0646\u0635 \u0623\u0648 \u0627\u0633\u062a\u062b\u0646\u0627\u0621 \u0647\u0630\u0647 \u0627\u0644\u0645\u0627\u062f\u0629 \u0635\u0631\u0627\u062d\u0629\u064b."
                action_ar = f"\u062a\u0639\u0627\u0631\u0636 \u062f\u064a\u0648\u0646\u062a\u064a \u0645\u0628\u0627\u0634\u0631 \u0645\u0639 \u0627\u0644\u062a\u0639\u062f\u064a\u0644 \u0627\u0644\u0645\u0642\u062a\u0631\u062d: {expl}"
            else:
                action_ar = "\u0645\u0631\u0627\u062c\u0639\u0629 \u0625\u0644\u0632\u0627\u0645\u064a\u0629: \u062a\u0648\u062c\u062f \u0623\u0646\u0638\u0645\u0629 \u0623\u0648 \u062a\u0639\u0644\u064a\u0645\u0627\u062a \u0635\u0627\u062f\u0631\u0629 \u0627\u0633\u062a\u0646\u0627\u062f\u0627\u064b \u0644\u0647\u0630\u0647 \u0627\u0644\u0645\u0627\u062f\u0629 \u0648\u0642\u062f \u062a\u0641\u0642\u062f \u0633\u0646\u062f\u0647\u0627 \u0627\u0644\u062a\u0634\u0631\u064a\u0639\u064a \u0639\u0646\u062f \u0627\u0644\u062a\u0639\u062f\u064a\u0644."
        elif any(r in rels for r in ("amends", "incoming_amends", "repeals", "incoming_repeals", "contradicts", "possible_implicit_repeal", "references", "incoming_references")):
            severity = "HIGH_REVIEW"
            action_ar = "\u0645\u0631\u0627\u062c\u0639\u0629 \u0635\u064a\u0627\u063a\u064a\u0629 \u0639\u0627\u0644\u064a\u0629 \u0627\u0644\u0623\u0648\u0644\u0648\u064a\u0629: \u064a\u0648\u062c\u062f \u0625\u062d\u0627\u0644\u0629 \u062a\u0634\u0631\u064a\u0639\u064a\u0629 \u0623\u0648 \u062a\u0639\u062f\u064a\u0644 \u0645\u0631\u062a\u0628\u0637 \u064a\u0633\u062a\u0648\u062c\u0628 \u062a\u062d\u062f\u064a\u062b \u0627\u0644\u0625\u062d\u0627\u0644\u0627\u062a \u0648\u062a\u0648\u062d\u064a\u062f \u0627\u0644\u0645\u0635\u0637\u0644\u062d\u0627\u062a."
        else:
            severity = "ADVISORY_REVIEW"
            action_ar = "\u0645\u0631\u0627\u062c\u0639\u0629 \u0627\u0633\u062a\u0634\u0627\u0631\u064a\u0629: \u062a\u0642\u0627\u0637\u0639 \u0645\u0648\u0636\u0648\u0639\u064a \u0645\u0639 \u0627\u0644\u0645\u0627\u062f\u0629 \u0627\u0644\u0645\u0633\u062a\u0647\u062f\u0641\u0629 \u0628\u0627\u0644\u062a\u0639\u062f\u064a\u0644 \u0644\u0636\u0645\u0627\u0646 \u0639\u062f\u0645 \u0627\u0644\u0627\u0632\u062f\u0648\u0627\u062c\u064a\u0629."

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

    summary_ar = _synthesize_impact_brief_ar(target, clean_amendment, impacted_items)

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
        "impact_paths": paths,
    }
