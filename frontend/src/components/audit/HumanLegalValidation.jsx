import { useEffect, useState } from "react";
import { Button, EmptyState, Icon } from "../common/UI";
import {
  asArray,
  asRecord,
  availableText,
  getHumanValidationMeta,
  humanValidationDecisions
} from "../../utils/legalVerification";

function ValidationTrailEntry({ entry: rawEntry }) {
  const entry = asRecord(rawEntry);
  const status = getHumanValidationMeta(entry.validation_status);
  const label = availableText(entry.status_label_ar) || status.label;
  const reviewer = availableText(entry.reviewer_name);
  const role = availableText(entry.reviewer_role);
  const notes = availableText(entry.notes_ar);
  const validatedAt = availableText(entry.validated_at);
  const previousDecision = availableText(entry.previous_decision)
    ? getHumanValidationMeta(entry.previous_decision).label
    : "";
  const newDecision = availableText(entry.new_decision)
    ? getHumanValidationMeta(entry.new_decision).label
    : "";

  return (
    <article className="human-validation-trail-entry">
      <span className={`human-validation-timeline-marker tone-${status.tone}`} aria-hidden="true">
        <Icon name={status.tone === "success" ? "check" : status.tone === "danger" ? "alert" : "info"} size={14} />
      </span>
      <div className="human-validation-trail-content">
        <div className="human-validation-trail-heading">
          <span className={`audit-status-badge tone-${status.tone}`}>{label}</span>
          {validatedAt && <time dir="ltr">{validatedAt}</time>}
        </div>
        {(reviewer || role) && (
          <p className="human-validation-reviewer">
            {reviewer && <strong>{reviewer}</strong>}
            {reviewer && role && <span> · </span>}
            {role && <span>{role}</span>}
          </p>
        )}
        {notes && (
          <div className="human-validation-note-block">
            <strong>ملاحظات المراجعة</strong>
            <p className="human-validation-notes">{notes}</p>
          </div>
        )}
        {previousDecision && newDecision && (
          <p className="human-validation-transition">
            {previousDecision} ← {newDecision}
          </p>
        )}
      </div>
    </article>
  );
}

