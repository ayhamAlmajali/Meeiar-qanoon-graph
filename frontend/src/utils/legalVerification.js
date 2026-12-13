const sourceVerificationMeta = {
  VERIFIED_OFFICIAL: { label: "مصدر رسمي موثّق", tone: "success" },
  PARTIAL_SOURCE: { label: "مرجع محلي مطابق", tone: "warning" },
  UNVERIFIED_SOURCE: { label: "غير موثّق رسمياً", tone: "neutral" }
};

const validityMeta = {
  IN_FORCE: { label: "ساري", tone: "success", icon: "check" },
  AMENDED_IN_FORCE: { label: "ساري بصيغته المعدّلة", tone: "info", icon: "history" },
  NOT_YET_IN_FORCE: { label: "لم يدخل حيّز النفاذ", tone: "warning", icon: "calendar" },
  REPEALED_OR_EXPIRED: { label: "ملغى / منتهي السريان", tone: "danger", icon: "alert" },
  UNKNOWN: { label: "حالة السريان غير محددة", tone: "neutral", icon: "info" },
  EFFECTIVE_DATE_UNSPECIFIED: { label: "حالة السريان غير محددة", tone: "neutral", icon: "info" }
};

export const sourceVerificationSummaryCards = [
  { key: "verified_official", label: "مصادر موثقة رسمياً", tone: "success", icon: "shield" },
  { key: "partial_source", label: "مراجع محلية مطابقة", tone: "warning", icon: "alert" },
  { key: "unverified_source", label: "مصادر غير موثقة", tone: "danger", icon: "close" }
];

export const effectiveDateSummaryCards = [
  { key: "in_force", label: "ساري ونافذ", tone: "success", icon: "check" },
  { key: "amended_in_force", label: "ساري بصيغته المعدّلة", tone: "info", icon: "history" },
  { key: "not_yet_in_force", label: "غير نافذ بعد", tone: "warning", icon: "calendar" },
  { key: "repealed_or_expired", label: "ملغى / منتهي السريان", tone: "danger", icon: "alert" },
  { key: "unspecified", label: "حالة السريان غير محددة", tone: "neutral", icon: "info" }
];

export const amendmentSummaryCards = [
  { key: "articles_with_amendments", label: "مواد لها سجل تعديل", tone: "info", icon: "book" },
  { key: "total_amendment_events", label: "إجمالي التعديلات والإلغاءات", tone: "warning", icon: "history" }
];

const unknownSourceVerification = { label: "حالة التوثيق غير متاحة", tone: "neutral" };
const unknownValidity = { label: "حالة السريان غير محددة", tone: "neutral", icon: "info" };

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

export function getSourceVerificationMeta(value, confidence) {
  const status = normalizedKey(value);
  const level = normalizedKey(confidence);
  if (status === "VERIFIED_OFFICIAL" && level === "HIGH") return sourceVerificationMeta.VERIFIED_OFFICIAL;
  if (status === "PARTIAL_SOURCE" && ["MEDIUM", "LOW"].includes(level)) return sourceVerificationMeta.PARTIAL_SOURCE;
  if (status === "UNVERIFIED_SOURCE" && level === "NONE") return sourceVerificationMeta.UNVERIFIED_SOURCE;
  return unknownSourceVerification;
}

export function getValidityMeta(value) {
  return validityMeta[normalizedKey(value)] || unknownValidity;
}
