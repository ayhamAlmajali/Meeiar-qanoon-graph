import { EmptyState } from "../common/UI";
import {
  asArray,
  asRecord,
  availableText,
  sourceVerificationSummaryCards
} from "../../utils/legalVerification";
import VerificationSummary from "./VerificationSummary";
import { SourceVerificationBadge } from "../common/LegalVerificationBadges";

function SourceVerificationCard({ source }) {
  const item = asRecord(source);
  const title = availableText(item.legislation_title) || "تشريع غير محدد";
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
      </div>
      <SourceVerificationBadge verification={item} showUnavailable />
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
