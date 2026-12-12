import json
from pathlib import Path

ds_path = Path("backend/benchmark_dataset.json")
rep_path = Path("backend/benchmark_report.json")

dataset = json.loads(ds_path.read_text(encoding="utf-8"))
report = json.loads(rep_path.read_text(encoding="utf-8"))

for item in dataset:
    item.setdefault("split", "dev")
    item.setdefault("unseen_legislation", False)
    item.setdefault(
        "source_document",
        item.get("legal_reference")
        or "\u0642\u0627\u0646\u0648\u0646 \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0623\u0631\u062f\u0646\u064a \u0648\u0627\u0644\u0623\u0646\u0638\u0645\u0629 \u0627\u0644\u0630\u0627\u062a \u0635\u0644\u0629",
    )
    item.setdefault(
        "review_status",
        "reviewed" if item.get("expert_reviewed") else "pending_expert_review",
    )
    item.setdefault("reviewed_at", None)
    if not item.get("classification_rationale_ar"):
        cat = item.get("category", "")
        if cat == "ACTUAL_LEGAL_CONFLICT":
            item["classification_rationale_ar"] = (
                "\u062a\u0639\u0627\u0631\u0636 \u062d\u0642\u064a\u0642\u064a \u0641\u064a \u0627\u0644\u062d\u0643\u0645 \u0623\u0648 \u0627\u0644\u0646\u0641\u0627\u0630 \u0628\u064a\u0646 \u0627\u0644\u0646\u0635\u064a\u0646."
            )
        elif cat == "OVERLAPPING_PROVISION":
            item["classification_rationale_ar"] = (
                "\u062a\u062f\u0627\u062e\u0644 \u062a\u0646\u0638\u064a\u0645\u064a \u0623\u0648 \u0627\u062e\u062a\u0635\u0627\u0635\u064a \u064a\u062a\u0637\u0644\u0628 \u062a\u0646\u0633\u064a\u0642\u0627\u064b \u062f\u0648\u0646 \u062a\u0646\u0627\u0642\u0636 \u0645\u0628\u0627\u0634\u0631 \u0644\u0644\u062d\u0643\u0645."
            )
        else:
            item["classification_rationale_ar"] = (
                "\u062a\u0634\u0627\u0628\u0647 \u0645\u0648\u0636\u0648\u0639\u064a \u0623\u0648 \u0644\u0641\u0638\u064a \u0641\u0642\u0637 \u0648\u0644\u0627 \u064a\u0645\u062b\u0644 \u062a\u0639\u0627\u0631\u0636\u0627\u064b \u0642\u0627\u0646\u0648\u0646\u064a\u0627\u064b."
            )

