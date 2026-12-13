import { useEffect, useState } from "react";
import { Button, EmptyState, Icon, Panel } from "../common/UI";
import { asRecord } from "../../utils/legalVerification";

function formattedCount(value) {
  return Number.isInteger(value) && value >= 0 ? value.toLocaleString("en-US") : "غير متوفر";
}

function formattedRate(value) {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 1
    ? `${(value * 100).toLocaleString("en-US", { maximumFractionDigits: 1 })}%`
    : "غير متوفر";
}

function MetricCard({ label, value, note, tone = "default" }) {
  return (
    <article className={`benchmark-metric-card benchmark-metric-${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{note}</small>
    </article>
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
  const hasMetrics = Number.isInteger(report.total_cases) &&
    typeof report.conflict_detection_accuracy === "number";

  return (
    <Panel className="dashboard-section benchmark-dashboard" aria-labelledby="benchmark-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">قياس أداء التحليل</p>
          <h2 id="benchmark-title">مؤشرات مجموعة الاختبار</h2>
          <p className="benchmark-intro-note">
            تعكس هذه المؤشرات نتائج تقرير القياس المحفوظ ضمن المشروع، ولا تمثل نتائج تشغيل مباشر أو أداءً لحظياً على بيئة الإنتاج.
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
      ) : !hasMetrics ? (
        <EmptyState title="تقرير القياس غير مكتمل" description="لم يتضمن التقرير حقول القياس الأساسية المطلوبة لعرض المؤشرات." icon="info" />
      ) : (
        <>
          <div className="benchmark-metrics-grid">
            <MetricCard label="حالات الاختبار" value={formattedCount(report.total_cases)} note="إجمالي الحالات في التقرير" />
            <MetricCard label="دقة اكتشاف التعارض" value={formattedRate(report.conflict_detection_accuracy)} note="كما سجلها التقرير" tone="teal" />
            <MetricCard label="دقة التصنيف الأعلى" value={formattedRate(report.top_classification_accuracy)} note="كما سجلها التقرير" tone="gold" />
            <MetricCard label="دقة المرجع القانوني" value={formattedRate(report.source_reference_accuracy)} note="مطابقة المرجع المسجل" tone="navy" />
          </div>

          <section className="benchmark-matrix" aria-labelledby="benchmark-matrix-title">
            <div className="benchmark-subsection-heading">
              <h3 id="benchmark-matrix-title">مصفوفة الالتباس (Confusion Matrix)</h3>
              <span>توزيع النتائج المسجّلة</span>
            </div>
            <div className="benchmark-outcomes" aria-label="نتائج تصنيف حالات الاختبار">
              {[
                ["إيجابيات صحيحة (TP)", report.tp, "success"],
                ["إيجابيات خاطئة (FP)", report.fp, "danger"],
                ["سلبيات صحيحة (TN)", report.tn, "info"],
                ["سلبيات خاطئة (FN)", report.fn, "warning"]
              ].map(([label, value, tone]) => (
                <div className={`benchmark-outcome benchmark-outcome-${tone}`} key={label}>
                  <span>{label}</span><strong><bdi dir="ltr">{formattedCount(value)}</bdi></strong>
                </div>
              ))}
            </div>
          </section>

          <div className="benchmark-splits">
            <h3>مقارنة مجموعات القياس</h3>
            <div className="benchmark-table-wrap">
              <table>
                <thead>
                  <tr><th scope="col">المجموعة</th><th scope="col">الحالات</th><th scope="col">اكتشاف التعارض</th><th scope="col">مطابقة المرجع</th></tr>
                </thead>
                <tbody>
                  <tr>
                    <th scope="row">التطوير</th>
                    <td><bdi dir="ltr">{formattedCount(development.total_cases)}</bdi></td>
                    <td><bdi dir="ltr">{formattedRate(development.conflict_detection_accuracy)}</bdi></td>
                    <td><bdi dir="ltr">{formattedRate(development.source_reference_accuracy)}</bdi></td>
                  </tr>
                  <tr className="benchmark-held-out">
                    <th scope="row">الاختبار المحجوز</th>
                    <td><bdi dir="ltr">{formattedCount(heldOut.total_cases)}</bdi></td>
                    <td><bdi dir="ltr">{formattedRate(heldOut.conflict_detection_accuracy)}</bdi></td>
                    <td><bdi dir="ltr">{formattedRate(heldOut.source_reference_accuracy)}</bdi></td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div className="benchmark-review-card" role="note">
            <Icon name="shield" size={19} />
            <p>
              <strong>الحالات التي راجعها خبراء:</strong>{" "}
              <bdi dir="ltr">{formattedCount(report.expert_reviewed_cases)} من {formattedCount(report.total_cases)}</bdi>
            </p>
          </div>
          <div className="benchmark-caveat" role="note">
            <Icon name="info" size={17} />
            <p>
              نمط التقييم: {report.evaluation_mode === "deterministic" ? "حتمي" : "كما ورد في التقرير"}.
              {" "}هذه نتائج مجموعة اختبار وليست اعتماداً قانونياً أو مراجعة خبراء؛ يلزم تحديث التقرير وإعادة بناء الواجهة لنشر قياس أحدث.
            </p>
          </div>
        </>
      )}
    </Panel>
  );
}
