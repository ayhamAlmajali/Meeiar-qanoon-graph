import { Icon } from "../common/UI";
import { asRecord, formatVerificationCount } from "../../utils/legalVerification";

export default function VerificationSummary({ title, subtitle, cards, summary, showHeading = true }) {
  const data = asRecord(summary);
  return (
    <div className="audit-verification-summary">
      {showHeading && (
        <div className="audit-verification-heading">
          <div>
            <h3>{title}</h3>
            {subtitle && <p>{subtitle}</p>}
          </div>
        </div>
      )}
      <div className={`audit-verification-stat-grid ${cards.length === 4 ? "four-cards" : ""}`}>
        {cards.map((card) => (
          <article className={`audit-verification-stat tone-${card.tone}`} key={card.key}>
            <div className="audit-verification-stat-top">
              <span>{card.label}</span>
              <span className="audit-verification-stat-icon"><Icon name={card.icon} size={18} /></span>
            </div>
            <strong>{formatVerificationCount(data[card.key])}</strong>
          </article>
        ))}
      </div>
    </div>
  );
}
