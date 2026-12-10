import { EmptyState, Icon } from "../common/UI";
import {
  asArray,
  asRecord,
  availableText,
  effectiveDateSummaryCards,
  getValidityMeta
} from "../../utils/legalVerification";
import VerificationSummary from "./VerificationSummary";

function ValidityCard({ article }) {
  const item = asRecord(article);
  const validity = getValidityMeta(item.validity_state);
  const title = availableText(item.legislation_title) || "تشريع غير محدد";
  const articleNumber = availableText(item.article_number);
  const effectiveDate = availableText(item.effective_date) || "غير محدد";
  const warning = availableText(item.warning_ar);
  const direction = /^\d{4}(?:[-/]\d{1,2}){0,2}$/.test(effectiveDate) ? "ltr" : "rtl";

  return (
    <article className="audit-validity-card">
      <header className="audit-validity-card-heading">
        <div className="min-w-0">
          <h4>{articleNumber ? `المادة ${articleNumber} — ${title}` : title}</h4>
          <span className={`audit-status-badge tone-${validity.tone}`}>
            <Icon name={validity.icon} size={14} />
            {validity.label}
          </span>
        </div>
      </header>
      <div className="audit-validity-date">
        <span>تاريخ النفاذ</span>
        <bdi dir={direction}>{effectiveDate}</bdi>
      </div>
      {warning && (
        <div className="audit-legal-warning" role="note">
          <Icon name="alert" size={17} />
          <div>
            <strong>تنبيه قانوني</strong>
            <p>{warning}</p>
          </div>
        </div>
      )}
    </article>
  );
}

export default function EffectiveDateTracking({ summary, tracking }) {
  const items = asArray(tracking);
  return (
    <section className="audit-verification-section" aria-labelledby="audit-validity-title" dir="rtl">
      <VerificationSummary
        title="تاريخ النفاذ وحالة السريان"
        subtitle="حالة السريان والتواريخ كما وردت من خدمة التدقيق، دون إعادة احتسابها في الواجهة."
        cards={effectiveDateSummaryCards}
        summary={summary}
      />
      <div className="audit-verification-records">
        <h4 id="audit-validity-title">حالة سريان المواد المرجعية</h4>
        {items.length > 0 ? (
          <div className="audit-validity-grid">
            {items.map((article, index) => {
              const item = asRecord(article);
              return <ValidityCard key={item.article_id ?? item.id ?? index} article={article} />;
            })}
          </div>
        ) : (
          <EmptyState title="لا تتوفر سجلات لحالة السريان" description="لم تُرجع الخدمة بيانات نفاذ فردية للمواد." icon="calendar" />
        )}
      </div>
    </section>
  );
}
