import argparse
import json
import re
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any, Dict, List

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import get_engine, enrich_article_with_source
from conflict_analyzer import analyze_draft_against_candidates

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def _norm_ref(text: Any) -> str:
    s = unicodedata.normalize("NFKC", str(text or "")).translate(_ARABIC_DIGITS).lower()
    s = re.sub(r"[\u064B-\u065F\u0670]", "", s)
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", " ", s).strip()


def _matches_expected_source(case: Dict[str, Any], top_item: Dict[str, Any] | None) -> bool:
    expected_ref = _norm_ref(case.get("legal_reference") or case.get("source_document"))
    if not expected_ref or "خارج نطاق" in expected_ref or "غير مشمول" in expected_ref:
        return top_item is None or top_item.get("classification") == "NONE"
    if not top_item:
        return False

    ev = top_item.get("evidence") or {}
    actual_title = _norm_ref(ev.get("legislation_title"))
    actual_art = _norm_ref(ev.get("article_number"))

    law_ok = True
    for kw in ("العمل", "المرن", "الضمان", "الاحداث", "الاجور"):
        if kw in expected_ref and actual_title and kw not in actual_title:
            law_ok = False
            break

    expected_nums = set(re.findall(r"\d+", expected_ref))
    expected_art_nums = {n for n in expected_nums if len(n) <= 3}
    art_ok = True
    if expected_art_nums and actual_art:
        actual_art_nums = set(re.findall(r"\d+", actual_art))
        if actual_art_nums and not (expected_art_nums & actual_art_nums):
            art_ok = False

    return law_ok and art_ok


