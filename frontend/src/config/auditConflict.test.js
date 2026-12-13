import assert from "node:assert/strict";
import test from "node:test";
import {
  calculateTextualSimilarity,
  formatConflictCount,
  formatSimilarity,
  getClassificationMeta,
  getSeverityMeta,
  normalizeArabicText,
  resolveAuditSimilarity
} from "./auditConflict.js";

test("maps the supported classifications to Arabic labels without exposing unknown identifiers", () => {
  assert.equal(getClassificationMeta("ACTUAL_LEGAL_CONFLICT").label, "تعارض قانوني فعلي");
  assert.equal(getClassificationMeta("OVERLAPPING_PROVISION").label, "تداخل موضوعي متوافق");
  assert.equal(getClassificationMeta("SEMANTIC_SIMILARITY_ONLY").label, "تشابه دلالي فقط");
  assert.equal(getClassificationMeta("NEW_CLASSIFICATION").label, "تصنيف غير محدد");
});

test("keeps severity separate from classification and falls back safely", () => {
  assert.deepEqual(getSeverityMeta("HIGH"), { label: "مرتفع", tone: "danger" });
  assert.deepEqual(getSeverityMeta("MEDIUM"), { label: "متوسط", tone: "warning" });
  assert.deepEqual(getSeverityMeta("LOW"), { label: "منخفض", tone: "info" });
  assert.deepEqual(getSeverityMeta("NONE"), { label: "غير محدد", tone: "neutral" });
  assert.equal(getSeverityMeta("UNKNOWN").label, "غير محدد");
});

test("formats a decimal similarity once and handles unavailable values", () => {
  assert.equal(formatSimilarity(0.438), "43.8%");
  assert.equal(formatSimilarity("0.5"), "50.0%");
  assert.equal(formatSimilarity(null), "غير متوفر");
  assert.equal(formatSimilarity("invalid"), "غير متوفر");
});

test("normalizes Arabic diacritics, letter variants, tatweel, and punctuation", () => {
  assert.equal(normalizeArabicText("أَحْكَامٌ، إِلْزَامٌ، آثَارٌ، هُدَى ـ القانون"), "احكام الزام اثار هدي القانون");
});

test("calculates rounded Jaccard overlap from meaningful Arabic tokens", () => {
  assert.equal(calculateTextualSimilarity(
    "القانون العمل يلتزم صاحب العامل",
    "القانون العمل يحمي صاحب العامل"
  ), 66.7);
  assert.equal(calculateTextualSimilarity("القانون", "المادة"), 0);
  assert.equal(calculateTextualSimilarity("", "القانون العمل"), 0);
  assert.equal(calculateTextualSimilarity("", ""), 0);
});

test("uses a nonzero backend similarity before textual fallback", () => {
  assert.deepEqual(resolveAuditSimilarity({
    article: { cosine_similarity: 0.438, similarity: 0.9 },
    submittedText: "القانون العمل",
    evidenceText: "القانون العمل"
  }), {
    percentage: 43.8,
    source: "backend",
    label: "تشابه دلالي من الخادم",
    description: "درجة التشابه الدلالي مقدمة من الخادم."
  });
});

test("falls back to the corresponding Arabic evidence when backend scores are zero or invalid", () => {
  for (const article of [
    { cosine_similarity: 0, similarity: null, semantic_similarity: undefined },
    { cosine_similarity: "invalid", similarity: "NaN", semantic_similarity: Infinity }
  ]) {
    const resolved = resolveAuditSimilarity({
      article,
      submittedText: "القانون العمل يلتزم صاحب العامل",
      evidenceText: "القانون العمل يحمي صاحب العامل"
    });
    assert.equal(resolved.percentage, 66.7);
    assert.equal(resolved.source, "textual");
  }
});

test("calculates fallback independently for each evidence item and safely handles missing text", () => {
  const submittedText = "يلتزم القانون بحماية العامل";
  const matches = resolveAuditSimilarity({
    article: { semantic_similarity: 0 },
    submittedText,
    evidenceText: "يلتزم القانون بحماية العامل"
  });
  const unrelated = resolveAuditSimilarity({
    article: { semantic_similarity: 0 },
    submittedText,
    evidenceText: "تنظم الشركة الرواتب والاجازات"
  });
  const missing = resolveAuditSimilarity({
    article: { semantic_similarity: 0 },
    submittedText,
    evidenceText: ""
  });

  assert.equal(matches.percentage, 100);
  assert.equal(unrelated.percentage, 0);
  assert.equal(missing.percentage, 0);
  assert.equal(missing.source, "textual");
  assert.equal(missing.label, "تداخل لفظي تقديري");
  assert.equal(Number.isFinite(missing.percentage), true);
  assert.equal(formatSimilarity(missing.percentage / 100), "0.0%");
});

test("only formats nonnegative integer summary counts", () => {
  assert.equal(formatConflictCount(0), new Intl.NumberFormat("ar").format(0));
  assert.equal(formatConflictCount(12), new Intl.NumberFormat("ar").format(12));
  assert.equal(formatConflictCount(null), "غير متوفر");
  assert.equal(formatConflictCount(-1), "غير متوفر");
  assert.equal(formatConflictCount(1.5), "غير متوفر");
});
