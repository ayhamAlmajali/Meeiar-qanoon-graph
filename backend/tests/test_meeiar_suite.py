import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from app import app, enrich_article_with_source, get_engine
from benchmark_eval import evaluate_benchmark
from conflict_analyzer import extract_deontic_modality
from source_verifier import verify_articles_sources, verify_official_source, verify_official_source
from effective_date_tracker import track_articles_effective_dates, track_effective_date
from amendment_history import extract_articles_amendment_histories
from human_validation import build_initial_legal_validation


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
    prohibited = extract_deontic_modality("\u0644\u0627 \u064a\u062c\u0648\u0632 \u062a\u0634\u063a\u064a\u0644 \u0627\u0644\u062d\u062f\u062b \u0641\u064a \u0627\u0644\u0623\u0639\u0645\u0627\u0644 \u0627\u0644\u062e\u0637\u0631\u0629.")
    assert "PROHIBITION" in prohibited["modalities"]
    assert "PERMISSION" not in prohibited["modalities"]

    ocr_prohibited = extract_deontic_modality("\u0627\u0644 \u064a\u062c\u0648\u0632 \u0628\u0623\u064a \u062d\u0627\u0644 \u062a\u0634\u063a\u064a\u0644 \u0627\u0644\u062d\u062f\u062b.")
    assert "PROHIBITION" in ocr_prohibited["modalities"]
    assert "PERMISSION" not in ocr_prohibited["modalities"]

    permitted = extract_deontic_modality("\u064a\u062c\u0648\u0632 \u0644\u0644\u0639\u0627\u0645\u0644 \u062a\u0642\u062f\u064a\u0645 \u0637\u0644\u0628 \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0645\u0631\u0646.")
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
    assert src_list[0]["verification_status"] in {"VERIFIED_OFFICIAL", "PARTIAL_SOURCE"}
    # Ensure a bare legislation title in official_source does NOT yield false VERIFIED_OFFICIAL
    false_pos = verify_official_source({
        "legislation_title": "\u0642\u0627\u0646\u0648\u0646 \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0623\u0631\u062f\u0646\u064a (8) \u0644\u0633\u0646\u0629 1996",
        "official_source": "\u0642\u0627\u0646\u0648\u0646 \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0623\u0631\u062f\u0646\u064a (8) \u0644\u0633\u0646\u0629 1996",
        "article_number": "2",
    })
    assert false_pos["verification_status"] == "PARTIAL_SOURCE"
    unver = verify_official_source({})
    assert unver["verification_status"] == "UNVERIFIED_SOURCE"

    eff_res = track_articles_effective_dates([enriched_sample])
    eff_list = eff_res[0] if isinstance(eff_res, tuple) else eff_res
    assert eff_list[0]["validity_state"] == "IN_FORCE"
    # Repealed article must be REPEALED_OR_EXPIRED even with an old law_year or legislation title year
    repealed_art = track_effective_date({
        "id": "rep-1",
        "article_number": "10",
        "legislation_title": "\u0642\u0627\u0646\u0648\u0646 \u0627\u0644\u0639\u0645\u0644 \u0644\u0633\u0646\u0629 1996",
        "law_year": "1996",
        "status": "\u0645\u0644\u063a\u0649",
    })
    assert repealed_art["validity_state"] == "REPEALED_OR_EXPIRED"
    assert repealed_art["is_enforceable"] is False
    # Year-only without explicit active status should not falsely assume IN_FORCE
    year_only_art = track_effective_date({
        "id": "yr-1",
        "article_number": "5",
        "legislation_title": "\u0646\u0638\u0627\u0645 \u0644\u0633\u0646\u0629 2017",
        "law_year": "2017",
    })
    assert year_only_art["validity_state"] == "UNKNOWN"
    assert year_only_art["is_enforceable"] is False
    assert eff_list[0]["is_enforceable"] is True

    hist_res = extract_articles_amendment_histories([enriched_sample])
    hist_list = hist_res[0] if isinstance(hist_res, tuple) else hist_res
    assert len(hist_list) == 1

    hv = build_initial_legal_validation(0, 1, False)
    assert isinstance(hv, dict)
    assert "validation_status" in hv

    client = TestClient(app)
    # Unauthenticated approval attempt must be rejected (401)
    unauth_res = client.post(
        "/audit/validate",
        json={
            "audit_id": "aud_test_session_01",
            "validation_status": "APPROVED_BY_LEGAL",
            "reviewer_name": "\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a",
            "reviewer_role": "\u0645\u062f\u0642\u0642 \u062a\u0634\u0631\u064a\u0639\u064a",
            "notes_ar": "\u0627\u0639\u062a\u0645\u0627\u062f \u063a\u064a\u0631 \u0645\u0635\u0627\u062f\u0642",
        },
    )
    assert unauth_res.status_code == 401

    import os

    prev_tokens = os.environ.get("MEEIAR_REVIEWER_TOKENS")
    prev_single = os.environ.get("MEEIAR_LEGAL_REVIEWER_TOKEN")
    os.environ.pop("MEEIAR_REVIEWER_TOKENS", None)
    os.environ.pop("MEEIAR_LEGAL_REVIEWER_TOKEN", None)
    try:
        unconfigured_res = client.post(
            "/audit/validate",
            json={
                "audit_id": "aud_test_session_01",
                "reviewer_token": "supplied-without-server-config",
                "validation_status": "APPROVED_BY_LEGAL",
                "reviewer_name": "\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a",
                "reviewer_role": "\u062f\u0648\u0631 \u0645\u062d\u0627\u0648\u0644 \u062a\u063a\u064a\u064a\u0631\u0647 \u0645\u0646 \u0627\u0644\u0639\u0645\u064a\u0644",
                "notes_ar": "\u0645\u062d\u0627\u0648\u0644\u0629 \u0628\u062f\u0648\u0646 \u0625\u0639\u062f\u0627\u062f \u0645\u0631\u0627\u062c\u0639\u064a\u0646",
            },
        )
        assert unconfigured_res.status_code == 401

        os.environ["MEEIAR_REVIEWER_TOKENS"] = "test-secret-token-99:rev_01:\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a:\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a"
        res = client.post(
            "/audit/validate",
            json={
                "audit_id": "aud_test_session_01",
                "reviewer_token": "test-secret-token-99",
                "validation_status": "APPROVED_BY_LEGAL",
                "reviewer_name": "\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a",
                "reviewer_role": "\u062f\u0648\u0631 \u0645\u062d\u0627\u0648\u0644 \u062a\u063a\u064a\u064a\u0631\u0647 \u0645\u0646 \u0627\u0644\u0639\u0645\u064a\u0644",
                "notes_ar": "\u0627\u0639\u062a\u0645\u0627\u062f \u0646\u0647\u0627\u0626\u064a",
            },
        )
        assert res.status_code == 200, f"Unexpected status {res.status_code}: {res.text}"
        body = res.json()
        val_block = body.get("human_validation") or body.get("legal_validation") or body
        assert val_block["validation_status"] == "APPROVED_BY_LEGAL"
        assert val_block["reviewer_role"] == "\u0645\u0633\u062a\u0634\u0627\u0631 \u0642\u0627\u0646\u0648\u0646\u064a"
        assert val_block["audit_id"] == "aud_test_session_01"
        assert len(val_block["audit_trail"]) >= 1
    finally:
        if prev_tokens is not None:
            os.environ["MEEIAR_REVIEWER_TOKENS"] = prev_tokens
        else:
            os.environ.pop("MEEIAR_REVIEWER_TOKENS", None)
        if prev_single is not None:
            os.environ["MEEIAR_LEGAL_REVIEWER_TOKEN"] = prev_single
        else:
            os.environ.pop("MEEIAR_LEGAL_REVIEWER_TOKEN", None)


