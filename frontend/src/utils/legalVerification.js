const sourceVerificationMeta = {
  VERIFIED_OFFICIAL: { label: "موثق رسمياً", tone: "success" },
  PARTIAL_SOURCE: { label: "موثق جزئياً", tone: "warning" },
  UNVERIFIED_SOURCE: { label: "غير موثق", tone: "danger" }
};

const validityMeta = {
  IN_FORCE: { label: "ساري ونافذ", tone: "success", icon: "check" },
  NOT_YET_IN_FORCE: { label: "غير نافذ بعد", tone: "warning", icon: "calendar" },
  REPEALED_OR_EXPIRED: { label: "ملغى / منتهي السريان", tone: "danger", icon: "alert" },
  EFFECTIVE_DATE_UNSPECIFIED: { label: "تاريخ غير محدد", tone: "neutral", icon: "info" }
};

const humanValidationMeta = {
  NEEDS_LEGAL_REVIEW: { label: "بحاجة لمراجعة قانونية بشرية", tone: "warning" },
  APPROVED_BY_LEGAL: { label: "معتمد من مختص قانوني", tone: "success" },
  LEGAL_RESERVATION: { label: "ملحوظة / تحفظ قانوني", tone: "danger" }
};

export const sourceVerificationSummaryCards = [
  { key: "verified_official", label: "مصادر موثقة رسمياً", tone: "success", icon: "shield" },
  { key: "partial_source", label: "مصادر موثقة جزئياً", tone: "warning", icon: "alert" },
  { key: "unverified_source", label: "مصادر غير موثقة", tone: "danger", icon: "close" }
];

export const effectiveDateSummaryCards = [
  { key: "in_force", label: "ساري ونافذ", tone: "success", icon: "check" },
  { key: "not_yet_in_force", label: "غير نافذ بعد", tone: "warning", icon: "calendar" },
  { key: "repealed_or_expired", label: "ملغى / منتهي السريان", tone: "danger", icon: "alert" },
  { key: "unspecified", label: "تاريخ غير محدد", tone: "neutral", icon: "info" }
];

export const amendmentSummaryCards = [
  { key: "articles_with_amendments", label: "مواد لها سجل تعديل", tone: "info", icon: "book" },
  { key: "total_amendment_events", label: "إجمالي التعديلات والإلغاءات", tone: "warning", icon: "history" }
];

const unknownSourceVerification = { label: "حالة التوثيق غير متاحة", tone: "neutral" };
const unknownValidity = { label: "حالة السريان غير متاحة", tone: "neutral", icon: "info" };
const unknownHumanValidation = { label: "حالة المراجعة غير محددة", tone: "neutral" };

function normalizedKey(value) {
  return typeof value === "string" ? value.trim().toUpperCase() : "";
}

export function asRecord(value) {
  return value && typeof value === "object" && !Array.isArray(value) ? value : {};
}

export function asArray(value) {
  return Array.isArray(value) ? value : [];
}

export function availableText(value) {
  return typeof value === "string" && value.trim() ? value : "";
}

export function formatVerificationCount(value) {
  if ((typeof value !== "number" && typeof value !== "string") ||
    (typeof value === "string" && !value.trim())) return "غير متوفر";
  const count = Number(value);
  if (!Number.isInteger(count) || count < 0) return "غير متوفر";
  return new Intl.NumberFormat("ar").format(count);
}

export function getSourceVerificationMeta(value) {
  return sourceVerificationMeta[normalizedKey(value)] || unknownSourceVerification;
}

export function getValidityMeta(value) {
  return validityMeta[normalizedKey(value)] || unknownValidity;
}

export function getHumanValidationMeta(value) {
  return humanValidationMeta[normalizedKey(value)] || unknownHumanValidation;
}
