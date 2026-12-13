import { useState } from "react";
import { usePageActions } from "../context/PageActionsContext";
import { api, getErrorMessage } from "../services/api";
import LegalProse from "../components/common/LegalProse";
import TextDiffViewer from "../components/common/TextDiffViewer";
import {
  ConflictAnalysisCard,
  ConflictAnalysisEmptyState,
  ConflictSummary
} from "../components/audit/ConflictAnalysis";
import OfficialSourceVerification from "../components/audit/OfficialSourceVerification";
import EffectiveDateTracking from "../components/audit/EffectiveDateTracking";
import AmendmentHistory from "../components/audit/AmendmentHistory";
import AuditSimilarityBadge from "../components/audit/AuditSimilarityBadge";
import AuditDisclosure from "../components/audit/AuditDisclosure";
import {
  asArray,
  asRecord,
  availableText
} from "../utils/legalVerification";
import {
  Button,
  EmptyState,
  Icon,
  LoadingState,
  OfficialSource,
  PageHeader,
  Panel,
  StatusBadge
} from "../components/common/UI";

const contractSample = "يحق لصاحب العمل منفرداً تحويل عقد العامل الدائم إلى نظام العمل المرن وتخفيض أجره بما يتناسب مع ساعات العمل دون الحاجة لموافقة العامل الخطية.";
const draftSample = "يلتزم صاحب العمل بتطبيق نظام العمل المرن على كافة العاملين دون الحاجة لموافقة خطية أو اتفاق مسبق.";

const statusInfo = {
  compliant: ["مطابق للقانون", "assessment-success"],
  non_compliant: ["مخالف / باطل قانوناً", "assessment-danger"],
  partial_conflict: ["يحتاج تعديل صياغي", "assessment-warning"],
  insufficient_evidence: ["عدم كفاية الأدلة الموثقة للحكم", "assessment-neutral"],
  out_of_scope: ["خارج نطاق التشريعات المفهرسة", "assessment-neutral"]
};

const riskLabels = { low: "منخفض", medium: "متوسط", high: "مرتفع", unknown: "غير محدد" };

function asList(value) {
  if (Array.isArray(value)) return value;
  return value == null || value === "" ? [] : [value];
}

function textValue(value) {
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value.map((item) => typeof item === "string" ? item : item?.text || item?.label || JSON.stringify(item)).join("\n");
  if (value && typeof value === "object") return value.text || value.summary || value.description || JSON.stringify(value);
  return "";
}

function indexByArticleId(items) {
  return new Map(items.flatMap((item) => {
    const record = asRecord(item);
    const id = record.article_id ?? record.id;
    return id == null ? [] : [[String(id), record]];
  }));
}

function indexEvidenceByArticleId(items) {
  return new Map(items.flatMap((item) => {
    const record = asRecord(item);
    const evidence = asRecord(record.evidence);
    const id = evidence.article_id ?? record.article_id;
    const text = availableText(evidence.existing_clause_evidence);
    return id == null || !text ? [] : [[String(id), text]];
  }));
}

