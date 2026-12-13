import BenchmarkDashboard from "../components/dashboard/BenchmarkDashboard";
import { PageHeader } from "../components/common/UI";

export default function EvaluationPage() {
  return (
    <div className="animate-enter evaluation-page" dir="rtl">
      <PageHeader
        eyebrow="الشفافية والقياس"
        title="تقييم أداء النظام"
        description="عرض تفصيلي لمؤشرات مجموعة الاختبار ونتائج استرجاع المراجع القانونية."
      />
      <BenchmarkDashboard />
    </div>
  );
}
