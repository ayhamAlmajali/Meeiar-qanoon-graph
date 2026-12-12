const RELATION_METADATA = Object.freeze({
  overlaps_with: Object.freeze({
    shortDefinition: "تقاطع موضوعي: تعالج المادتان نفس الموضوع أو الحالة القانونية في تشريعين مختلفين، مما يستدعي قراءتهما معاً لتجنب التعارض في التطبيق.",
    detectionBasis: "تم الاكتشاف عبر التحليل الدلالي بالذكاء الاصطناعي (Semantic Embeddings) لتشابه المضمون القانوني بين التشريعين.",
    detectionMethod: "semantic"
  }),
  references: Object.freeze({
    shortDefinition: "إحالة تنظيمية: تستند هذه المادة صراحةً إلى أحكام المادة المرتبطة أو تشترط الرجوع إليها عند التنفيذ.",
    detectionBasis: "تم الاستخراج آلياً من نص المادة لوجود صيغة إحالة صريحة لرقم المادة أو التشريع.",
    detectionMethod: "rule_based"
  }),
  implements: Object.freeze({
    shortDefinition: "تطبيق وتفصيل: نص تنفيذي (مثل نظام أو تعليمات) يضع الآليات والإجراءات العملية لتطبيق نص قانوني أعلى.",
    detectionBasis: "ربط هيكلي موثق بين النص التشريعي الأساسي والأداة التنفيذية الصادرة بمقتضاه.",
    detectionMethod: "structural"
  }),
  repeals: Object.freeze({
    shortDefinition: "إلغاء ونسخ: النص الجديد يُبطل العمل بأحكام المادة السابقة كلياً أو جزئياً ويحل محلها.",
    detectionBasis: "تم الاستخراج آلياً من نص المادة لوجود صيغة إلغاء صريحة (مثل: تُلغى المادة / يُلغى العمل بأحكام...).",
    detectionMethod: "rule_based"
  }),
  amends: Object.freeze({
    shortDefinition: "تعديل تشريعي: نص يُغيّر صياغة أو نطاق أو شروط المادة السابقة دون إلغائها بالكامل.",
    detectionBasis: "تم الاستخراج آلياً من نص المادة لوجود صيغة تعديل أو استبدال صريحة.",
    detectionMethod: "rule_based"
  }),
  contradicts: Object.freeze({
    shortDefinition: "تعارض تشريعي: يختلف النصان في ترتيب أو حظر أو إلزام لا يجتمعان في التطبيق.",
    detectionBasis: "تم استنتاج التعارض من تحليل الصياغة الديونتية أو نصوص الإلغاء والتعارض المسجلة.",
    detectionMethod: "rule_based"
  }),
  issued_under: Object.freeze({
    shortDefinition: "صدور بمقتضى: مادة تنفيذية أو أداة فرعية صدرت استناداً إلى مادة تشريع رئيسية.",
    detectionBasis: "ربط هيكلي موثق بين الأداة التنفيذية والتشريع الذي أنشأ صلاحية إصدارها.",
    detectionMethod: "structural"
  }),
  details_or_links: Object.freeze({
    shortDefinition: "تفصيل أو ارتباط تشريعي: تربط المادة مادة أخرى للتنظيم أو التفصيل دون تصنيف إلغاء أو تعديل صريح.",
    detectionBasis: "تم الاستخراج من بنية النصوص أو ارتباطاتها المسجلة في قاعدة المعرفة.",
    detectionMethod: "rule_based"
  })
});

