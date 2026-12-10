const classificationMeta = {
  ACTUAL_LEGAL_CONFLICT: { label: "تعارض قانوني فعلي", summaryLabel: "تعارض قانوني فعلي", tone: "danger" },
  OVERLAPPING_PROVISION: { label: "تداخل موضوعي متوافق", summaryLabel: "تداخل موضوعي متوافق", tone: "warning" },
  SEMANTIC_SIMILARITY_ONLY: { label: "تشابه دلالي فقط", summaryLabel: "تشابه دلالي عام فقط", tone: "neutral" }
};

const severityMeta = {
  HIGH: { label: "مرتفع", tone: "danger" },
  MEDIUM: { label: "متوسط", tone: "warning" },
  LOW: { label: "منخفض", tone: "info" },
  NONE: { label: "غير محدد", tone: "neutral" }
};

export const conflictSummaryCards = [
  {
    key: "actual_conflicts",
    classification: "ACTUAL_LEGAL_CONFLICT",
    description: "حالات يظهر فيها تعارض فعلي في الأحكام أو الآثار القانونية.",
    icon: "alert"
  },
  {
    key: "overlapping_provisions",
    classification: "OVERLAPPING_PROVISION",
    description: "مواد تعالج موضوعاً مشتركاً دون ثبوت تعارض قانوني مباشر.",
    icon: "layers"
  },
  {
    key: "semantic_similarity_only",
    classification: "SEMANTIC_SIMILARITY_ONLY",
    description: "تشابه في المضمون أو المصطلحات دون دليل كافٍ على وجود علاقة قانونية مباشرة.",
    icon: "search"
  }
];

const unknownClassification = { label: "تصنيف غير محدد", tone: "neutral" };
const unknownSeverity = { label: "غير محدد", tone: "neutral" };

function normalizedKey(value) {
  return typeof value === "string" ? value.trim().toUpperCase() : "";
}

function finiteNumber(value) {
  if (typeof value !== "number" && typeof value !== "string") return null;
  if (typeof value === "string" && !value.trim()) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function getClassificationMeta(value) {
  return classificationMeta[normalizedKey(value)] || unknownClassification;
}

export function getSeverityMeta(value) {
  return severityMeta[normalizedKey(value)] || unknownSeverity;
}

export function formatConflictCount(value) {
  const count = finiteNumber(value);
  if (count == null || !Number.isInteger(count) || count < 0) return "غير متوفر";
  return new Intl.NumberFormat("ar").format(count);
}

export function formatSimilarity(value) {
  const similarity = finiteNumber(value);
  return similarity == null ? "غير متوفر" : `${(similarity * 100).toFixed(1)}%`;
}