export default function AuditPage() {
  const { openArticle } = usePageActions();
  const [mode, setMode] = useState("contract");
  const [text, setText] = useState("");
  const [submittedClause, setSubmittedClause] = useState("");
  const [result, setResult] = useState(null);
  const [state, setState] = useState({ loading: false, error: "", copied: false });

  const submit = async (event) => {
    event?.preventDefault();
    const clause = text.trim();
    if (!clause || state.loading) return;
    setState({ loading: true, error: "", copied: false });
    setResult(null);
    setSubmittedClause(clause);
    try {
      setResult(await api.audit({ clause_text: clause, mode }));
      setState({ loading: false, error: "", copied: false });
    } catch (error) {
      setState({ loading: false, error: getErrorMessage(error), copied: false });
    }
  };

  const handleKeyDown = (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      if (text.trim() && !state.loading) {
        void submit();
      }
    }
  };

  const selectMode = (nextMode) => {
    setMode(nextMode);
    setResult(null);
    setState({ loading: false, error: "", copied: false });
  };

  const copyRewrite = async () => {
    const rewrite = textValue(result?.suggested_rewrite);
    if (!rewrite) return;
    try {
      await navigator.clipboard.writeText(rewrite);
      setState((current) => ({ ...current, copied: true, error: "" }));
    } catch (error) {
      setState((current) => ({ ...current, error: getErrorMessage(error, "تعذّر النسخ من المتصفح.") }));
    }
  };

  const rawStatus = String(result?.compliance_status || "").toLowerCase();
  const [fallbackLabel, statusClass] = statusInfo[rawStatus] || ["حالة غير محددة", "assessment-neutral"];
  const violated = asList(result?.violated_articles);
  const references = asList(result?.referenced_articles);
  const rewriteText = textValue(result?.suggested_rewrite);
  const riskKey = String(result?.risk_level || "").toLowerCase();
  const conflictSummary = result?.conflict_summary &&
    typeof result.conflict_summary === "object" && !Array.isArray(result.conflict_summary)
    ? result.conflict_summary
    : null;
  const conflictAnalysis = Array.isArray(result?.conflict_analysis) ? result.conflict_analysis : [];
  const conflictEvidenceByArticle = indexEvidenceByArticleId(conflictAnalysis);
  const hasConflictData = conflictSummary !== null || Array.isArray(result?.conflict_analysis);
  const conflictEmptyMessage = [
    result?.insufficient_evidence_message,
    result?.insufficient_evidence,
    result?.message,
    result?.detail
  ].find((value) => typeof value === "string" && value.trim());
  const sourceVerificationSummary = asRecord(result?.source_verification_summary);
  const sourceVerification = asArray(result?.source_verification);
  const sourceVerificationByArticle = indexByArticleId(sourceVerification);
  const hasSourceVerification = Object.keys(sourceVerificationSummary).length > 0 ||
    Array.isArray(result?.source_verification);
  const effectiveDateSummary = asRecord(result?.effective_date_summary);
  const effectiveDateTracking = asArray(result?.effective_date_tracking);
  const validityByArticle = indexByArticleId(effectiveDateTracking);
  const hasEffectiveDateTracking = Object.keys(effectiveDateSummary).length > 0 ||
    Array.isArray(result?.effective_date_tracking);
  const amendmentSummary = asRecord(result?.amendment_summary);
  const amendmentHistory = asArray(result?.amendment_history);
  const hasAmendmentHistory = Object.keys(amendmentSummary).length > 0 ||
    Array.isArray(result?.amendment_history);
  const hasActualConflict = Number(conflictSummary?.actual_conflicts) > 0 ||
    conflictAnalysis.some((item) => item?.classification === "ACTUAL_LEGAL_CONFLICT");
  const riskClass = ["low", "medium", "high"].includes(riskKey) ? `risk-${riskKey}` : "risk-unknown";
  const riskLabel = riskLabels[riskKey] || "غير محدد";

  return (
    <div className="animate-enter">
      <PageHeader
        eyebrow="تدقيق النصوص القانونية"
        title="مدقق النصوص القانونية"
        description="أدخل بنداً عقدياً أو مسودة تشريع لمراجعتها في ضوء النصوص القانونية المرجعية."
      />

      <Panel className="workspace-panel audit-workspace">
        <div className="audit-mode-grid" role="group" aria-label="نمط التدقيق">
          <button
            type="button"
            className={`audit-mode-card ${mode === "contract" ? "active" : ""}`}
            aria-pressed={mode === "contract"}
            disabled={state.loading}
            onClick={() => selectMode("contract")}
          >
            <span className="audit-mode-icon"><Icon name="book" size={20} /></span>
            <span>
              <strong>عقد أو لائحة</strong>
              <span>مراجعة الشروط والالتزامات.</span>
            </span>
          </button>

          <button
            type="button"
            className={`audit-mode-card ${mode === "draft" ? "active" : ""}`}
            aria-pressed={mode === "draft"}
            disabled={state.loading}
            onClick={() => selectMode("draft")}
          >
            <span className="audit-mode-icon"><Icon name="audit" size={20} /></span>
            <span>
              <strong>مسودة تشريع</strong>
              <span>مراجعة التداخل مع النصوص السارية.</span>
            </span>
          </button>
        </div>

        <form className="question-form" onSubmit={submit}>
          <label htmlFor="audit-text">
            {mode === "contract" ? "نص البند أو اللائحة" : "نص المادة المقترحة"}
          </label>
          <div className="composer-box">
            <textarea
              id="audit-text"
              value={text}
              onChange={(event) => setText(event.target.value)}
              onKeyDown={handleKeyDown}
              rows={6}
              required
              disabled={state.loading}
              placeholder={mode === "contract"
                ? "الصق نص البند أو اللائحة هنا..."
                : "الصق نص المادة المقترحة هنا..."}
            />
            <div className="composer-footer">
              <div className="composer-meta-group">
                <span className="tabular-nums">{text.length.toLocaleString("ar")} حرف</span>
                <span className="kbd-hint" dir="ltr">Ctrl + Enter</span>
              </div>
              <div className="composer-actions">
                {text && !state.loading && (
                  <Button type="button" variant="quiet" size="sm" onClick={() => setText("")}>
                    مسح النص
                  </Button>
                )}
                <Button type="submit" icon="audit" disabled={!text.trim() || state.loading}>
                  {state.loading ? "جارٍ التدقيق..." : "تدقيق النص"}
                </Button>
              </div>
            </div>
          </div>

          <details className="audit-samples">
            <summary>استخدم نموذجاً جاهزاً</summary>
            <div className="chip-list">
              <button
                type="button"
                className={`sample-chip ${text.trim() === contractSample ? "active-chip" : ""}`}
                disabled={state.loading}
                onClick={() => { selectMode("contract"); setText(contractSample); }}
              >
                مثال بند عقد
              </button>
              <button
                type="button"
                className={`sample-chip ${text.trim() === draftSample ? "active-chip" : ""}`}
                disabled={state.loading}
                onClick={() => { selectMode("draft"); setText(draftSample); }}
              >
                مثال مسودة تشريع
              </button>
            </div>
          </details>
        </form>

        {state.error && (
          <div className="inline-error" role="alert">
            <Icon name="alert" size={18} />
            <span>{state.error}</span>
          </div>
        )}

        {state.loading && (
          <LoadingState label="جارٍ مقارنة النص بالمواد القانونية..." />
        )}
      </Panel>

      {result && (
        <div className="audit-results animate-enter" aria-live="polite">
          <section className="audit-primary-results">
            <div className={`assessment-banner ${statusClass}`}>
              <div className="assessment-header-copy">
                <p className="eyebrow !mb-1">حالة الامتثال</p>
                <h2>{result.status_label || fallbackLabel}</h2>
              </div>
              <div className="assessment-banner-actions">
                <div className={`audit-risk-summary ${riskClass}`}>
                  <span>مستوى الخطورة</span>
                  <strong>{riskLabel}</strong>
                </div>
                <Button type="button" variant="secondary" size="sm" onClick={() => window.print()}>
                  طباعة
                </Button>
              </div>
            </div>

            <div className="assessment-meta">
              <span className="meta-pill">
                النمط: {result.mode === "draft" ? "مسودة تشريع" : result.mode === "contract" ? "بند عقد / لائحة" : mode === "draft" ? "مسودة تشريع" : "بند عقد / لائحة"}
              </span>
              <span className="meta-pill">
                المراجع: <strong>{references.length.toLocaleString("ar")}</strong>
              </span>
            </div>

            <section className="result-block assessment-summary">
              <h3>ملخص التدقيق</h3>
              <p>{textValue(result.summary) || "لم ترد خلاصة تنفيذية في نتيجة الخدمة."}</p>
            </section>

            {hasActualConflict && (
              <div className="audit-critical-notice" role="alert">
                <Icon name="alert" size={18} />
                <div>
                  <strong>رُصد تعارض قانوني فعلي</strong>
                  <p>راجع الأدلة والتفاصيل قبل اتخاذ القرار.</p>
                </div>
              </div>
            )}

            {violated.length > 0 && (
              <section className="audit-violations" aria-labelledby="audit-violations-title">
                <div className="section-heading">
                  <h3 id="audit-violations-title">مواد متعارضة أو منتهكة</h3>
                  <span className="count-pill">{violated.length.toLocaleString("ar")}</span>
                </div>
                <div className="reference-list">
                  {violated.map((item, index) => (
                    <article className="finding-card" key={index}>
                      <Icon name="alert" size={18} />
                      <span>
                        {typeof item === "string"
                          ? item
                          : item.legislation_title
                            ? `${item.legislation_title} — المادة ${item.article_number ?? ""}`
                            : item.text || item.label || JSON.stringify(item)}
                      </span>
                      {item?.status && <StatusBadge status={item.status} />}
                    </article>
                  ))}
                </div>
              </section>
            )}

            {rewriteText && (
              <section className="audit-primary-rewrite" aria-labelledby="audit-rewrite-title">
                <div className="section-heading">
                  <div>
                    <h3 id="audit-rewrite-title">الصياغة البديلة المقترحة</h3>
                    <p className="muted-copy">راجع التعديل المقترح قبل استخدامه.</p>
                  </div>
                  <Button variant="secondary" size="sm" icon={state.copied ? "check" : "copy"} onClick={copyRewrite}>
                    {state.copied ? "تم النسخ" : "نسخ"}
                  </Button>
                </div>
                <TextDiffViewer
                  beforeText={submittedClause}
                  afterText={rewriteText}
                  beforeLabel="النص المُدخل"
                  afterLabel="الصياغة المقترحة"
                />
              </section>
            )}
          </section>

          {hasConflictData && (
            <AuditDisclosure
              title="مقارنة الأدلة والتداخل النصي"
              description="التصنيفات والأدلة التفصيلية الواردة من خدمة التدقيق."
              count={conflictAnalysis.length}
              countLabel="تحليل"
            >
              <ConflictSummary summary={conflictSummary} />
              <section className="conflict-analysis-section" aria-labelledby="conflict-analysis-title" dir="rtl">
                <div className="conflict-section-heading">
                  <div>
                    <h3 id="conflict-analysis-title">تفاصيل التعارض والتداخل</h3>
                    <p>مقارنة النص المدخل بالأحكام القانونية ذات الصلة.</p>
                  </div>
                </div>
                {conflictAnalysis.length > 0 ? (
                  <div className="conflict-analysis-list">
                    {conflictAnalysis.map((item, index) => {
                      const evidence = asRecord(item?.evidence);
                      const articleId = evidence.article_id ?? item?.article_id;
                      const lookupId = articleId == null ? "" : String(articleId);
                      return (
                        <ConflictAnalysisCard
                          key={`${lookupId || "conflict"}-${index}`}
                          item={item}
                          submittedText={submittedClause}
                          sourceVerification={sourceVerificationByArticle.get(lookupId)}
                          validity={validityByArticle.get(lookupId)}
                        />
                      );
                    })}
                  </div>
                ) : (
                  <ConflictAnalysisEmptyState message={conflictEmptyMessage} />
                )}
              </section>
            </AuditDisclosure>
          )}

          <AuditDisclosure
            title="التعليل القانوني"
            description="الأسباب التي استندت إليها نتيجة التدقيق."
          >
            <div className="audit-reasoning-content">
              {textValue(result.legal_reasoning) ? (
                <LegalProse text={textValue(result.legal_reasoning)} />
              ) : (
                <p className="muted-copy">لم يرد تعليل قانوني في نتيجة الخدمة.</p>
              )}
            </div>
          </AuditDisclosure>

          {hasSourceVerification && (
            <OfficialSourceVerification
              summary={sourceVerificationSummary}
              sources={sourceVerification}
            />
          )}

          {hasEffectiveDateTracking && (
            <EffectiveDateTracking
              summary={effectiveDateSummary}
              tracking={effectiveDateTracking}
            />
          )}

          {hasAmendmentHistory && (
            <AmendmentHistory summary={amendmentSummary} histories={amendmentHistory} />
          )}

          <AuditDisclosure
            title="المواد التشريعية المرجعية"
            description="النصوص والمصادر التي استند إليها المدقق."
            count={references.length}
            countLabel="مرجع"
          >
            {references.length ? (
              <div className="reference-list">
                {references.map((article, index) => {
                  const item = typeof article === "object" && article !== null ? article : {};
                  const articleKey = item.id == null ? "" : String(item.id);
                  return (
                    <article className="reference-card" key={item.id || index}>
                      <div>
                        <strong>{item.legislation_title || item.title || "تشريع غير محدد"}</strong>
                        <span>المادة {item.article_number ?? "—"}</span>
                      </div>
                      <div className="reference-card-meta">
                        <StatusBadge status={item.status} />
                        <AuditSimilarityBadge
                          article={item}
                          submittedText={submittedClause}
                          evidenceText={conflictEvidenceByArticle.get(articleKey)}
                          showMeter
                        />
                      </div>
                      <div className="reference-card-footer">
                        <OfficialSource
                          sourceUrl={item.source_url}
                          sourceLabel={item.source_label}
                          officialSource={item.official_source}
                        />
                        {item.id && (
                          <Button variant="secondary" size="sm" icon="book" onClick={() => openArticle(item.id)}>
                            عرض نص المادة
                          </Button>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>
            ) : (
              <EmptyState title="لا توجد مواد مرجعية مرفقة" description="لم تُرجع الخدمة مواد مرجعية لهذا النص." />
            )}
          </AuditDisclosure>
        </div>
      )}
    </div>
  );
}