def test_what_happens_if_impact_simulator_and_deduplication():
    client = TestClient(app)
    res = client.post(
        "/impact/simulate",
        json={
            "article_number": "2",
            "legislation_title": "\u0642\u0627\u0646\u0648\u0646 \u0627\u0644\u0639\u0645\u0644",
            "proposed_amendment_text": "\u064a\u062c\u0648\u0632 \u062a\u0646\u0638\u064a\u0645 \u0634\u0631\u0648\u0637 \u0627\u0644\u0639\u0645\u0644 \u0627\u0644\u0645\u0631\u0646 \u0628\u0645\u0648\u062c\u0628 \u062a\u0639\u0644\u064a\u0645\u0627\u062a \u062e\u0627\u0635\u0629.",
            "max_depth": 3,
        },
    )
    assert res.status_code == 200, f"Unexpected status {res.status_code}: {res.text}"
    body = res.json()
    assert body["scenario"] == "WHAT_HAPPENS_IF"
    assert body["metrics"]["total_impacted"] >= 1
    assert len(body["impact_paths"]) >= 1

    seen = set()
    for p in body["impact_paths"]:
        rel = (p.get("relation_type") or "").removeprefix("incoming_")
        pair = tuple(sorted((p["from"], p["to"]))) if rel == "overlaps_with" else (p["from"], p["to"])
        key = (pair, rel)
        assert key not in seen, f"Duplicate impact path detected: {p}"
        seen.add(key)


def test_graph_label_edge_deduplication():
    eng = get_engine()
    seen = set()
    for edge in eng.edges:
        rtype = edge["relation_type"]
        s_lbl = edge["source_label"]
        t_lbl = edge["target_label"]
        key = (tuple(sorted((s_lbl, t_lbl))), rtype) if rtype == "overlaps_with" else (s_lbl, t_lbl, rtype)
        assert key not in seen, f"Duplicate label-level graph edge found: {edge}"
        seen.add(key)