additional_held_out = [
    {
        "id": "BM-HO-01",
        "category": "ACTUAL_LEGAL_CONFLICT",
        "clause_text": (
            "\u064a\u062c\u0648\u0632 \u0644\u0635\u0627\u062d\u0628 \u0627\u0644\u0639\u0645\u0644 \u062e\u0635\u0645 \u0627\u0644\u0628\u062f\u0644\u0627\u062a \u0627\u0644\u0645\u0633\u062a\u062d\u0642\u0629 \u0644\u0644\u0639\u0627\u0645\u0644 \u0645\u0642\u0627\u0628\u0644 \u0627\u0644\u062a\u0623\u062e\u0631 \u0627\u0644\u0645\u062a\u0643\u0631\u0631 \u0628\u0646\u0633\u0628\u0629 \u062a\u062a\u062c\u0627\u0648\u0632 \u0627\u0644\u062d\u062f \u0627\u0644\u0646\u0638\u0627\u0645\u064a \u0644\u0644\u062d\u0633\u0645 \u0645\u0646 \u0627\u0644\u0623\u062c\u0631."
        ),
        "expected_top_classification": "ACTUAL_LEGAL_CONFLICT",
        "expected_conflict_detected": True,
        "legal_reference": "\u0642\u0627\u0646\u0648\u0646 \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0623\u0631\u062f\u0646\u064a - \u0623\u062d\u0643\u0627\u0645 \u0627\u0644\u062d\u0633\u0645 \u0645\u0646 \u0627\u0644\u0623\u062c\u0631",
        "source_document": "\u0645\u062c\u0645\u0648\u0639\u0629 \u0627\u0644\u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0644\u0645\u0639\u0632\u0648\u0644\u0629 (Held-Out Set)",
        "classification_rationale_ar": (
            "\u062a\u0639\u0627\u0631\u0636 \u0645\u0628\u0627\u0634\u0631 \u0645\u0639 \u0627\u0644\u0642\u0648\u0627\u0639\u062f \u0627\u0644\u0622\u0645\u0631\u0629 \u0644\u062d\u0645\u0627\u064a\u0629 \u0627\u0644\u0623\u062c\u0648\u0631 \u0648\u0627\u0644\u0633\u0642\u0641 \u0627\u0644\u0642\u0627\u0646\u0648\u0646\u064a \u0644\u0644\u062d\u0633\u0645."
        ),
        "expert_reviewed": False,
        "review_status": "pending_expert_review",
        "reviewed_at": None,
        "expert_notes_ar": "\u0628\u0627\u0646\u062a\u0638\u0627\u0631 \u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u062e\u062a\u0635 \u0642\u0627\u0646\u0648\u0646\u064a \u0644\u0627\u0639\u062a\u0645\u0627\u062f \u0627\u0644\u062d\u0627\u0644\u0629.",
        "reviewer_name": None,
        "legal_domain": "overtime_and_wages",
        "split": "held_out",
        "unseen_legislation": True,
    },
    {
        "id": "BM-HO-02",
        "category": "OVERLAPPING_PROVISION",
        "clause_text": (
            "\u062a\u0646\u0633\u0642 \u0627\u0644\u062c\u0647\u0629 \u0627\u0644\u0645\u062e\u062a\u0635\u0629 \u0645\u0639 \u0627\u0644\u0648\u0632\u0627\u0631\u0629 \u0641\u064a \u062a\u062d\u062f\u064a\u062f \u0627\u0644\u0645\u0639\u0627\u064a\u064a\u0631 \u0627\u0644\u0645\u0647\u0646\u064a\u0629 \u0644\u0644\u062a\u062f\u0631\u064a\u0628 \u0627\u0644\u062a\u0642\u0646\u064a \u0648\u0645\u062a\u0627\u0628\u0639\u0629 \u0627\u0644\u0627\u0644\u062a\u0632\u0627\u0645 \u0627\u0644\u062a\u0646\u0641\u064a\u0630\u064a."
        ),
        "expected_top_classification": "OVERLAPPING_PROVISION",
        "expected_conflict_detected": False,
        "legal_reference": "\u0623\u0646\u0638\u0645\u0629 \u0627\u0644\u062a\u062f\u0631\u064a\u0628 \u0648\u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0645\u0647\u0646\u064a",
        "source_document": "\u0645\u062c\u0645\u0648\u0639\u0629 \u0627\u0644\u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0644\u0645\u0639\u0632\u0648\u0644\u0629 (Held-Out Set)",
        "classification_rationale_ar": (
            "\u062a\u062f\u0627\u062e\u0644 \u0627\u062e\u062a\u0635\u0627\u0635 \u062a\u0646\u0633\u064a\u0642\u064a \u0628\u064a\u0646 \u062c\u0647\u062a\u064a\u0646 \u062f\u0648\u0646 \u062a\u0646\u0627\u0642\u0636 \u0642\u0627\u0646\u0648\u0646\u064a \u0645\u0628\u0627\u0634\u0631."
        ),
        "expert_reviewed": False,
        "review_status": "pending_expert_review",
        "reviewed_at": None,
        "expert_notes_ar": "\u0628\u0627\u0646\u062a\u0638\u0627\u0631 \u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u062e\u062a\u0635 \u0642\u0627\u0646\u0648\u0646\u064a \u0644\u0627\u0639\u062a\u0645\u0627\u062f \u0627\u0644\u062d\u0627\u0644\u0629.",
        "reviewer_name": None,
        "legal_domain": "lex_specialis_vocational",
        "split": "held_out",
        "unseen_legislation": True,
    },
    {
        "id": "BM-HO-03",
        "category": "SEMANTIC_SIMILARITY_ONLY",
        "clause_text": (
            "\u062a\u0646\u0638\u0645 \u0647\u0630\u0647 \u0627\u0644\u0641\u0642\u0631\u0629 \u0623\u0648\u0642\u0627\u062a \u0627\u0644\u0639\u0645\u0644 \u0641\u064a \u0627\u0644\u0645\u0631\u0627\u0641\u0642 \u0627\u0644\u0635\u062d\u064a\u0629 \u0627\u0644\u062e\u0627\u0635\u0629 \u0628\u0645\u0648\u0627\u0639\u064a\u062f \u0627\u0633\u062a\u0642\u0628\u0627\u0644 \u0627\u0644\u0645\u0631\u0627\u062c\u0639\u064a\u0646 \u0648\u0644\u0627 \u062a\u0645\u0633 \u0633\u0627\u0639\u0627\u062a \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u062a\u0639\u0627\u0642\u062f\u064a\u0629 \u0644\u0644\u0639\u0627\u0645\u0644\u064a\u0646."
        ),
        "expected_top_classification": "SEMANTIC_SIMILARITY_ONLY",
        "expected_conflict_detected": False,
        "legal_reference": "\u062a\u0639\u0644\u064a\u0645\u0627\u062a \u062a\u0646\u0638\u064a\u0645 \u0627\u0644\u0627\u0633\u062a\u0642\u0628\u0627\u0644 \u0648\u0627\u0644\u062f\u0648\u0627\u0645",
        "source_document": "\u0645\u062c\u0645\u0648\u0639\u0629 \u0627\u0644\u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0644\u0645\u0639\u0632\u0648\u0644\u0629 (Held-Out Set)",
        "classification_rationale_ar": (
            "\u062a\u0634\u0627\u0628\u0647 \u0644\u0641\u0638\u064a \u062d\u0648\u0644 \u0627\u0644\u062f\u0648\u0627\u0645 \u0648\u0627\u0644\u0623\u0648\u0642\u0627\u062a \u062f\u0648\u0646 \u0623\u064a \u062a\u0639\u0627\u0631\u0636 \u0645\u0639 \u0623\u062d\u0643\u0627\u0645 \u0633\u0627\u0639\u0627\u062a \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0642\u0627\u0646\u0648\u0646\u064a\u0629."
        ),
        "expert_reviewed": False,
        "review_status": "pending_expert_review",
        "reviewed_at": None,
        "expert_notes_ar": "\u0628\u0627\u0646\u062a\u0638\u0627\u0631 \u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u062e\u062a\u0635 \u0642\u0627\u0646\u0648\u0646\u064a \u0644\u0627\u0639\u062a\u0645\u0627\u062f \u0627\u0644\u062d\u0627\u0644\u0629.",
        "reviewer_name": None,
        "legal_domain": "working_hours",
        "split": "held_out",
        "unseen_legislation": True,
    },
    {
        "id": "BM-HO-04",
        "category": "ACTUAL_LEGAL_CONFLICT",
        "clause_text": (
            "\u064a\u064f\u0633\u0645\u062d \u0628\u062a\u0634\u063a\u064a\u0644 \u0627\u0644\u062d\u062f\u062b \u0641\u064a \u0627\u0644\u0623\u0639\u0645\u0627\u0644 \u0627\u0644\u062e\u0637\u0631\u0629 \u0623\u0648 \u0627\u0644\u0644\u064a\u0644\u064a\u0629 \u0628\u0645\u0648\u062c\u0628 \u0627\u062a\u0641\u0627\u0642 \u0641\u0631\u062f\u064a \u0645\u0639 \u0648\u0644\u064a \u0627\u0644\u0623\u0645\u0631 \u062f\u0648\u0646 \u0642\u064a\u0648\u062f \u0627\u0644\u062d\u0638\u0631 \u0627\u0644\u0642\u0627\u0646\u0648\u0646\u064a\u0629."
        ),
        "expected_top_classification": "ACTUAL_LEGAL_CONFLICT",
        "expected_conflict_detected": True,
        "legal_reference": "\u0642\u0627\u0646\u0648\u0646 \u0627\u0644\u0639\u0645\u0644 - \u0623\u062d\u0643\u0627\u0645 \u062a\u0634\u063a\u064a\u0644 \u0627\u0644\u0623\u062d\u062f\u0627\u062b",
        "source_document": "\u0645\u062c\u0645\u0648\u0639\u0629 \u0627\u0644\u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0644\u0645\u0639\u0632\u0648\u0644\u0629 (Held-Out Set)",
        "classification_rationale_ar": (
            "\u062a\u0646\u0627\u0642\u0636 \u0645\u0628\u0627\u0634\u0631 \u0645\u0639 \u0627\u0644\u0642\u0648\u0627\u0639\u062f \u0627\u0644\u0622\u0645\u0631\u0629 \u0644\u062d\u0645\u0627\u064a\u0629 \u0627\u0644\u0623\u062d\u062f\u0627\u062b \u0648\u0627\u0644\u0623\u0639\u0645\u0627\u0644 \u0627\u0644\u0645\u062d\u0638\u0648\u0631\u0629."
        ),
        "expert_reviewed": False,
        "review_status": "pending_expert_review",
        "reviewed_at": None,
        "expert_notes_ar": "\u0628\u0627\u0646\u062a\u0638\u0627\u0631 \u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u062e\u062a\u0635 \u0642\u0627\u0646\u0648\u0646\u064a \u0644\u0627\u0639\u062a\u0645\u0627\u062f \u0627\u0644\u062d\u0627\u0644\u0629.",
        "reviewer_name": None,
        "legal_domain": "juvenile_employment",
        "split": "held_out",
        "unseen_legislation": True,
    },
    {
        "id": "BM-HO-05",
        "category": "SEMANTIC_SIMILARITY_ONLY",
        "clause_text": (
            "\u064a\u0634\u064a\u0631 \u0645\u0635\u0637\u0644\u062d \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0645\u0631\u0646 \u0641\u064a \u0627\u0644\u062f\u0631\u0627\u0633\u0627\u062a \u0627\u0644\u0627\u0633\u062a\u0634\u0627\u0631\u064a\u0629 \u0625\u0644\u0649 \u0627\u0644\u062a\u062d\u0648\u0644 \u0627\u0644\u0631\u0642\u0645\u064a \u0648\u0644\u0627 \u064a\u0631\u062a\u0628 \u0627\u0644\u062a\u0632\u0627\u0645\u0627\u062a \u062a\u0646\u0638\u064a\u0645\u064a\u0629 \u062a\u062a\u0639\u0627\u0631\u0636 \u0645\u0639 \u0646\u0638\u0627\u0645 \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0645\u0631\u0646."
        ),
        "expected_top_classification": "SEMANTIC_SIMILARITY_ONLY",
        "expected_conflict_detected": False,
        "legal_reference": "\u0646\u0638\u0627\u0645 \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0645\u0631\u0646",
        "source_document": "\u0645\u062c\u0645\u0648\u0639\u0629 \u0627\u0644\u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0644\u0645\u0639\u0632\u0648\u0644\u0629 (Held-Out Set)",
        "classification_rationale_ar": (
            "\u062a\u0634\u0627\u0628\u0647 \u0645\u0635\u0637\u0644\u062d\u064a \u0641\u0642\u0637 \u062f\u0648\u0646 \u0623\u064a \u062a\u0639\u0627\u0631\u0636 \u0642\u0627\u0646\u0648\u0646\u064a \u0641\u064a \u0627\u0644\u0623\u062d\u0643\u0627\u0645 \u0623\u0648 \u0627\u0644\u0627\u0644\u062a\u0632\u0627\u0645\u0627\u062a."
        ),
        "expert_reviewed": False,
        "review_status": "pending_expert_review",
        "reviewed_at": None,
        "expert_notes_ar": "\u0628\u0627\u0646\u062a\u0638\u0627\u0631 \u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u062e\u062a\u0635 \u0642\u0627\u0646\u0648\u0646\u064a \u0644\u0627\u0639\u062a\u0645\u0627\u062f \u0627\u0644\u062d\u0627\u0644\u0629.",
        "reviewer_name": None,
        "legal_domain": "flexible_work",
        "split": "held_out",
        "unseen_legislation": True,
    },
]

