from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply independent legal review responses to benchmark_dataset.json")
    parser.add_argument(
        "--responses",
        default="backend/benchmark_review_responses.json",
        help="Path to completed legal review JSON file",
    )
    parser.add_argument(
        "--dataset",
        default="backend/benchmark_dataset.json",
        help="Path to benchmark_dataset.json",
    )
    parser.add_argument(
        "--report",
        default="backend/benchmark_report.json",
        help="Path to benchmark_report.json",
    )
    args = parser.parse_args()

    resp_path = Path(args.responses)
    ds_path = Path(args.dataset)
    rep_path = Path(args.report)

    payload = json.loads(resp_path.read_text(encoding="utf-8"))
    default_reviewer = (payload.get("reviewer_name") or "").strip()
    default_reviewed_at = (payload.get("reviewed_at") or "").strip()
    reviews_list = payload.get("reviews") if isinstance(payload, dict) else payload
    if not isinstance(reviews_list, list):
        raise ValueError("Invalid reviews payload format")

    by_id = {str(item.get("id")): item for item in reviews_list if isinstance(item, dict) and item.get("id")}

    ds_raw = json.loads(ds_path.read_text(encoding="utf-8"))
    cases = ds_raw.get("cases") if isinstance(ds_raw, dict) else ds_raw
    if not isinstance(cases, list):
        raise ValueError("Invalid benchmark_dataset.json format")

    updated_count = 0
    for c in cases:
        cid = str(c.get("id") or "")
        rev = by_id.get(cid)
        if not rev:
            continue

        notes = str(rev.get("expert_notes_ar") or "").strip()
        approved = rev.get("approved")
        reviewer = str(rev.get("reviewer_name") or default_reviewer or "").strip()
        reviewed_at = str(rev.get("reviewed_at") or default_reviewed_at or "").strip()

        has_decision = approved is not None or (
            notes != "" and notes != "بانتظار مراجعة مختص قانوني لاعتماد الحالة."
        )
        if has_decision:
            c["expert_reviewed"] = True
            c["review_status"] = (
                str(rev.get("review_status") or "").strip()
                or ("approved_by_expert" if approved is True else "reviewed_with_notes")
            )
            if reviewer:
                c["reviewer_name"] = reviewer
            c["reviewed_at"] = reviewed_at or datetime.now(timezone.utc).date().isoformat()
            if notes:
                c["expert_notes_ar"] = notes
            updated_count += 1

    ds_path.write_text(json.dumps(ds_raw, ensure_ascii=False, indent=2), encoding="utf-8")

    backend_dir = str(ds_path.resolve().parent)
    tests_dir = str(Path(backend_dir) / "tests")
    for candidate_dir in (backend_dir, tests_dir):
        if Path(candidate_dir).is_dir() and candidate_dir not in sys.path:
            sys.path.insert(0, candidate_dir)

    from benchmark_eval import evaluate_benchmark

    metrics = evaluate_benchmark(ds_path, rep_path, mode="deterministic")
    print(f"Updated {updated_count} reviewed cases.")
    print(
        f"Benchmark summary -> total={metrics.get('total_cases')}, "
        f"reviewed={metrics.get('expert_reviewed_cases')}, "
        f"TP={metrics.get('tp')}, FP={metrics.get('fp')}, TN={metrics.get('tn')}, FN={metrics.get('fn')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
