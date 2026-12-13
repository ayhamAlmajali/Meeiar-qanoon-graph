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
const arabicStopWords = new Set([
  "الذي", "التي", "الذين", "اللاتي", "اللواتي", "هذا", "هذه", "هذان", "هاتان",
  "ذلك", "تلك", "اولئك", "الى", "عن", "في", "على", "بين", "مع", "عند", "لدى",
  "بعد", "قبل", "حتى", "او", "ام", "ان", "لكن", "بل", "ثم", "قد", "كما", "كان",
  "كانت", "يكون", "تكون", "هو", "هي", "هم", "هن", "نحن", "انت", "انتم"
]);

function normalizedKey(value) {
  return typeof value === "string" ? value.trim().toUpperCase() : "";
}

function finiteNumber(value) {
  if (typeof value !== "number" && typeof value !== "string") return null;
  if (typeof value === "string" && !value.trim()) return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function roundedPercentage(value) {
  return Math.round(Math.max(0, Math.min(100, value)) * 10) / 10;
}

function percentageFromBackend(value) {
  const score = finiteNumber(value);
  if (score == null || score < 0 || score > 100) return null;
  return roundedPercentage(score <= 1 ? score * 100 : score);
}

function meaningfulTokens(value) {
  return normalizeArabicText(value)
    .split(" ")
    .filter((token) => token.length >= 3 && !arabicStopWords.has(token));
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

export function normalizeArabicText(value) {
  if (typeof value !== "string") return "";
  return value
    .replace(/[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]/g, "")
    .replace(/[أإآ]/g, "ا")
    .replace(/ى/g, "ي")
    .replace(/ـ/g, "")
    .replace(/[^\p{L}\p{N}\s]/gu, " ")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();
}

export function calculateTextualSimilarity(firstText, secondText) {
  const firstTokens = new Set(meaningfulTokens(firstText));
  const secondTokens = new Set(meaningfulTokens(secondText));
  if (!firstTokens.size || !secondTokens.size) return 0;

  let intersectionSize = 0;
  for (const token of firstTokens) {
    if (secondTokens.has(token)) intersectionSize += 1;
  }
  const unionSize = firstTokens.size + secondTokens.size - intersectionSize;
  if (!unionSize) return 0;
  return roundedPercentage((intersectionSize / unionSize) * 100);
}

export function resolveAuditSimilarity({ article, submittedText, evidenceText } = {}) {
  const record = article && typeof article === "object" && !Array.isArray(article) ? article : {};
  const metric = String(record.similarity_metric || "").trim().toLowerCase();
  const candidates = metric === "lexical_overlap"
    ? [
      { field: "lexical_overlap_score", value: record.lexical_overlap_score },
      { field: "similarity", value: record.similarity },
      { field: "cosine_similarity", value: record.cosine_similarity },
      { field: "semantic_similarity", value: record.semantic_similarity }
    ]
    : [
      { field: "cosine_similarity", value: record.cosine_similarity },
      { field: "semantic_similarity", value: record.semantic_similarity },
      { field: "similarity", value: record.similarity },
      { field: "lexical_overlap_score", value: record.lexical_overlap_score }
    ];

  for (const candidate of candidates) {
    const percentage = percentageFromBackend(candidate.value);
    if (percentage == null || percentage === 0) continue;

    const isBackendLexical = candidate.field === "lexical_overlap_score" ||
      (metric === "lexical_overlap" && candidate.field === "similarity");
    const isRankScore = candidate.field === "similarity" && record.rank_status === "ranked" && !isBackendLexical;
    const label = isBackendLexical
      ? "تداخل لفظي من الخادم"
      : isRankScore
        ? "درجة إعادة الترتيب"
        : candidate.field === "cosine_similarity" || candidate.field === "semantic_similarity"
          ? "تشابه دلالي من الخادم"
          : "درجة تشابه من الخادم";
    const description = isRankScore
      ? "درجة إعادة ترتيب مقدمة من الخادم."
      : isBackendLexical
        ? "درجة تداخل لفظي مقدمة من الخادم."
        : candidate.field === "cosine_similarity" || candidate.field === "semantic_similarity"
          ? "درجة التشابه الدلالي مقدمة من الخادم."
          : "درجة التشابه مقدمة من الخادم.";

    return { percentage, source: "backend", label, description };
  }

  const nestedEvidence = record.evidence && typeof record.evidence === "object" && !Array.isArray(record.evidence)
    ? record.evidence
    : {};
  const textCandidates = [
    evidenceText,
    nestedEvidence.existing_clause_evidence,
    record.existing_clause_evidence,
    record.article_text,
    record.text,
    record.content,
    record.full_text
  ];
  const legalText = textCandidates.find((text) => typeof text === "string" && text.trim()) || "";
  const percentage = calculateTextualSimilarity(submittedText, legalText);

  return {
    percentage,
    source: "textual",
    label: "تداخل لفظي تقديري",
    description: "تقدير محلي مبني على تداخل الكلمات ذات الدلالة، وليس تشابهاً دلالياً أو درجة جيب تمام."
  };
}
