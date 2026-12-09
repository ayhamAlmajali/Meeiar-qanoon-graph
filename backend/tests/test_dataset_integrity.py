"""Corpus-level regression checks for dataset and evidence provenance."""

import json
import sys
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(ROOT))

import graph_engine  # noqa: E402
from graph_engine import resolve_article_source  # noqa: E402
from scripts.audit_legal_dataset import audit_dataset  # noqa: E402
from scripts.clean_corpus import assess_and_clean_text  # noqa: E402
from ai_ingest import normalize_pdf_layout_text  # noqa: E402


class DatasetIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.articles = json.loads(
            (ROOT / "data" / "legislations.json").read_text(encoding="utf-8")
        )["articles"]
        cls.article_by_id = {article["id"]: article for article in cls.articles}
        cls.embeddings = json.loads(
            (ROOT / "data" / "embeddings_index.json").read_text(encoding="utf-8")
        )

    def test_dataset_audit_has_no_structural_errors(self):
        report = audit_dataset(ROOT)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["articles"], len(self.articles))
        self.assertEqual(report["embeddings"], len(self.articles))
        self.assertTrue(report["embedding_dimensions"])
        self.assertGreater(report["official_source_links_resolved"], 0)


    def test_pdf_layout_normalizer_joins_wrapped_lines_and_preserves_articles(self):
        raw = "المادة 1- يلتزم صاحب\nالعمل بتوفير الأدوات.\n\nالمادة 2- أ- يلتزم العامل\nبالتعليمات.\nب- يحافظ على السرية."
        normalized = normalize_pdf_layout_text(raw)
        self.assertIn("يلتزم صاحب العمل بتوفير الأدوات.", normalized)
        self.assertIn("المادة 2-", normalized)
        self.assertIn("أ- يلتزم العامل", normalized)
        self.assertIn("ب- يحافظ على السرية.", normalized)

    def test_ocr_repeated_characters_are_flagged_not_silently_repaired(self):
        raw = "الممممممادة 1- هذا نص قانوني للتجربة"
        cleaned, status, reasons = assess_and_clean_text(raw)
        self.assertEqual(cleaned, raw)
        self.assertEqual(status, "corrupted_ocr")
        self.assertIn("repeated_arabic_character_run", reasons)

    def test_flexible_work_records_use_official_text_and_mark_old_embeddings_stale(self):
        flex_articles = [
            article for article in self.articles
            if article.get("canonical_law_id") == "regulation_44_2024"
        ]
        # Existing corpus contains a selected subset of the 14 provisions.
        self.assertTrue(flex_articles)
        for article in flex_articles:
            self.assertEqual(article.get("embedding_status"), "stale")
            self.assertEqual(article.get("official_source"), "نظام العمل المرن رقم (44) لسنة 2024")
        article_one = next(article for article in flex_articles if article["article_number"] == "1")
        self.assertIn("بعد مرور ثلاثين يوماً", article_one["text"])

    def test_embedding_ids_match_article_ids(self):
        self.assertEqual(set(self.embeddings), set(self.article_by_id))

    def test_embedding_vectors_have_consistent_finite_values(self):
        dimensions = {len(vector) for vector in self.embeddings.values()}
        self.assertEqual(len(dimensions), 1)
        for vector in self.embeddings.values():
            self.assertTrue(vector)
            self.assertTrue(all(isinstance(value, (int, float)) for value in vector))
            self.assertTrue(all(__import__("math").isfinite(value) for value in vector))

    def test_relation_targets_exist(self):
        for article in self.articles:
            for relation in article.get("relations", []):
                self.assertIn(relation["target_ref"], self.article_by_id)
                self.assertTrue(relation.get("relation_type"))
                self.assertTrue(relation.get("note"))

    def test_graph_engine_marks_missing_relation_verification_as_unverified(self):
        engine = graph_engine.QanoonGraphEngine(self.articles)
        self.assertTrue(engine.edges)
        for edge in engine.edges:
            self.assertIn(edge.get("verification_status"), {"verified", "unverified"})
        unverified = [edge for edge in engine.edges if edge["verification_status"] != "verified"]
        self.assertTrue(unverified)
        for edge in unverified:
            self.assertTrue(edge.get("note"))

    def test_no_reciprocal_duplicate_relation_entries(self):
        seen = set()
        for article in self.articles:
            for relation in article.get("relations", []):
                key = (
                    min(article["id"], relation["target_ref"]),
                    max(article["id"], relation["target_ref"]),
                    relation["relation_type"],
                )
                self.assertNotIn(key, seen)
                seen.add(key)

    def test_sick_leave_and_annual_leave_are_not_marked_as_contradictory(self):
        article = self.article_by_id["law_2019_art_65"]
        self.assertFalse(any(
            relation.get("target_ref") == "law_8_1996_art_61"
            and relation.get("relation_type") == "contradicts"
            for relation in article.get("relations", [])
        ))

    def test_special_leave_is_not_misclassified_as_an_amendment_to_annual_leave(self):
        article = self.article_by_id["law_2019_art_66"]
        self.assertFalse(any(
            relation.get("target_ref") == "law_8_1996_art_61"
            and relation.get("relation_type") == "amends"
            for relation in article.get("relations", [])
        ))


class OfficialSourceResolutionTests(unittest.TestCase):
    def setUp(self):
        graph_engine._SOURCE_FILE_CACHE["ts"] = 0.0
        graph_engine._SOURCE_FILE_CACHE["files"] = []
        graph_engine._SOURCE_FILE_CACHE["manifest"] = {}

    def test_labor_law_source_resolves_to_ministry_pdf(self):
        source = resolve_article_source({
            "official_source": "قانون العمل الأردني رقم (8) لسنة 1996 وتعديلاته",
            "legislation_title": "قانون العمل الأردني رقم (8) لسنة 1996 وتعديلاته",
        })
        self.assertTrue(source["source_url"].startswith("https://www.mol.gov.jo/"))
        self.assertIn("وزارة العمل", source["source_label"])

    def test_flexible_work_regulation_resolves_to_official_gazette(self):
        source = resolve_article_source({
            "official_source": "نظام_العمل_المرن_رقم_(44)_لسنة_2024.md",
            "legislation_title": "نظام العمل المرن رقم (44) لسنة 2024",
        })
        self.assertTrue(source["source_url"].startswith("https://mol.gov.jo/"))
        self.assertTrue(source["source_url"].endswith(".pdf#page=5"))

    def test_2019_extraction_is_not_given_an_unverified_official_link(self):
        source = resolve_article_source({
            "official_source": "قانون_العمل_الاردني_مع_تعديلات_2019.pdf",
            "legislation_title": "قانون العمل الأردني مع تعديلات 2019",
        })
        self.assertIsNone(source["source_url"])


if __name__ == "__main__":
    unittest.main()