existing_ids = {item.get("id") for item in dataset}
for ho in additional_held_out:
    if ho["id"] not in existing_ids:
        dataset.append(ho)

by_id = {item["id"]: item for item in dataset}
results = report.get("results", [])
for r in results:
    src = by_id.get(r.get("id"), {})
    r.setdefault("category", src.get("category"))
    r.setdefault("split", src.get("split", "dev"))
    r.setdefault("source_document", src.get("source_document"))
    r.setdefault("classification_rationale_ar", src.get("classification_rationale_ar"))
    r["expert_reviewed"] = bool(src.get("expert_reviewed", False))

categories = ["ACTUAL_LEGAL_CONFLICT", "OVERLAPPING_PROVISION", "SEMANTIC_SIMILARITY_ONLY"]
metrics_by_category = {}
for cat in categories:
    tp = sum(
        1
        for r in results
        if r.get("expected_top_classification") == cat and r.get("predicted_top_classification") == cat
    )
    fp = sum(
        1
        for r in results
        if r.get("expected_top_classification") != cat and r.get("predicted_top_classification") == cat
    )
    fn = sum(
        1
        for r in results
        if r.get("expected_top_classification") == cat and r.get("predicted_top_classification") != cat
    )
    support = sum(1 for r in results if r.get("expected_top_classification") == cat)
    prec = round(tp / (tp + fp), 4) if (tp + fp) else 1.0
    rec = round(tp / (tp + fn), 4) if (tp + fn) else 1.0
    f1 = round((2 * prec * rec) / (prec + rec), 4) if (prec + rec) else 0.0
    metrics_by_category[cat] = {
        "support": support,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": prec,
        "recall": rec,
        "f1_score": f1,
    }

