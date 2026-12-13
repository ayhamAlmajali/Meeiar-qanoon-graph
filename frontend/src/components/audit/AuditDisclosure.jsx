import { Icon } from "../common/UI";

export default function AuditDisclosure({
  title,
  description,
  count,
  countLabel = "",
  children,
  className = ""
}) {
  const hasCount = typeof count === "number" && Number.isFinite(count);

  return (
    <details className={`audit-disclosure ${className}`.trim()} dir="rtl">
      <summary className="audit-disclosure-summary">
        <span className="audit-disclosure-copy">
          <span className="audit-disclosure-title">{title}</span>
          {description && <span className="audit-disclosure-description">{description}</span>}
        </span>
        <span className="audit-disclosure-meta">
          {hasCount && (
            <span className="audit-disclosure-count">
              {count.toLocaleString("ar")} {countLabel}
            </span>
          )}
          <Icon name="chevronDown" size={18} />
        </span>
      </summary>
      <div className="audit-disclosure-content">{children}</div>
    </details>
  );
}
