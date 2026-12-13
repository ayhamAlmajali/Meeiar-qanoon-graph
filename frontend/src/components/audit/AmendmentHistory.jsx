import { EmptyState, Icon, RelationBadge } from "../common/UI";
import {
  amendmentSummaryCards,
  asArray,
  asRecord,
  availableText,
  formatVerificationCount
} from "../../utils/legalVerification";
import AuditDisclosure from "./AuditDisclosure";
import VerificationSummary from "./VerificationSummary";
import { getRelationConfig } from "../../config/relations";

const INITIAL_VISIBLE_EVENTS = 3;
const INITIAL_VISIBLE_HISTORIES = 4;

function eventDate(event) {
  return availableText(event.date) || availableText(event.effective_date) ||
    availableText(event.timestamp) || availableText(event.created_at);
}

function AmendmentEvent({ event: rawEvent }) {
  const event = asRecord(rawEvent);
  const relationType = availableText(event.relation_type) || availableText(event.type);
  const relation = getRelationConfig(relationType);
  const targetArticle = asRecord(event.target_article);
  const targetTitle = availableText(targetArticle.legislation_title);
  const targetNumber = availableText(targetArticle.article_number);
  const targetRef = availableText(event.target_ref);
  const targetLabel = targetTitle
    ? `${targetNumber ? `المادة ${targetNumber} — ` : ""}${targetTitle}`
    : "المرجع التشريعي غير محدد";
  const note = availableText(event.note) || availableText(event.description);
  const date = eventDate(event);

  return (
    <article className="amendment-event">
      <span className={`amendment-timeline-marker ${relation.className}`} aria-hidden="true">
        <Icon name={relationType ? "history" : "info"} size={14} />
      </span>
      <div className="amendment-event-content">
        <div className="amendment-event-heading">
          <RelationBadge relation={relationType} />
          {date && <time className="amendment-event-date" dir="ltr">{date}</time>}
        </div>
        <p className="amendment-event-target">{targetLabel}</p>
        {!targetTitle && targetRef && (
          <p className="amendment-event-reference"><strong>معرّف المرجع:</strong> {targetRef}</p>
        )}
        {note && <p className="amendment-event-note">{note}</p>}
      </div>
    </article>
  );
}

function ArticleAmendmentHistory({ history }) {
  const item = asRecord(history);
  const events = asArray(item.events);
  const title = availableText(item.legislation_title) || "تشريع غير محدد";
  const articleNumber = availableText(item.article_number);
  const versionLabel = availableText(item.version_label) || "النسخة غير محددة";
  const hasManyEvents = events.length > INITIAL_VISIBLE_EVENTS;
  const primaryEvents = hasManyEvents ? events.slice(0, INITIAL_VISIBLE_EVENTS) : events;
  const remainingEvents = hasManyEvents ? events.slice(INITIAL_VISIBLE_EVENTS) : [];
  const eventCount = formatVerificationCount(item.amendment_count);
  const totalRelations = item.total_relations == null ? "" : formatVerificationCount(item.total_relations);

  return (
    <article className="amendment-history-card">
      <header className="amendment-history-header">
        <div className="min-w-0">
          <span className="amendment-version-label">{versionLabel}</span>
          <h4>{articleNumber ? `المادة ${articleNumber} — ${title}` : title}</h4>
        </div>
        <div className="amendment-history-counts">
          <span><strong>عدد التعديلات والإلغاءات</strong>{eventCount}</span>
          {totalRelations && <span><strong>إجمالي العلاقات</strong>{totalRelations}</span>}
        </div>
      </header>
      {availableText(item.summary_ar) && <p className="amendment-history-summary">{item.summary_ar}</p>}
      {events.length > 0 ? (
        <div className="amendment-timeline">
          {primaryEvents.map((event, eventIndex) => (
            <AmendmentEvent
              key={event?.id ?? `${event?.relation_type || event?.type || "event"}-${event?.target_ref || ""}-${eventIndex}`}
              event={event}
            />
          ))}
          {remainingEvents.length > 0 && (
            <details className="amendment-history-more">
              <summary>عرض بقية العلاقات ({formatVerificationCount(remainingEvents.length)})</summary>
              <div className="amendment-timeline amendment-timeline-expanded">
                {remainingEvents.map((event, eventIndex) => (
                  <AmendmentEvent
                    key={event?.id ?? `${event?.relation_type || event?.type || "event"}-${event?.target_ref || ""}-${eventIndex + INITIAL_VISIBLE_EVENTS}`}
                    event={event}
                  />
                ))}
              </div>
            </details>
          )}
        </div>
      ) : (
        <p className="audit-unavailable-copy">لا توجد أحداث تعديل أو إحالة مسجلة لهذه المادة.</p>
      )}
    </article>
  );
}

export default function AmendmentHistory({ summary, histories }) {
  const items = asArray(histories);
  const hasManyHistories = items.length > INITIAL_VISIBLE_HISTORIES;
  const primaryHistories = hasManyHistories ? items.slice(0, INITIAL_VISIBLE_HISTORIES) : items;
  const remainingHistories = hasManyHistories ? items.slice(INITIAL_VISIBLE_HISTORIES) : [];
  return (
    <AuditDisclosure
      title="التعديلات والعلاقات التشريعية"
      description="تسلسل التعديل والإلغاء والإحالة كما ورد من الخدمة."
      count={items.length}
      countLabel="سجل"
    >
      <section className="audit-verification-section" aria-labelledby="amendment-history-title">
        <VerificationSummary
          title="سجل نسخ التعديلات التشريعية"
          cards={amendmentSummaryCards}
          summary={summary}
          showHeading={false}
        />
        <div className="audit-verification-records">
          <h4 id="amendment-history-title">تطور المواد والعلاقات التشريعية</h4>
          {items.length > 0 ? (
            <div className="amendment-history-list">
              {primaryHistories.map((history, index) => {
                const item = asRecord(history);
                return <ArticleAmendmentHistory key={item.article_id ?? index} history={history} />;
              })}
              {remainingHistories.length > 0 && (
                <details className="amendment-history-records-more">
                  <summary>عرض بقية سجلات المواد ({formatVerificationCount(remainingHistories.length)})</summary>
                  <div className="amendment-history-list">
                    {remainingHistories.map((history, index) => {
                      const item = asRecord(history);
                      return (
                        <ArticleAmendmentHistory
                          key={item.article_id ?? index + INITIAL_VISIBLE_HISTORIES}
                          history={history}
                        />
                      );
                    })}
                  </div>
                </details>
              )}
            </div>
          ) : (
            <EmptyState title="لا يتوفر سجل تعديلات" description="لم تُرجع الخدمة سجلات تاريخ تشريعي لهذه المواد." icon="history" />
          )}
        </div>
      </section>
    </AuditDisclosure>
  );
}