const RELATION_CONFIG = Object.freeze({
  overlaps_with: {
    label: "يتداخل مع",
    className: "relation-overlap",
    edgeClassName: "edge-overlap",
    color: "#7957A4",
    direction: "العلاقة الصادرة"
  },
  incoming_overlaps_with: {
    label: "يتداخل معه",
    className: "relation-overlap",
    edgeClassName: "edge-overlap",
    color: "#7957A4",
    direction: "علاقة واردة"
  },
  references: {
    label: "يحيل إلى",
    className: "relation-reference",
    edgeClassName: "edge-reference",
    color: "#315F9E",
    direction: "الجهة الصادرة للإحالة"
  },
  incoming_references: {
    label: "يُحال إليه",
    className: "relation-reference",
    edgeClassName: "edge-reference",
    color: "#315F9E",
    direction: "علاقة واردة"
  },
  implements: {
    label: "ينفّذ",
    className: "relation-implementation",
    edgeClassName: "edge-implementation",
    color: "#23816B",
    direction: "الجهة المنفذة"
  },
  incoming_implements: {
    label: "يُطبّق عليه",
    className: "relation-implementation",
    edgeClassName: "edge-implementation",
    color: "#23816B",
    direction: "علاقة واردة"
  },
  repeals: {
    label: "يلغي / ينسخ",
    className: "relation-repeal",
    edgeClassName: "edge-repeal",
    color: "#A63A31",
    direction: "الجهة الملغية"
  },
  incoming_repeals: {
    label: "أُلغي / نُسخ بواسطة",
    className: "relation-repeal",
    edgeClassName: "edge-repeal",
    color: "#A63A31",
    direction: "علاقة واردة"
  },
  amends: {
    label: "يعدّل",
    className: "relation-amendment",
    edgeClassName: "edge-amendment",
    color: "#B48332",
    direction: "الجهة المعدلة"
  },
  incoming_amends: {
    label: "عُدّل بواسطة",
    className: "relation-amendment",
    edgeClassName: "edge-amendment",
    color: "#B48332",
    direction: "علاقة واردة"
  },
  contradicts: {
    label: "يتعارض مع",
    className: "relation-contradiction",
    edgeClassName: "edge-contradiction",
    color: "#932E26",
    direction: "جهة التعارض"
  },
  incoming_contradicts: {
    label: "يتعارض معه",
    className: "relation-contradiction",
    edgeClassName: "edge-contradiction",
    color: "#932E26",
    direction: "علاقة واردة"
  },
  issued_under: {
    label: "صدر بمقتضى",
    className: "relation-implementation",
    edgeClassName: "edge-implementation",
    color: "#23816B",
    direction: "جهة الصدور"
  },
  incoming_issued_under: {
    label: "صدر بمقتضاه",
    className: "relation-implementation",
    edgeClassName: "edge-implementation",
    color: "#23816B",
    direction: "علاقة واردة"
  },
  details_or_links: {
    label: "تفصيل أو ارتباط",
    className: "relation-links",
    edgeClassName: "edge-link",
    color: "#718096",
    direction: "ربط تشريعي"
  }
});

const FALLBACK = Object.freeze({
  label: "علاقة قانونية أخرى",
  className: "relation-links",
  edgeClassName: "edge-link",
  color: "#718096",
  shortDefinition: "لا يتوفر تعريف تفصيلي لهذه العلاقة في المنصة.",
  detectionBasis: "لا تتوفر معلومات عن آلية اكتشاف هذه العلاقة.",
  detectionMethod: null,
  direction: "علاقة تشريعية"
});

const DETECTION_METHOD_LABELS = Object.freeze({
  rule_based: "استخراج آلي من النص",
  semantic: "تحليل دلالي بالذكاء الاصطناعي",
  structural: "ربط تشريعي هيكلي موثق"
});

function normalizeRelationKey(value) {
  return String(value || "").trim().toLowerCase();
}

export function getRelationMetadata(value) {
  const key = normalizeRelationKey(value);
  const config = RELATION_CONFIG[key];
  if (!config) return { ...FALLBACK };
  const baseKey = key.replace(/^incoming_/, "");
  const metadata = RELATION_METADATA[baseKey];
  if (!metadata) return { ...FALLBACK };
  return {
    ...metadata,
    ...config,
    baseType: baseKey,
    detectionMethodLabel: DETECTION_METHOD_LABELS[metadata.detectionMethod]
  };
}

export function getRelationConfig(value) {
  return getRelationMetadata(value);
}

export function relationLabel(value) {
  return getRelationMetadata(value).label;
}

export function detectionMethodLabel(value) {
  return DETECTION_METHOD_LABELS[value] || "";
}