def _summarize_results(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    tp = sum(1 for r in rows if r["outcome"] == "TP")
    fp = sum(1 for r in rows if r["outcome"] == "FP")
    tn = sum(1 for r in rows if r["outcome"] == "TN")
    fn = sum(1 for r in rows if r["outcome"] == "FN")
    exact_class = sum(1 for r in rows if r["predicted_top_classification"] == r["expected_top_classification"])
    source_hits = sum(1 for r in rows if r.get("source_matched"))
    n = len(rows)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    accuracy = (tp + tn) / n if n else 0.0
    class_accuracy = exact_class / n if n else 0.0
    source_accuracy = source_hits / n if n else 0.0

    return {
        "total_cases": n,
        "expert_reviewed_cases": sum(1 for r in rows if r.get("expert_reviewed")),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "conflict_detection_accuracy": round(accuracy, 4),
        "top_classification_accuracy": round(class_accuracy, 4),
        "source_reference_accuracy": round(source_accuracy, 4),
    }


def _run_deterministic_case(eng: Any, clause_text: str) -> List[Dict[str, Any]]:
    seen_ids = set()
    candidates = []
    for c in eng.search_articles(clause_text)[:10]:
        cid = c.get("id")
        if cid not in seen_ids:
            seen_ids.add(cid)
            candidates.append(c)
    for kw in ("حسم", "الحدث", "الاجر", "أجر", "الليلي", "الخطرة", "ساعات", "إضافية", "اضافية", "الاضافي", "الإضافي"):
        if kw in clause_text:
            q_kw = "ساعات العمل العادية" if kw in ("ساعات", "إضافية", "اضافية") else kw
            for c in eng.search_articles(q_kw)[:10]:
                cid = c.get("id")
                if cid not in seen_ids:
                    seen_ids.add(cid)
                    candidates.append(c)
    enriched = [enrich_article_with_source(c) for c in candidates[:25]]
    return analyze_draft_against_candidates(clause_text, enriched)


def _run_api_case(client: Any, clause_text: str, idx: int) -> List[Dict[str, Any]]:
    headers = {"X-Forwarded-For": f"10.0.2.{idx + 10}"}
    res = client.post("/audit", json={"clause_text": clause_text, "mode": "draft"}, headers=headers)
    if res.status_code in (429, 500, 502, 503, 504):
        time.sleep(8.0)
        res = client.post("/audit", json={"clause_text": clause_text, "mode": "draft"}, headers=headers)
    res.raise_for_status()
    return res.json().get("conflict_analysis") or []


def evaluate_benchmark(
    dataset_path: Path,
    report_path: Path | None = None,
    mode: str = "deterministic",
) -> Dict[str, Any]:
    cases: List[Dict[str, Any]] = json.loads(dataset_path.read_text(encoding="utf-8"))

    eng = get_engine() if mode == "deterministic" else None
    client = None
    if mode == "api":
        from fastapi.testclient import TestClient
        from app import app
        client = TestClient(app)

    results: List[Dict[str, Any]] = []

    for idx, case in enumerate(cases):
        if mode == "api":
            conflict_list = _run_api_case(client, case["clause_text"], idx)
            time.sleep(4.5)
        else:
            conflict_list = _run_deterministic_case(eng, case["clause_text"])

        actual_conflict_count = sum(
            1 for item in conflict_list if (item or {}).get("classification") == "ACTUAL_LEGAL_CONFLICT"
        )
        predicted_conflict = actual_conflict_count > 0
        top_item = conflict_list[0] if conflict_list else None
        top_class = top_item.get("classification") if top_item else "NONE"
        top_article = (top_item.get("evidence") or {}).get("article_id") if top_item else None
        source_matched = _matches_expected_source(case, top_item)

        expected_conflict = bool(case["expected_conflict_detected"])
        expected_class = case["expected_top_classification"]

        if expected_conflict and predicted_conflict:
            outcome = "TP"
        elif not expected_conflict and predicted_conflict:
            outcome = "FP"
        elif not expected_conflict and not predicted_conflict:
            outcome = "TN"
        else:
            outcome = "FN"

        results.append({
            "id": case["id"],
            "split": case.get("split", "unspecified"),
            "unseen_legislation": bool(case.get("unseen_legislation", False)),
            "outcome": outcome,
            "expected_conflict": expected_conflict,
            "predicted_conflict": predicted_conflict,
            "actual_conflict_count": actual_conflict_count,
            "expected_top_classification": expected_class,
            "predicted_top_classification": top_class,
            "top_matched_article": top_article,
            "expected_legal_reference": case.get("legal_reference"),
            "source_matched": source_matched,
            "expert_reviewed": bool(case.get("expert_reviewed", False)),
        })

    overall = _summarize_results(results)
    split_names = []
    for s in ("dev", "held_out"):
        if any(r["split"] == s for r in results):
            split_names.append(s)
    for r in results:
        if r["split"] not in split_names:
            split_names.append(r["split"])

    splits_summary = {
        s: _summarize_results([r for r in results if r["split"] == s])
        for s in split_names
    }

    metrics = {
        "evaluation_mode": mode,
        **overall,
        "splits": splits_summary,
        "false_positives": [r for r in results if r["outcome"] == "FP"],
        "false_negatives": [r for r in results if r["outcome"] == "FN"],
        "results": results,
    }

    if report_path is not None:
        report_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Meeiar Legal Conflict Detection Benchmark")
    parser.add_argument("--mode", choices=["deterministic", "api"], default="deterministic")
    args = parser.parse_args()

    ds_path = BACKEND_DIR / "benchmark_dataset.json"
    rep_path = BACKEND_DIR / "benchmark_report.json"
    metrics = evaluate_benchmark(ds_path, rep_path, mode=args.mode)

    print("=" * 84)
    print(f"Meeiar Benchmark ({metrics['evaluation_mode']}) | Total Cases: {metrics['total_cases']} | Expert Reviewed: {metrics['expert_reviewed_cases']}")
    print(f"TP={metrics['tp']} | FP={metrics['fp']} | TN={metrics['tn']} | FN={metrics['fn']}")
    print(f"Precision     : {metrics['precision'] * 100:.1f}%")
    print(f"Recall        : {metrics['recall'] * 100:.1f}%")
    print(f"F1-Score      : {metrics['f1_score'] * 100:.1f}%")
    print(f"Detection Acc : {metrics['conflict_detection_accuracy'] * 100:.1f}%")
    print(f"Top-Class Acc : {metrics['top_classification_accuracy'] * 100:.1f}%")
    print(f"Source Match  : {metrics['source_reference_accuracy'] * 100:.1f}%")
    print("-" * 84)
    print("SPLIT BREAKDOWN (Dev vs. Held-Out):")
    for split_name, sm in metrics["splits"].items():
        print(
            f"  [{split_name:<8}] n={sm['total_cases']:2d} | TP={sm['tp']} FP={sm['fp']} TN={sm['tn']} FN={sm['fn']} | "
            f"F1={sm['f1_score']*100:5.1f}% | DetAcc={sm['conflict_detection_accuracy']*100:5.1f}% | "
            f"TopClass={sm['top_classification_accuracy']*100:5.1f}% | SrcMatch={sm['source_reference_accuracy']*100:5.1f}%"
        )
    print("-" * 84)
    for row in metrics["results"]:
        src_flag = "SRC_OK" if row["source_matched"] else "SRC_MISS"
        print(
            f"{row['id']} [{row['split']:8s}] | {row['outcome']:2s} | exp={row['expected_top_classification']:24s} "
            f"| pred={row['predicted_top_classification']:24s} | {src_flag:8s} | top={row['top_matched_article']}"
        )
    if metrics["false_positives"]:
        print("-" * 84)
        print("False Positives:", [x["id"] for x in metrics["false_positives"]])
    if metrics["false_negatives"]:
        print("-" * 84)
        print("False Negatives:", [x["id"] for x in metrics["false_negatives"]])
    print("=" * 84)


if __name__ == "__main__":
    main()
