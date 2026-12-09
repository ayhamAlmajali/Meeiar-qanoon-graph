"""Regression tests for citation grounding and unambiguous article lookup."""
import sys
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app import _filter_verified_citations, _validate_audit_llm_output  # noqa: E402
from graph_engine import QanoonGraphEngine  # noqa: E402


class CitationGroundingTests(unittest.TestCase):
    def setUp(self):
        self.evidence = [
            {"id": "labor_a2", "legislation_title": "قانون العمل الأردني رقم (8) لسنة 1996", "article_number": "2"},
            {"id": "flex_a2", "legislation_title": "نظام العمل المرن رقم (44) لسنة 2024", "article_number": "2"},
            {"id": "labor_a15", "legislation_title": "قانون العمل الأردني رقم (8) لسنة 1996", "article_number": "15"},
        ]

    def test_rejects_ambiguous_article_number_without_law_title(self):
        result = _filter_verified_citations(["المادة 2"], self.evidence)
        self.assertEqual(result, [])

    def test_accepts_article_number_when_unique_in_evidence(self):
        result = _filter_verified_citations(["المادة 15"], self.evidence)
        self.assertEqual(result, ["المادة 15"])

    def test_rejects_number_paired_with_unreferenced_law(self):
        result = _filter_verified_citations(
            ["المادة 2 من قانون الضمان الاجتماعي"],
            self.evidence,
        )
        self.assertEqual(result, [])

    def test_accepts_number_and_matching_law(self):
        result = _filter_verified_citations(
            ["المادة 2 من نظام العمل المرن رقم (44) لسنة 2024"],
            self.evidence,
        )
        self.assertEqual(result, ["المادة 2 من نظام العمل المرن رقم (44) لسنة 2024"])


    def test_non_compliant_without_verified_citation_becomes_insufficient(self):
        parsed = {
            "compliance_status": "non_compliant",
            "risk_level": "high",
            "summary": "يوجد تعارض.",
            "legal_reasoning": "تعليل غير مربوط باستشهاد محدد.",
            "violated_articles": [],
        }
        result = _validate_audit_llm_output(parsed, self.evidence)
        self.assertEqual(result["compliance_status"], "insufficient_evidence")
        self.assertEqual(result["risk_level"], "unknown")
        self.assertEqual(result["violated_articles"], [])

    def test_partial_conflict_without_verified_citation_becomes_insufficient(self):
        parsed = {
            "compliance_status": "partial_conflict",
            "risk_level": "medium",
            "summary": "قد يوجد تعارض.",
            "legal_reasoning": "لا يوجد استشهاد قابل للتحقق.",
            "violated_articles": ["المادة 99"],
        }
        result = _validate_audit_llm_output(parsed, self.evidence)
        self.assertEqual(result["compliance_status"], "insufficient_evidence")
        self.assertEqual(result["risk_level"], "unknown")

    def test_rejects_law_title_without_unique_article(self):
        result = _filter_verified_citations(
            ["قانون العمل الأردني رقم (8) لسنة 1996"],
            self.evidence,
        )
        self.assertEqual(result, [])


class ArticleLookupTests(unittest.TestCase):
    def setUp(self):
        self.engine = QanoonGraphEngine([
            {"id": "law_a2", "canonical_law_id": "law_a", "article_number": "2", "legislation_title": "قانون أ", "text": "نص"},
            {"id": "law_b2", "canonical_law_id": "law_b", "article_number": "2", "legislation_title": "قانون ب", "text": "نص"},
            {"id": "law_a15", "canonical_law_id": "law_a", "article_number": "15", "legislation_title": "قانون أ", "text": "نص"},
        ])

    def test_stable_id_lookup(self):
        self.assertEqual(self.engine.get_article_by_id_or_number("law_a2")["id"], "law_a2")

    def test_canonical_law_and_article_lookup(self):
        self.assertEqual(self.engine.get_article_by_id_or_number("law_b:2")["id"], "law_b2")

    def test_ambiguous_bare_article_number_returns_none(self):
        self.assertIsNone(self.engine.get_article_by_id_or_number("2"))

    def test_unique_bare_article_number_is_supported(self):
        self.assertEqual(self.engine.get_article_by_id_or_number("15")["id"], "law_a15")

    def test_arabic_digits_are_normalized(self):
        self.assertEqual(self.engine.get_article_by_id_or_number("law_a:١٥")["id"], "law_a15")


if __name__ == "__main__":
    unittest.main()
