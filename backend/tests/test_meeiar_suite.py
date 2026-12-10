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
        "legislation_title": "نظام العمل المرن رقم (44) لسنة 2024",
        "law_number": "44",
        "law_year": "2024",
        "article_number": "9",
        "status": "ساري",
        "source_file": "نظام_العمل_المرن_رقم_(44)_لسنة_2024.md",
    }

    enriched_sample = enrich_article_with_source(sample_article)
    src_list = verify_articles_sources([enriched_sample])
    assert src_list[0]["verification_status"] == "VERIFIED_OFFICIAL"

    eff_list, eff_summary = track_articles_effective_dates([sample_article])
    assert eff_list[0]["validity_state"] == "IN_FORCE"
    assert eff_list[0]["is_enforceable"] is True
    assert eff_summary["in_force"] == 1

    hist_list, hist_summary = extract_articles_amendment_histories([sample_article], relations=[], articles_by_id={})
    assert "version_label" in hist_list[0]
    assert "total_amendment_events" in hist_summary

    hv = build_initial_legal_validation(
        compliance_status="compliant",
        conflict_summary={"actual_conflicts": 0, "overlapping_provisions": 1, "semantic_similarity_only": 0},
        amendment_summary={"articles_with_amendments": 0, "total_amendment_events": 0},
        effective_date_summary={"in_force": 1, "not_yet_in_force": 0, "repealed_or_expired": 0, "unspecified": 0},
    )
    approved = record_human_legal_validation(
        hv,
        decision="APPROVED_BY_LEGAL",
        reviewer_name="مستشار قانوني",
        reviewer_role="مدقق تشريعي",
        notes_ar="معتمد بعد المراجعة.",
    )
    assert approved["validation_status"] == "APPROVED_BY_LEGAL"
    assert len(approved["audit_trail"]) == 1

    client = TestClient(app)
    res = client.post(
        "/audit/validate",
        json={
            "decision": "APPROVED_BY_LEGAL",
            "reviewer_name": "مستشار قانوني",
            "reviewer_role": "مدقق تشريعي",
            "notes_ar": "اعتماد نهائي",
        },
    )
    assert res.status_code == 200
    assert res.json()["human_validation"]["validation_status"] == "APPROVED_BY_LEGAL"


if __name__ == "__main__":
    test_benchmark_zero_false_positives_and_negatives()
    test_deontic_negation_guard()
    test_four_validation_pillars_and_human_signoff_endpoint()
    print("ALL 3 MEEIAR REGRESSION & VERIFICATION TESTS PASSED!")