reviewed_count = sum(1 for item in dataset if item.get("expert_reviewed"))
held_out_count = sum(1 for item in dataset if item.get("split") == "held_out")

report["total_cases"] = len(dataset)
report["expert_reviewed_cases"] = reviewed_count
report["pending_expert_review_cases"] = len(dataset) - reviewed_count
report["held_out_cases"] = held_out_count
report["metrics_by_category"] = metrics_by_category
report["expert_review_protocol"] = {
    "status": "awaiting_legal_expert_signoff",
    "note_ar": (
        "\u0644\u0627 \u064a\u064f\u0639\u062a\u0645\u062f \u0627\u0644\u062a\u0642\u0631\u064a\u0631 \u0643\u0625\u062b\u0628\u0627\u062a \u0642\u0627\u0646\u0648\u0646\u064a \u0645\u0648\u062b\u0642 \u0645\u0646 \u062e\u0628\u0631\u0627\u0621 \u0625\u0644\u0627 \u0628\u0639\u062f \u062a\u0639\u0628\u0626\u0629 expert_reviewed=true \u0648\u0627\u0633\u0645 \u0627\u0644\u0645\u0631\u0627\u062c\u0639 \u0648\u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0627\u0639\u062a\u0645\u0627\u062f \u0644\u0643\u0644 \u062d\u0627\u0644\u0629."
    ),
}
report["methodology_notes_ar"] = (
    "\u064a\u0648\u062b\u0642 \u0647\u0630\u0627 \u0627\u0644\u062a\u0642\u0631\u064a\u0631 \u062d\u0627\u0644\u0627\u062a \u0627\u0644\u062a\u0639\u0627\u0631\u0636 \u0627\u0644\u062d\u0642\u064a\u0642\u064a \u0648\u0627\u0644\u062a\u062f\u0627\u062e\u0644 \u0648\u0627\u0644\u062a\u0634\u0627\u0628\u0647 \u0627\u0644\u062f\u0644\u0627\u0644\u064a \u0641\u0642\u0637 \u0645\u0639 \u0645\u0642\u0627\u064a\u064a\u0633 Precision \u0648 Recall \u0648 F1 \u0644\u0643\u0644 \u0641\u0626\u0629 \u0648\u0641\u0635\u0644 \u0645\u062c\u0645\u0648\u0639\u0629 \u0627\u0644\u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0644\u0645\u0639\u0632\u0648\u0644\u0629 (held_out) \u0648\u062a\u0648\u0636\u064a\u062d \u0639\u062f\u062f \u0627\u0644\u062d\u0627\u0644\u0627\u0627\u062a \u0627\u0644\u0645\u0631\u0627\u062c\u064e\u0639\u0629 \u0645\u0646 \u062e\u0628\u0631\u0627\u0621 \u0628\u0634\u0641\u0627\u0641\u064a\u0629."
)

ds_path.write_text(json.dumps(dataset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
rep_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(
    "Total:", len(dataset),
    "| Held-out:", held_out_count,
    "| Expert-reviewed:", reviewed_count,
    "| Pending review:", report["pending_expert_review_cases"],
)
