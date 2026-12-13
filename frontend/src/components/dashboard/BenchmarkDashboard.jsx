import { useEffect, useState } from "react";
import { Button, EmptyState, Icon, Panel } from "../common/UI";
import { asRecord } from "../../utils/legalVerification";

function formattedCount(value) {
  return Number.isInteger(value) && value >= 0 ? value.toLocaleString("en-US") : "غير متوفر";
}

function formattedRate(value) {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 1
    ? `${(value * 100).toLocaleString("en-US", { maximumFractionDigits: 2 })}%`
    : "غير متوفر";
}

function MetricCard({ label, value, note, tone = "default" }) {
  return (
    <article className={`benchmark-metric-card benchmark-metric-${tone}`}>
      <span>{label}</span>
      <strong><bdi dir="ltr">{value}</bdi></strong>
      {note && <small>{note}</small>}
    </article>
  );
}

function evaluationStatus(report) {
  if (report.expert_validated === true) return "تم التحقق من التقرير بواسطة خبراء قانونيين";
  if (report.validation_status === "UNVALIDATED_INTERNAL_BENCHMARK" || report.expert_validated === false) {
    return "تقييم داخلي أولي، غير معتمد من الخبراء";
  }
  return "حالة التحقق غير متوفرة في التقرير";
}

function ConfusionCell({ code, label, value, explanation, correct }) {
  return (
    <td className={`benchmark-matrix-cell ${correct ? "benchmark-matrix-correct" : "benchmark-matrix-error"}`}>
      <div className="benchmark-matrix-cell-content" title={explanation}>
        <span className="benchmark-matrix-cell-label"><bdi dir="ltr">{code}</bdi> · {label}</span>
        <strong><bdi dir="ltr">{formattedCount(value)}</bdi></strong>
        <small>{explanation}</small>
      </div>
    </td>
  );
}

