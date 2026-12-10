import assert from "node:assert/strict";
import test from "node:test";
import {
  formatConflictCount,
  formatSimilarity,
  getClassificationMeta,
  getSeverityMeta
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

test("only formats nonnegative integer summary counts", () => {
  assert.equal(formatConflictCount(0), new Intl.NumberFormat("ar").format(0));
  assert.equal(formatConflictCount(12), new Intl.NumberFormat("ar").format(12));
  assert.equal(formatConflictCount(null), "غير متوفر");
  assert.equal(formatConflictCount(-1), "غير متوفر");
  assert.equal(formatConflictCount(1.5), "غير متوفر");
});
