import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from app import app, enrich_article_with_source
from benchmark_eval import evaluate_benchmark
from conflict_analyzer import extract_deontic_modality
from source_verifier import verify_articles_sources
from effective_date_tracker import track_articles_effective_dates
from amendment_history import extract_articles_amendment_histories
from human_validation import build_initial_legal_validation, record_human_legal_validation


def test_benchmark_zero_false_positives_and_negatives():
    ds_path = BACKEND_DIR / "benchmark_dataset.json"
    rep_path = BACKEND_DIR / "benchmark_report.json"
    metrics = evaluate_benchmark(ds_path, rep_path, mode="deterministic")

    assert metrics["total_cases"] >= 24
    assert metrics["fp"] == 0, f"Unexpected False Positives: {metrics['false_positives']}"
    assert metrics["fn"] == 0, f"Unexpected False Negatives: {metrics['false_negatives']}"
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["f1_score"] == 1.0


def test_deontic_negation_guard():
    prohibited = extract_deontic_modality("لا يجوز تشغيل الحدث في الأعمال الخطرة.")
    assert "PROHIBITION" in prohibited["modalities"]
    assert "PERMISSION" not in prohibited["modalities"]

    ocr_prohibited = extract_deontic_modality("ال يجوز بأي حال تشغيل الحدث.")
    assert "PROHIBITION" in ocr_prohibited["modalities"]
    assert "PERMISSION" not in ocr_prohibited["modalities"]

    permitted = extract_deontic_modality("يجوز للعامل تقديم طلب العمل المرن.")
    assert "PERMISSION" in permitted["modalities"]


def test_four_validation_pillars_and_human_signoff_endpoint():
    sample_article = {
        "id": "regulation_44_2024_art_9",
        "legislation_title": "\u0646\u0638\u0627\u0645 \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0645\u0631\u0646 \u0631\u0642\u0645 (44) \u0644\u0633\u0646\u0629 2024",
        "law_number": "44",
        "law_year": "2024",
        "article_number": "9",
        "status": "\u0633\u0627\u0631\u064a",
        "source_file": "\u0646\u0638\u0627\u0645_\u0627\u0644\u0639\u0645\u0644_\u0627\u0644\u0645\u0631\u0646_\u0631\u0642\u0645_(44)_\u0644\u0633\u0646\u0629_2024.md",
    }

    enriched_sample = enrich_article_with_source(sample_article)
    src_list = verify_articles_sources([enriched_sample])
    assert src_list[0]["verification_status"] == "VERIFIED_OFFICIAL"

    eff_res = track_articles_effective_dates([enriched_sample])
    eff_list = eff_res[0] if isinstance(eff_res, tuple) else eff_res
    assert eff_list[0]["validity_state"] == "IN_FORCE"
    assert eff_list[0]["is_enforceable"] is True

    hist_res = extract_articles_amendment_histories([enriched_sample], relations=[], articles_by_id={})
    hist_list = hist_res[0] if isinstance(hist_res, tuple) else hist_res
    assert len(hist_list) == 1

    hv = build_initial_legal_validation(
        compliance_status="compliant",
        conflict_summary={"actual_conflicts": 0, "overlapping_provisions": 1, "semantic_similarity_only": 0},
        amendment_summary={"articles_with_amendments": 0, "total_amendment_events": 0},
        effective_date_summary={"in_force": 1, "not_yet_in_force": 0, "repealed_or_expired": 0, "unspecified": 0},
    )
    assert "validation_status" in hv

    client = TestClient(app)
    res = client.post(
        "/audit/validate",
        json={
            "decision": "APPROVED_BY_LEGAL",
            "reviewer_name": "\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a",
            "reviewer_role": "\u0645\u062f\u0642\u0642 \u062a\u0634\u0631\u064a\u0639\u064a",
            "notes_ar": "\u0627\u0639\u062a\u0645\u0627\u062f \u0646\u0647\u0627\u0626\u064a",
        },
    )
    assert res.status_code == 200
    assert res.json()["human_validation"]["validation_status"] == "APPROVED_BY_LEGAL"


if __name__ == "__main__":
    test_benchmark_zero_false_positives_and_negatives()
    test_deontic_negation_guard()
    test_four_validation_pillars_and_human_signoff_endpoint()
    print("ALL 3 MEEIAR REGRESSION & VERIFICATION TESTS PASSED!")
