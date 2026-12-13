import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import get_engine, enrich_article_with_source
from conflict_analyzer import analyze_draft_against_candidates


def _run_deterministic_case(eng: Any, clause_text: str) -> List[Dict[str, Any]]:
    seen_ids = set()
    candidates = []
    for c in eng.search_articles(clause_text)[:10]:
        cid = c.get("id")
        if cid not in seen_ids:
            seen_ids.add(cid)
            candidates.append(c)
    for kw in ("حسم", "الحدث", "الاجر", "أجر", "الليلي", "الخطرة"):
        if kw in clause_text:
            for c in eng.search_articles(kw)[:4]:
                cid = c.get("id")
                if cid not in seen_ids:
                    seen_ids.add(cid)
                    candidates.append(c)
    enriched = [enrich_article_with_source(c) for c in candidates[:12]]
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

    tp = fp = tn = fn = 0
    exact_class_matches = 0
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
        top_class = conflict_list[0].get("classification") if conflict_list else "NONE"
        top_article = conflict_list[0].get("evidence", {}).get("article_id") if conflict_list else None

        expected_conflict = bool(case["expected_conflict_detected"])
        expected_class = case["expected_top_classification"]

        if top_class == expected_class:
            exact_class_matches += 1

        if expected_conflict and predicted_conflict:
            outcome = "TP"
            tp += 1
        elif not expected_conflict and predicted_conflict:
            outcome = "FP"
            fp += 1
        elif not expected_conflict and not predicted_conflict:
            outcome = "TN"
            tn += 1
        else:
            outcome = "FN"
            fn += 1

        results.append({
            "id": case["id"],
            "outcome": outcome,
            "expected_conflict": expected_conflict,
            "predicted_conflict": predicted_conflict,
            "actual_conflict_count": actual_conflict_count,
            "expected_top_classification": expected_class,
            "predicted_top_classification": top_class,
            "top_matched_article": top_article,
            "expert_reviewed": bool(case.get("expert_reviewed", False)),
        })

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    accuracy = (tp + tn) / len(cases) if cases else 0.0
    class_accuracy = exact_class_matches / len(cases) if cases else 0.0

    metrics = {
        "evaluation_mode": mode,
        "total_cases": len(cases),
        "expert_reviewed_cases": sum(1 for c in cases if c.get("expert_reviewed")),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "conflict_detection_accuracy": round(accuracy, 4),
        "top_classification_accuracy": round(class_accuracy, 4),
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

    print("=" * 76)
    print(f"Meeiar Benchmark ({metrics['evaluation_mode']}) | Total Cases: {metrics['total_cases']} | Expert Reviewed: {metrics['expert_reviewed_cases']}")
    print(f"TP={metrics['tp']} | FP={metrics['fp']} | TN={metrics['tn']} | FN={metrics['fn']}")
    print(f"Precision     : {metrics['precision'] * 100:.1f}%")
    print(f"Recall        : {metrics['recall'] * 100:.1f}%")
    print(f"F1-Score      : {metrics['f1_score'] * 100:.1f}%")
    print(f"Detection Acc : {metrics['conflict_detection_accuracy'] * 100:.1f}%")
    print(f"Top-Class Acc : {metrics['top_classification_accuracy'] * 100:.1f}%")
    print("-" * 76)
    for row in metrics["results"]:
        print(
            f"{row['id']} | {row['outcome']:2s} | exp={row['expected_top_classification']:24s} "
            f"| pred={row['predicted_top_classification']:24s} | conflicts={row['actual_conflict_count']} | top={row['top_matched_article']}"
        )
    if metrics["false_positives"]:
        print("-" * 76)
        print("False Positives:", [x["id"] for x in metrics["false_positives"]])
    if metrics["false_negatives"]:
        print("False Negatives:", [x["id"] for x in metrics["false_negatives"]])
    print("=" * 76)


if __name__ == "__main__":
    main()