if __name__ == "__main__":
    test_benchmark_zero_false_positives_and_negatives()
    test_deontic_negation_guard()
    test_four_validation_pillars_and_human_signoff_endpoint()
    test_what_happens_if_impact_simulator_and_deduplication()
    test_graph_label_edge_deduplication()
    print("ALL 5 MEEIAR REGRESSION & VERIFICATION TESTS PASSED!")


def test_strict_official_source_content_verification():
    from source_verifier import verify_official_source

    base_art = {
        "legislation_title": "قانون العمل الأردني رقم (8) لسنة 1996",
        "law_number": "8",
        "law_year": "1996",
        "article_number": "59",
        "source_label": "قانون العمل الأردني رقم (8) لسنة 1996",
        "source_url": "https://lob.gov.jo/AR/Pages/AdvancedSearch.aspx?LawId=8_1996",
        "text": "المادة (59): يجوز تشغيل العامل بموافقته لأكثر من ساعات العمل العادية بشرط أن يتقاضى أجرا إضافيا.",
    }

    # 1. Official URL alone WITHOUT fetched/supplied official text must NOT be VERIFIED_OFFICIAL
    res_no_content = verify_official_source(base_art)
    assert res_no_content["verification_status"] == "PARTIAL_SOURCE"
    assert res_no_content["verification_checks"]["content_match"] is False

    # 2. Text without explicit matching article header must fail article_match
    bad_header_art = {**base_art, "text": "يجوز تشغيل العامل بموافقته لأكثر من ساعات العمل العادية."}
    res_bad_header = verify_official_source(bad_header_art, official_text=bad_header_art["text"])
    assert res_bad_header["verification_checks"]["article_match"] is False
    assert res_bad_header["verification_status"] != "VERIFIED_OFFICIAL"

    # 3. Matching official document content promotes status to VERIFIED_OFFICIAL
    official_doc = (
        "المادة (58): أحكام عامة... "
        "المادة (59): يجوز تشغيل العامل بموافقته لأكثر من ساعات العمل العادية بشرط أن يتقاضى أجرا إضافيا. "
        "المادة (60): أحكام أخرى..."
    )
    res_verified = verify_official_source(base_art, official_text=official_doc)
    assert res_verified["verification_status"] == "VERIFIED_OFFICIAL"
    assert res_verified["verification_checks"]["content_match"] is True
    assert res_verified["content_similarity"] >= 0.85


def test_amendment_recorded_vs_effective_verified_vs_current_text():
    from datetime import date
    from effective_date_tracker import track_effective_date

    ref = date(2026, 12, 13)

    # 1. Amendment recorded without effective date must NOT be treated as verified in force
    unverified_amend = track_effective_date(
        {
            "id": "art_1",
            "article_number": "10",
            "legislation_title": "قانون العمل رقم (8) لسنة 1996",
            "status": "ساري",
            "amended_by": "قانون معدل رقم (14) لسنة 2023",
        },
        reference_date=ref,
    )
    assert unverified_amend["amendment_recorded"] is True
    assert unverified_amend["amendment_effective_verified"] is False
    assert unverified_amend["current_text_verified"] is False
    assert unverified_amend["is_enforceable"] is False
    assert unverified_amend["validity_state"] == "AMENDMENT_EFFECTIVE_DATE_UNVERIFIED"

    # 2. Amendment with verified effective date <= reference_date promotes to AMENDED_IN_FORCE
    verified_amend = track_effective_date(
        {
            "id": "art_1",
            "article_number": "10",
            "legislation_title": "قانون العمل رقم (8) لسنة 1996",
            "status": "ساري",
            "amended_by": "قانون معدل رقم (14) لسنة 2023",
            "amendment_effective_date": "2024-01-01",
            "consolidated_text": "نص معدل معتمد",
        },
        reference_date=ref,
    )
    assert verified_amend["amendment_recorded"] is True
    assert verified_amend["amendment_effective_verified"] is True
    assert verified_amend["current_text_verified"] is True
    assert verified_amend["is_enforceable"] is True
    assert verified_amend["validity_state"] == "AMENDED_IN_FORCE"


def test_empty_query_and_non_embedding_similarity_field():
    import graph_engine as ge_mod
    from app import get_engine

    eng = get_engine()
    assert eng.search_articles("") == []
    assert eng.search_articles("   ") == []

    orig_get_emb = ge_mod._get_cached_embeddings
    try:
        ge_mod._get_cached_embeddings = lambda: ([], None)
        res = eng.search_articles("أجر العمل الإضافي للعامل")
        assert len(res) > 0
        for item in res:
            assert item["cosine_similarity"] is None
            assert item["similarity_metric"] == "lexical_overlap"
            assert isinstance(item["lexical_overlap_score"], float)
    finally:
        ge_mod._get_cached_embeddings = orig_get_emb