export default function HumanLegalValidation({
  validation,
  onSubmit,
  submitting = false,
  error = "",
  success = ""
}) {
  const [form, setForm] = useState({
    validationStatus: "",
    reviewerName: "",
    reviewerToken: "",
    reviewerRole: "",
    notes: ""
  });
  const [fieldErrors, setFieldErrors] = useState({});
  const [messageDismissed, setMessageDismissed] = useState(false);
  useEffect(() => {
    setMessageDismissed(false);
  }, [error, success]);
  const item = asRecord(validation);
  const validationMeta = getHumanValidationMeta(item.validation_status);
  const statusLabel = availableText(item.status_label_ar) || validationMeta.label;
  const reviewerName = availableText(item.reviewer_name);
  const reviewerRole = availableText(item.reviewer_role);
  const notes = availableText(item.notes_ar);
  const validatedAt = availableText(item.validated_at);
  const trail = asArray(item.audit_trail);

  const updateField = (field, value) => {
    setForm((current) => ({ ...current, [field]: value }));
    setFieldErrors((current) => ({ ...current, [field]: "" }));
    setMessageDismissed(true);
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    const errors = {};
    if (!humanValidationDecisions.some((decision) => decision.value === form.validationStatus)) {
      errors.validationStatus = "اختر قرار المراجعة القانونية.";
    }
    const reviewerName = form.reviewerName.trim();
    if (reviewerName.length < 2) {
      errors.reviewerName = "أدخل اسم المراجع (حرفان على الأقل).";
    } else if (reviewerName.length > 120) {
      errors.reviewerName = "يجب ألا يتجاوز اسم المراجع 120 حرفاً.";
    }
    if (form.reviewerRole.trim().length > 120) {
      errors.reviewerRole = "يجب ألا تتجاوز الصفة القانونية 120 حرفاً.";
    }
    if (form.notes.length > 1000) {
      errors.notes = "يجب ألا تتجاوز الملاحظات 1000 حرف.";
    }
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) return;
    onSubmit?.({
      validationStatus: form.validationStatus,
      reviewerName,
      reviewerToken: form.reviewerToken.trim(),
      reviewerRole: form.reviewerRole.trim(),
      notes: form.notes.trim()
    });
  };

  return (
    <section className="audit-verification-section human-validation-section" aria-labelledby="human-validation-title" dir="rtl">
      <div className="audit-verification-heading">
        <div>
          <h3 id="human-validation-title">الاعتماد والمراجعة القانونية</h3>
          <p>حالة المراجعة البشرية منفصلة عن نتيجة التحليل الآلي.</p>
        </div>
      </div>
      {validation ? (
        <div className={`human-validation-status-card tone-${validationMeta.tone}`}>
          <div className="human-validation-status-heading">
            <span className={`audit-status-badge tone-${validationMeta.tone}`}>{statusLabel}</span>
            {validatedAt && <time dir="ltr">{validatedAt}</time>}
          </div>
          {(reviewerName || reviewerRole) ? (
            <p className="human-validation-reviewer">
              {reviewerName && <strong>{reviewerName}</strong>}
              {reviewerName && reviewerRole && <span> · </span>}
              {reviewerRole && <span>{reviewerRole}</span>}
            </p>
          ) : (
            <p className="audit-unavailable-copy">لم تُسجل هوية مراجع أو اعتماد بشري لهذا التدقيق.</p>
          )}
          {notes && (
            <div className="human-validation-note-block">
              <strong>ملاحظات الحالة</strong>
              <p className="human-validation-notes">{notes}</p>
            </div>
          )}
        </div>
      ) : (
        <EmptyState title="لا تتوفر حالة مراجعة بشرية" description="لم تُرجع الخدمة بيانات مراجعة قانونية لهذا التدقيق." icon="shield" />
      )}

      <div className="human-validation-submit-notice" role="note">
        <Icon name="info" size={18} />
        <p>تنبيه: خدمة التسجيل الحالية لا تتحقق من هوية المراجع ولا تحفظ القرار بشكل دائم أو تربطه بمعرّف التدقيق. الاسم المدخل إقرار ذاتي فقط.</p>
      </div>

      <form className="human-validation-form" onSubmit={handleSubmit} noValidate>
        <fieldset disabled={submitting}>
          <legend>تسجيل قرار المراجعة</legend>
          <div className="human-validation-field">
            <span className="human-validation-field-label" id="validation-decision-label">قرار المراجعة القانونية</span>
            <div className={`human-validation-decision-list ${fieldErrors.validationStatus ? "field-error" : ""}`} role="radiogroup" aria-labelledby="validation-decision-label">
              {humanValidationDecisions.map((decision) => (
                <label className={`human-validation-decision tone-${decision.tone} ${form.validationStatus === decision.value ? "selected" : ""}`} key={decision.value}>
                  <input
                    type="radio"
                    name="validation-status"
                    value={decision.value}
                    checked={form.validationStatus === decision.value}
                    aria-invalid={Boolean(fieldErrors.validationStatus)}
                    onChange={(event) => updateField("validationStatus", event.target.value)}
                  />
                  <span>{decision.label}</span>
                </label>
              ))}
            </div>
            {fieldErrors.validationStatus && <span className="human-validation-field-error">{fieldErrors.validationStatus}</span>}
          </div>

          <div className="human-validation-form-grid">
            <label className="human-validation-field" htmlFor="validation-reviewer-name">
              <span className="human-validation-field-label">اسم المراجع</span>
              <input
                id="validation-reviewer-name"
                type="text"
                value={form.reviewerName}
                minLength={2}
                maxLength={120}
                autoComplete="name"
                aria-invalid={Boolean(fieldErrors.reviewerName)}
                onChange={(event) => updateField("reviewerName", event.target.value)}
                required
              />
              {fieldErrors.reviewerName && <span className="human-validation-field-error">{fieldErrors.reviewerName}</span>}
            </label>

            <label className="human-validation-field" htmlFor="validation-reviewer-role">
              <span className="human-validation-field-label">الصفة القانونية <span>(اختياري)</span></span>
              <input
                id="validation-reviewer-role"
                type="text"
                value={form.reviewerRole}
                maxLength={120}
                aria-invalid={Boolean(fieldErrors.reviewerRole)}
                onChange={(event) => updateField("reviewerRole", event.target.value)}
              />
              {fieldErrors.reviewerRole && <span className="human-validation-field-error">{fieldErrors.reviewerRole}</span>}
            </label>
          </div>

          <label className="human-validation-field" htmlFor="validation-review-notes">
            <span className="human-validation-field-label">ملاحظات المراجعة <span>(اختياري)</span></span>
            <textarea
              id="validation-review-notes"
              rows={4}
              value={form.notes}
              maxLength={1000}
              aria-invalid={Boolean(fieldErrors.notes)}
              onChange={(event) => updateField("notes", event.target.value)}
            />
            <span className="human-validation-input-hint">{form.notes.length}/1000</span>
            {fieldErrors.notes && <span className="human-validation-field-error">{fieldErrors.notes}</span>}
          </label>

          {error && !messageDismissed && <div className="inline-error" role="alert"><Icon name="alert" size={17} />{error}</div>}
          {success && !messageDismissed && <div className="human-validation-success" role="status"><Icon name="check" size={17} />{success}</div>}
          <div className="human-validation-form-actions">
            <Button type="submit" icon={submitting ? undefined : "audit"} disabled={submitting || !onSubmit}>
              {submitting ? "جارٍ إرسال قرار المراجعة..." : "إرسال قرار المراجعة"}
            </Button>
          </div>
        </fieldset>
      </form>

      <div className="audit-verification-records">
        <h4>سجل المراجعات القانونية</h4>
        {trail.length > 0 ? (
          <div className="human-validation-timeline">
            {trail.map((entry, index) => (
              <ValidationTrailEntry
                key={entry?.id ?? `${entry?.validated_at || "review"}-${index}`}
                entry={entry}
              />
            ))}
          </div>
        ) : (
          <EmptyState title="لا توجد مراجعات بشرية مسجلة" description="سيظهر سجل المراجعات عند توفر إدخالات موثقة من الخدمة." icon="history" />
        )}
      </div>
    </section>
  );
}
