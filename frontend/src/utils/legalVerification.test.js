import assert from "node:assert/strict";
import test from "node:test";
import {
  formatVerificationCount,
  getHumanValidationMeta,
  getSourceVerificationMeta,
  getValidityMeta
} from "./legalVerification.js";

test("maps source verification states without treating unknown values as verified", () => {
  assert.equal(getSourceVerificationMeta("VERIFIED_OFFICIAL").label, "موثق رسمياً");
  assert.equal(getSourceVerificationMeta("PARTIAL_SOURCE").label, "موثق جزئياً");
  assert.equal(getSourceVerificationMeta("UNVERIFIED_SOURCE").label, "غير موثق");
  assert.equal(getSourceVerificationMeta(null).tone, "neutral");
});

test("maps backend validity states and preserves an unavailable fallback", () => {
  assert.equal(getValidityMeta("IN_FORCE").label, "ساري ونافذ");
  assert.equal(getValidityMeta("NOT_YET_IN_FORCE").label, "غير نافذ بعد");
  assert.equal(getValidityMeta("REPEALED_OR_EXPIRED").label, "ملغى / منتهي السريان");
  assert.equal(getValidityMeta("EFFECTIVE_DATE_UNSPECIFIED").label, "تاريخ غير محدد");
  assert.equal(getValidityMeta("UNKNOWN").tone, "neutral");
});

test("maps human review states independently from the automated audit", () => {
  assert.equal(getHumanValidationMeta("APPROVED_BY_LEGAL").tone, "success");
  assert.equal(getHumanValidationMeta("NEEDS_LEGAL_REVIEW").tone, "warning");
  assert.equal(getHumanValidationMeta("LEGAL_RESERVATION").tone, "danger");
  assert.equal(getHumanValidationMeta(null).label, "حالة المراجعة غير محددة");
});

test("formats only available nonnegative integer summary counts", () => {
  assert.equal(formatVerificationCount(0), new Intl.NumberFormat("ar").format(0));
  assert.equal(formatVerificationCount("3"), new Intl.NumberFormat("ar").format(3));
  assert.equal(formatVerificationCount(null), "غير متوفر");
  assert.equal(formatVerificationCount(-1), "غير متوفر");
  assert.equal(formatVerificationCount(2.5), "غير متوفر");
});
