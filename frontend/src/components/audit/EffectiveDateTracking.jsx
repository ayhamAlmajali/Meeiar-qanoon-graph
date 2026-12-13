import { EmptyState } from "../common/UI";
import {
  asArray,
  asRecord,
  availableText,
  effectiveDateSummaryCards,
} from "../../utils/legalVerification";
import VerificationSummary from "./VerificationSummary";
import { LegalValidityIndicator } from "../common/LegalVerificationBadges";

function ValidityCard({ article }) {
  const item = asRecord(article);
  const title = availableText(item.legislation_title) || "تشريع غير محدد";
  const articleNumber = availableText(item.article_number);

  return (
    <article className="audit-validity-card">
      <header className="audit-validity-card-heading">
        <div className="min-w-0">
          <h4>{articleNumber ? `المادة ${articleNumber} — ${title}` : title}</h4>
        </div>
      </header>
      <LegalValidityIndicator validity={item} showUnavailable />
    </article>
  );
}

export default function EffectiveDateTracking({ summary, tracking }) {
  const items = asArray(tracking);
  const summaryData = asRecord(summary);
  const amendedCount = items.filter((article) =>
    asRecord(article).validity_state === "AMENDED_IN_FORCE"
  ).length;
  const summaryWithAmended = {
    ...summaryData,
    amended_in_force: summaryData.amended_in_force ?? amendedCount
  };
  return (
    <section className="audit-verification-section" aria-labelledby="audit-validity-title" dir="rtl">
      <VerificationSummary
        title="تاريخ النفاذ وحالة السريان"
        subtitle="حالة السريان والتواريخ كما وردت من خدمة التدقيق، دون إعادة احتسابها في الواجهة."
        cards={effectiveDateSummaryCards}
        summary={summaryWithAmended}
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
