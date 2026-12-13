import { EmptyState, Icon } from "../common/UI";
import AuditSimilarityBadge from "./AuditSimilarityBadge";
import {
  conflictSummaryCards,
  formatConflictCount,
  getClassificationMeta,
  getSeverityMeta
} from "../../config/auditConflict";
import { LegalValidityIndicator, SourceVerificationBadge } from "../common/LegalVerificationBadges";

function asRecord(value) {
  return value && typeof value === "object" && !Array.isArray(value) ? value : {};
}

function availableText(value) {
  return typeof value === "string" && value.trim() ? value : "";
}

function displayArticleNumber(value) {
  if (typeof value === "number" && Number.isFinite(value)) return String(value);
  return availableText(value) || "غير محدد";
}

function diagnosticLabel(value) {
  if (typeof value === "string") return value.trim();
  if (typeof value === "number" && Number.isFinite(value)) return String(value);
  const item = asRecord(value);
  return availableText(item.text || item.label || item.term || item.name);
}

function diagnosticValues(value) {
  return Array.isArray(value) ? value.map(diagnosticLabel).filter(Boolean) : [];
}

function DiagnosticList({ label, values }) {
  if (!values.length) return null;
  return (
    <div className="conflict-diagnostic-list">
      <h5>{label}</h5>
      <div className="conflict-term-list">
        {values.map((value, index) => <span className="conflict-term" key={`${value}-${index}`}>{value}</span>)}
      </div>
    </div>
  );
}

function EvidenceQuote({ title, text, tone }) {
  const quote = availableText(text);
  return (
    <article className={`conflict-evidence-card evidence-${tone}`}>
      <h5>{title}</h5>
      <blockquote dir="rtl" lang="ar">
        {quote || "لا يتوفر نص مقتبس لهذه المادة."}
      </blockquote>
    </article>
  );
}

export function ConflictSummary({ summary }) {
  const data = asRecord(summary);
  return (
    <section className="conflict-summary-section" aria-labelledby="conflict-summary-title" dir="rtl">
      <div className="conflict-section-heading">
        <div>
          <h3 id="conflict-summary-title">ملخص نتائج التدقيق القانوني</h3>
          <p>تصنيف المواد وفق طبيعة العلاقة القانونية المكتشفة</p>
        </div>
      </div>
      <div className="conflict-summary-grid">
        {conflictSummaryCards.map((card) => {
          const classification = getClassificationMeta(card.classification);
          return (
            <article className={`conflict-summary-card conflict-tone-${classification.tone}`} key={card.key}>
              <div className="conflict-summary-card-top">
                <span className="conflict-summary-icon"><Icon name={card.icon} size={19} /></span>
                <span className="conflict-summary-count">{formatConflictCount(data[card.key])}</span>
              </div>
              <h4>{classification.summaryLabel || classification.label}</h4>
              <p>{card.description}</p>
            </article>
          );
        })}
      </div>
    </section>
  );
}

export function ConflictAnalysisCard({ item: rawItem, submittedText, sourceVerification, validity }) {
  const item = asRecord(rawItem);
  const evidence = asRecord(item.evidence);
  const diagnostics = asRecord(item.legal_diagnostics);
  const classification = getClassificationMeta(item.classification);
  const severity = getSeverityMeta(item.severity);
  const draftTriggers = diagnosticValues(diagnostics.draft_triggers);
  const existingTriggers = diagnosticValues(diagnostics.existing_triggers);
  const sharedTerms = diagnosticValues(diagnostics.shared_legal_terms);
  const showPolarityClash = diagnostics.polarity_clash === true;
  const showNumericMismatch = diagnostics.numeric_mismatch === true;
  const hasDiagnostics = draftTriggers.length > 0 || existingTriggers.length > 0 ||
    sharedTerms.length > 0 || showPolarityClash || showNumericMismatch;
  const legislationTitle = availableText(evidence.legislation_title) ||
    availableText(item.legislation_title) || "تشريع غير محدد";
  const articleNumber = displayArticleNumber(evidence.article_number ?? item.article_number);

  return (
    <article className={`conflict-analysis-card conflict-tone-${classification.tone}`} dir="rtl">
      <header className="conflict-analysis-header">
        <div className="conflict-analysis-badges">
          <span className={`conflict-badge conflict-tone-${classification.tone}`}>
            {classification.label}
          </span>
          <span className={`conflict-badge conflict-tone-${severity.tone}`}>
            <span>مستوى الخطورة</span>
            <strong>{severity.label}</strong>
          </span>
        </div>
        <dl className="conflict-analysis-meta">
          <div>
            <dt>التشريع</dt>
            <dd>{legislationTitle}</dd>
          </div>
          <div>
            <dt>رقم المادة</dt>
            <dd>{articleNumber}</dd>
          </div>
          <div>
            <dt>نسبة التشابه</dt>
            <dd>
              <AuditSimilarityBadge
                article={item}
                submittedText={submittedText}
                evidenceText={evidence.existing_clause_evidence}
                showMeter
                showLabel={false}
              />
            </dd>
          </div>
        </dl>
      </header>

      {(sourceVerification || validity) && (
        <div className="conflict-legal-metadata">
          <SourceVerificationBadge verification={sourceVerification} />
          <LegalValidityIndicator validity={validity} compact />
        </div>
      )}

      <section className="conflict-card-section">
        <h4>التعليل القانوني</h4>
        <div className={`conflict-explanation conflict-tone-${classification.tone}`}>
          <p>{availableText(item.explanation_ar) || "لم يرد تعليل قانوني في نتيجة الخدمة."}</p>
        </div>
      </section>

      {hasDiagnostics && (
        <section className="conflict-card-section">
          <h4>المؤشرات التشخيصية</h4>
          <div className="conflict-diagnostics">
            <DiagnosticList label="الألفاظ الواردة في المسودة" values={draftTriggers} />
            <DiagnosticList label="الألفاظ الواردة في التشريع النافذ" values={existingTriggers} />
            {showPolarityClash && (
              <div className="conflict-diagnostic-flag">
                <Icon name="alert" size={16} />
                <span>تعارض الأثر القانوني</span>
              </div>
            )}
            {showNumericMismatch && (
              <div className="conflict-diagnostic-flag">
                <Icon name="alert" size={16} />
                <span>اختلاف القيم أو الحدود الرقمية</span>
              </div>
            )}
            <DiagnosticList label="المصطلحات القانونية المشتركة" values={sharedTerms} />
          </div>
        </section>
      )}

      <section className="conflict-card-section">
        <div className="conflict-evidence-heading">
          <div>
            <h4>مقارنة الأدلة والنصوص القانونية</h4>
            <p>مقارنة النص المدخل مع الأحكام الواردة في التشريع النافذ.</p>
          </div>
        </div>
        <div className="conflict-evidence-grid">
          <EvidenceQuote
            title="الدليل من النص المدخل"
            text={evidence.draft_clause_evidence}
            tone="draft"
          />
          <EvidenceQuote
            title="الدليل من النص النافذ"
            text={evidence.existing_clause_evidence}
            tone="existing"
          />
        </div>
      </section>
    </article>
  );
}

export function ConflictAnalysisEmptyState({ message }) {
  return (
    <EmptyState
      title="لا تتوفر تحليلات تفصيلية"
      description={availableText(message) || "لم تتوفر أدلة قانونية كافية لإجراء مقارنة موثوقة بين النص المدخل والتشريعات الموجودة."}
      icon="search"
    />
  );
}