export default function BenchmarkDashboard() {
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [state, setState] = useState({ loading: true, report: null, error: "" });

  useEffect(() => {
    let active = true;
    setState({ loading: true, report: null, error: "" });
    import("../../../../backend/benchmark_report.json")
      .then((module) => {
        if (active) setState({ loading: false, report: asRecord(module.default), error: "" });
      })
      .catch((error) => {
        if (active) {
          setState({
            loading: false,
            report: null,
            error: error instanceof Error ? error.message : "تعذّر تحميل تقرير القياس."
          });
        }
      });
    return () => { active = false; };
  }, [loadAttempt]);

  const report = asRecord(state.report);
  const splits = asRecord(report.splits);
  const development = asRecord(splits.dev);
  const heldOut = asRecord(splits.held_out);
  const hasReport = Number.isInteger(report.total_cases) && report.total_cases >= 0;
  const expertUnvalidated = report.expert_validated === false ||
    report.validation_status === "UNVALIDATED_INTERNAL_BENCHMARK";
  const classificationMetrics = [
    ["الدقة الإيجابية (Precision)", report.precision, "navy"],
    ["الاستدعاء (Recall)", report.recall, "teal"],
    ["درجة F1", report.f1_score, "gold"],
    ["دقة التصنيف الأعلى", report.top_classification_accuracy, "default"],
    ["دقة اكتشاف التعارض", report.conflict_detection_accuracy, "teal"]
  ];
  const referenceMetrics = [
    ["مطابقة المرجع — إجمالي التقرير", report.source_reference_accuracy, "إجمالي الحالات"],
    ["مطابقة المرجع — التطوير", development.source_reference_accuracy, `${formattedCount(development.total_cases)} حالة`],
    ["مطابقة المرجع — الاختبار المحجوز", heldOut.source_reference_accuracy, `${formattedCount(heldOut.total_cases)} حالة`]
  ];
  const legalNotice = report.expert_validated === true
    ? "هذه النتائج ناتجة عن تقييم لمجموعة اختبار محددة. وهي مؤشرات تقنية لأداء النظام وليست ضماناً لصحة التحليل القانوني."
    : expertUnvalidated
      ? "هذه النتائج ناتجة عن تقييم داخلي أولي لمجموعة اختبار محددة، ولم تخضع بعد لمراجعة أو اعتماد خبراء قانونيين. وهي مؤشرات تقنية لأداء النظام وليست ضماناً لصحة التحليل القانوني."
      : "لم يتضمن التقرير ما يثبت مراجعة النتائج من خبراء قانونيين. وهي مؤشرات تقنية لأداء النظام وليست ضماناً لصحة التحليل القانوني.";

  return (
    <Panel className="dashboard-section benchmark-dashboard" aria-labelledby="benchmark-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">قياس أداء التحليل</p>
          <h2 id="benchmark-title">نتائج مجموعة الاختبار</h2>
          <p className="benchmark-intro-note">
            القيم أدناه مأخوذة كما وردت في تقرير القياس، ولا تمثل أداءً لحظياً أو تحققاً قانونياً مستقلاً.
          </p>
        </div>
      </div>

      {state.loading ? (
        <div className="benchmark-state" role="status">جارٍ تحميل تقرير القياس…</div>
      ) : state.error ? (
        <div className="benchmark-error" role="alert">
          <Icon name="alert" size={18} />
          <span>{state.error}</span>
          <Button type="button" variant="secondary" onClick={() => setLoadAttempt((attempt) => attempt + 1)}>
            إعادة المحاولة
          </Button>
        </div>
      ) : !hasReport ? (
        <EmptyState title="تقرير القياس غير مكتمل" description="تعذّر العثور على إجمالي حالات الاختبار في التقرير." icon="info" />
      ) : (
        <>
          <section className="benchmark-evaluation-status" aria-label="حالة التقييم">
            <div className="benchmark-evaluation-facts">
              <article>
                <span>حالات الاختبار</span>
                <strong><bdi dir="ltr">{formattedCount(report.total_cases)}</bdi></strong>
              </article>
              <article>
                <span>حالات راجعها خبراء</span>
                <strong><bdi dir="ltr">{formattedCount(report.expert_reviewed_cases)}</bdi></strong>
              </article>
              <article>
                <span>نمط التقييم</span>
                <strong>{report.evaluation_mode === "deterministic" ? "حتمي" : "كما ورد في التقرير"}</strong>
              </article>
            </div>
            <div className={`benchmark-validation-status ${report.expert_validated === true ? "is-validated" : expertUnvalidated ? "is-unvalidated" : "is-unknown"}`} role="status">
              <Icon name={report.expert_validated === true ? "shield" : "info"} size={19} />
              <div>
                <strong>{evaluationStatus(report)}</strong>
                <span>
                  حالة الاعتماد: {report.expert_validated === true ? "معتمد من الخبراء" : expertUnvalidated ? "غير معتمد من الخبراء" : "غير متوفرة"}
                </span>
              </div>
            </div>
          </section>

          <section className="benchmark-metric-section" aria-labelledby="benchmark-classification-title">
            <div className="benchmark-subsection-heading">
              <h3 id="benchmark-classification-title">أداء التصنيف</h3>
              <span>المؤشرات كما سجلها التقرير</span>
            </div>
            <div className="benchmark-metrics-grid">
              {classificationMetrics.map(([label, value, tone]) => (
                <MetricCard key={label} label={label} value={formattedRate(value)} tone={tone} />
              ))}
            </div>
          </section>

          <section className="benchmark-metric-section" aria-labelledby="benchmark-references-title">
            <div className="benchmark-subsection-heading">
              <h3 id="benchmark-references-title">دقة استرجاع المراجع القانونية</h3>
              <span>تطابق المرجع المسجل في كل مجموعة</span>
            </div>
            <div className="benchmark-metrics-grid benchmark-reference-grid">
              {referenceMetrics.map(([label, value, note]) => (
                <MetricCard key={label} label={label} value={formattedRate(value)} note={note} tone="navy" />
              ))}
            </div>
          </section>

          <section className="benchmark-matrix" aria-labelledby="benchmark-matrix-title">
            <div className="benchmark-subsection-heading">
              <div>
                <h3 id="benchmark-matrix-title">مصفوفة الالتباس</h3>
                <span>الصفوف للفئة الفعلية، والأعمدة للفئة المتوقعة</span>
              </div>
            </div>
            <div className="benchmark-matrix-wrap">
              <table className="benchmark-matrix-table">
                <thead>
                  <tr>
                    <th scope="col">الفعلية ↓<br />المتوقعة →</th>
                    <th scope="col">تعارض</th>
                    <th scope="col">لا تعارض</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <th scope="row">تعارض</th>
                    <ConfusionCell code="TP" label="إيجابي صحيح" value={report.tp} correct explanation="الحالة تتضمن تعارضاً، وصُنّفت على أنها تعارض." />
                    <ConfusionCell code="FN" label="سلبي خاطئ" value={report.fn} explanation="الحالة تتضمن تعارضاً، لكن لم يُكتشف." />
                  </tr>
                  <tr>
                    <th scope="row">لا تعارض</th>
                    <ConfusionCell code="FP" label="إيجابي خاطئ" value={report.fp} explanation="الحالة لا تتضمن تعارضاً، لكن صُنّفت على أنها تعارض." />
                    <ConfusionCell code="TN" label="سلبي صحيح" value={report.tn} correct explanation="الحالة لا تتضمن تعارضاً، وصُنّفت على أنها لا تعارض." />
                  </tr>
                </tbody>
              </table>
            </div>
          </section>

          <div className="benchmark-caveat" role="note">
            <Icon name="info" size={18} />
            <div>
              <p>{legalNotice}</p>
              <p>ارتفاع مؤشرات التصنيف لا يعني بالضرورة دقة الإحالات القانونية أو أن الاستنتاجات خضعت للتحقق القانوني.</p>
            </div>
          </div>
        </>
      )}
    </Panel>
  );
}
