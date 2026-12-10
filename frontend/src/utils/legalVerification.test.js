import assert from "node:assert/strict";
import test from "node:test";
import {
  buildHumanValidationPayload,
  formatVerificationCount,
  humanValidationDecisions,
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

test("builds the validation request with the endpoint's exact fields", () => {
  assert.deepEqual(buildHumanValidationPayload({
    validationStatus: "APPROVED_BY_LEGAL",
    reviewerName: "  مراجع قانوني  ",
    reviewerRole: "  مستشار  ",
    notes: "  تمت المراجعة  ",
    auditTrail: [{ validation_status: "NEEDS_LEGAL_REVIEW" }]
  }), {
    validation_status: "APPROVED_BY_LEGAL",
    reviewer_name: "مراجع قانوني",
    reviewer_role: "مستشار",
    notes_ar: "تمت المراجعة",
    audit_trail: [{ validation_status: "NEEDS_LEGAL_REVIEW" }]
  });
  assert.deepEqual(buildHumanValidationPayload({
    validationStatus: "LEGAL_RESERVATION",
    reviewerName: "مراجع",
    reviewerRole: "",
    notes: "",
    auditTrail: null
  }), {
    validation_status: "LEGAL_RESERVATION",
    reviewer_name: "مراجع",
    notes_ar: "",
    audit_trail: []
  });
  assert.deepEqual(buildHumanValidationPayload({
    validationStatus: "NEEDS_LEGAL_REVIEW",
    reviewerName: "مراجع",
    reviewerRole: null,
    notes: undefined,
    auditTrail: "unexpected"
  }), {
    validation_status: "NEEDS_LEGAL_REVIEW",
    reviewer_name: "مراجع",
    notes_ar: "",
    audit_trail: []
  });
  assert.deepEqual(humanValidationDecisions.map(({ value }) => value), [
    "APPROVED_BY_LEGAL",
    "NEEDS_LEGAL_REVIEW",
    "LEGAL_RESERVATION"
  ]);
});

test("formats only available nonnegative integer summary counts", () => {
  assert.equal(formatVerificationCount(0), new Intl.NumberFormat("ar").format(0));
  assert.equal(formatVerificationCount("3"), new Intl.NumberFormat("ar").format(3));
  assert.equal(formatVerificationCount(null), "غير متوفر");
  assert.equal(formatVerificationCount(-1), "غير متوفر");
  assert.equal(formatVerificationCount(2.5), "غير متوفر");
});
