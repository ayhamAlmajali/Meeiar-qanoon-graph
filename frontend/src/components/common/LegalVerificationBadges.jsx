import { Icon, validHttpUrl } from "./UI";
import {
  asRecord,
  availableText,
  getSourceVerificationMeta,
  getValidityMeta
} from "../../utils/legalVerification";

const verificationCheckLabels = {
  official_host: "النطاق الرسمي",
  document_path: "مسار الوثيقة",
  document_match: "مطابقة الوثيقة",
  article_match: "مطابقة المادة"
};

function hasVerificationData(item) {
  return Boolean(
    item.verification_status || item.confidence || item.summary_ar ||
    item.source_url || item.source_label || item.official_source || item.verification_checks
  );
}

function verificationCheckValue(value) {
  if (typeof value === "boolean") return value ? "مطابق" : "غير مطابق";
  if (typeof value === "string" || typeof value === "number") return String(value);
  return "غير متاح";
}

function confidenceLabel(value) {
  const confidence = typeof value === "string" ? value.trim().toUpperCase() : "";
  const labels = { HIGH: "مرتفعة", MEDIUM: "متوسطة", LOW: "منخفضة", NONE: "غير متوفرة" };
  return labels[confidence] || "غير محددة";
}

export function SourceVerificationBadge({ verification, showUnavailable = false }) {
  const item = asRecord(verification);
  if (!showUnavailable && !hasVerificationData(item)) return null;

  const status = getSourceVerificationMeta(item.verification_status, item.confidence);
  const sourceName = availableText(item.source_label) || availableText(item.official_source);
  const href = validHttpUrl(item.source_url);
  const summary = availableText(item.summary_ar);
  const checks = Object.entries(asRecord(item.verification_checks));
  const isOfficial = typeof item.verification_status === "string" &&
    item.verification_status.trim().toUpperCase() === "VERIFIED_OFFICIAL" &&
    typeof item.confidence === "string" && item.confidence.trim().toUpperCase() === "HIGH";

  return (
    <div className={`legal-verification-meta legal-verification-source tone-${status.tone}`} dir="rtl">
      <div className="legal-verification-heading">
        <span className={`audit-status-badge tone-${status.tone}`}>{status.label}</span>
        <span className="legal-verification-confidence">الثقة: {confidenceLabel(item.confidence)}</span>
      </div>
      {sourceName && <span className="legal-verification-source-name">{sourceName}</span>}
      {href && (
        <a
          className="audit-source-link legal-verification-link"
          href={href}
          target="_blank"
          rel="noopener noreferrer"
        >
          <Icon name="external" size={14} />
          <span>{isOfficial ? "عرض المصدر الرسمي" : "فتح المرجع"}</span>
        </a>
      )}
      {(summary || checks.length > 0 || showUnavailable) && (
        <details className="legal-verification-details">
          <summary>تفاصيل التوثيق</summary>
          <p>{summary || "لم تُرجع الخدمة ملخصاً لتفاصيل التوثيق."}</p>
          {checks.length > 0 && (
            <dl>
              {checks.map(([key, value]) => (
                <div key={key}>
                  <dt>{verificationCheckLabels[key] || key}</dt>
                  <dd>{verificationCheckValue(value)}</dd>
                </div>
              ))}
            </dl>
          )}
        </details>
      )}
    </div>
  );
}

export function LegalValidityIndicator({ validity, showUnavailable = false, compact = false }) {
  const item = asRecord(validity);
  const hasData = Boolean(
    item.validity_state || item.status || item.effective_date ||
    typeof item.is_amended === "boolean" || item.amended_by || item.warning_ar
  );
  if (!showUnavailable && !hasData) return null;

  const state = getValidityMeta(item.validity_state);
  const effectiveDate = availableText(item.effective_date);
  const amendedBy = availableText(item.amended_by);
  const warning = availableText(item.warning_ar);
  const stateKey = typeof item.validity_state === "string" ? item.validity_state.trim().toUpperCase() : "";
  const warningRole = ["REPEALED_OR_EXPIRED", "NOT_YET_IN_FORCE"].includes(stateKey) ? "alert" : "note";
  const dateDirection = /^\d{4}(?:[-/]\d{1,2}){0,2}$/.test(effectiveDate) ? "ltr" : "rtl";

  return (
    <div className={`legal-validity-meta tone-${state.tone}${compact ? " compact" : ""}`} dir="rtl">
      <div className="legal-validity-heading">
        <span className={`audit-status-badge tone-${state.tone}`}>
          <Icon name={state.icon} size={14} />
          {state.label}
        </span>
        {effectiveDate && (
          <span className="legal-validity-date">
            <span>تاريخ النفاذ المسجل:</span>
            <bdi dir={dateDirection}>{effectiveDate}</bdi>
          </span>
        )}
      </div>
      {(amendedBy || typeof item.is_amended === "boolean" || availableText(item.status)) && (
        <div className="legal-validity-details">
          {amendedBy && <span><strong>التعديل المرتبط:</strong> {amendedBy}</span>}
          {typeof item.is_amended === "boolean" && (
            <span><strong>بيانات التعديل:</strong> {item.is_amended ? "معدّل" : "لا يظهر تعديل مسجل"}</span>
          )}
          {availableText(item.status) && <span><strong>الحالة الواردة:</strong> {item.status}</span>}
        </div>
      )}
      {warning && (
        <div className={`audit-legal-warning tone-${state.tone}`} role={warningRole}>
          <Icon name="alert" size={17} />
          <div>
            <strong>تنبيه قانوني كما ورد من الخدمة</strong>
            <p>{warning}</p>
          </div>
        </div>
      )}
    </div>
  );
}
