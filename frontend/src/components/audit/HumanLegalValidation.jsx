import { EmptyState, Icon } from "../common/UI";
import {
  asArray,
  asRecord,
  availableText,
  getHumanValidationMeta
} from "../../utils/legalVerification";

function ValidationTrailEntry({ entry: rawEntry }) {
  const entry = asRecord(rawEntry);
  const status = getHumanValidationMeta(entry.validation_status);
  const label = availableText(entry.status_label_ar) || status.label;
  const reviewer = availableText(entry.reviewer_name);
  const role = availableText(entry.reviewer_role);
  const notes = availableText(entry.notes_ar);
  const validatedAt = availableText(entry.validated_at);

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
        {availableText(entry.previous_decision) && availableText(entry.new_decision) && (
          <p className="human-validation-transition">
            {entry.previous_decision} ← {entry.new_decision}
          </p>
        )}
      </div>
    </article>
  );
}

export default function HumanLegalValidation({ validation }) {
  const item = asRecord(validation);
  const validationMeta = getHumanValidationMeta(item.validation_status);
  const statusLabel = availableText(item.status_label_ar) || validationMeta.label;
  const reviewerName = availableText(item.reviewer_name);
  const reviewerRole = availableText(item.reviewer_role);
  const notes = availableText(item.notes_ar);
  const validatedAt = availableText(item.validated_at);
  const trail = asArray(item.audit_trail);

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
        <p>إرسال قرار اعتماد غير متاح حالياً. يلزم أن تتحقق الخدمة من صلاحية المراجع وتحفظ القرار وسجلّه قبل تفعيل الإرسال.</p>
      </div>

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
