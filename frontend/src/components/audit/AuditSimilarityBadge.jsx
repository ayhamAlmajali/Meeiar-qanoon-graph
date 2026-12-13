import { formatSimilarity, resolveAuditSimilarity } from "../../config/auditConflict";

export default function AuditSimilarityBadge({
  article,
  submittedText,
  evidenceText,
  showMeter = false,
  showLabel = true
}) {
  const similarity = resolveAuditSimilarity({ article, submittedText, evidenceText });
  const formatted = formatSimilarity(similarity.percentage / 100);
  const explanation = `${similarity.label}: ${formatted}. ${similarity.description} لا تمثل صحة الحكم القانوني أو درجة اليقين.`;

  return (
    <span
      className={`similarity-badge ${showMeter ? "similarity-meter" : ""} audit-similarity-badge`.trim()}
      title={explanation}
      aria-label={explanation}
    >
      {showLabel && <span>{similarity.label}</span>}
      {showMeter && (
        <span className="similarity-bar-track" aria-hidden="true">
          <span className="similarity-bar-fill" style={{ width: `${similarity.percentage}%`, display: "block" }} />
        </span>
      )}
      <bdi dir="ltr">{formatted}</bdi>
    </span>
  );
}
