import { EmptyState, Icon, validHttpUrl } from "../common/UI";
import {
  asArray,
  asRecord,
  availableText,
  getSourceVerificationMeta,
  sourceVerificationSummaryCards
} from "../../utils/legalVerification";
import VerificationSummary from "./VerificationSummary";

function SourceVerificationCard({ source }) {
  const item = asRecord(source);
  const status = getSourceVerificationMeta(item.verification_status);
  const title = availableText(item.legislation_title) || "تشريع غير محدد";
  const sourceReference = availableText(item.source_label) || availableText(item.official_source);
  const href = validHttpUrl(item.source_url);
  const lawDetails = [
    availableText(item.law_number) && `رقم (${item.law_number})`,
    availableText(item.law_year) && `لسنة ${item.law_year}`,
    availableText(item.article_number) && `المادة ${item.article_number}`
  ].filter(Boolean);

  return (
    <article className="audit-source-card">
      <div className="audit-source-card-heading">
        <div className="min-w-0">
          <h4>{title}</h4>
          {lawDetails.length > 0 && <p>{lawDetails.join(" · ")}</p>}
        </div>
        <span className={`audit-status-badge tone-${status.tone}`}>{status.label}</span>
      </div>
      <div className="audit-source-card-reference">
        <strong>مرجع المصدر</strong>
        <span>{sourceReference || "مرجع المصدر غير متوفر"}</span>
      </div>
      {href ? (
        <a className="audit-source-link" href={href} target="_blank" rel="noopener noreferrer">
          <Icon name="external" size={15} />
          <span>عرض المصدر الرسمي</span>
        </a>
      ) : (
        <p className="audit-unavailable-copy">مرجع المصدر غير متوفر</p>
      )}
    </article>
  );
}

export default function OfficialSourceVerification({ summary, sources }) {
  const items = asArray(sources);
  return (
    <section className="audit-verification-section" aria-labelledby="audit-source-verification-title" dir="rtl">
      <VerificationSummary
        title="التحقق من المصادر الرسمية"
        subtitle="حالة توثيق المصادر كما وردت من خدمة التدقيق."
        cards={sourceVerificationSummaryCards}
        summary={summary}
      />
      <div className="audit-verification-records">
        <h4 id="audit-source-verification-title">المصادر التشريعية المفحوصة</h4>
        {items.length > 0 ? (
          <div className="audit-source-grid">
            {items.map((source, index) => {
              const item = asRecord(source);
              return <SourceVerificationCard key={item.article_id ?? item.id ?? index} source={source} />;
            })}
          </div>
        ) : (
          <EmptyState title="لا تتوفر سجلات توثيق للمصادر" description="لم تُرجع الخدمة بيانات تحقق فردية للمصادر." icon="shield" />
        )}
      </div>
    </section>
  );
}
