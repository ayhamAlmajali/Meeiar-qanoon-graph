import { useEffect, useMemo, useState } from "react";
import { usePageActions } from "../context/PageActionsContext";
import { api, getErrorMessage, simulateLegislativeImpact } from "../services/api";
import {
  Button,
  EmptyState,
  Icon,
  LoadingState,
  PageHeader,
  Panel,
  RelationBadge,
  StatusBadge,
  legislationTypeLabel
} from "../components/common/UI";

const presets = [
  {
    title: "المادة 5 من قانون العمل الأردني رقم (8) لسنة 1996 وتعديلاته",
    legislation_title: "قانون العمل الأردني رقم (8) لسنة 1996 وتعديلاته",
    article_number: "5",
    node_id: "cur_21e1a002_5_6"
  },
  {
    title: "المادة 75 من قانون العمل الأردني رقم (8) لسنة 1996 وتعديلاته",
    legislation_title: "قانون العمل الأردني رقم (8) لسنة 1996 وتعديلاته",
    article_number: "75",
    node_id: "law_2019_art_75"
  },
  {
    title: "المادة 6 من نظام العمل المرن رقم (44) لسنة 2024",
    legislation_title: "نظام العمل المرن رقم (44) لسنة 2024",
    article_number: "6",
    node_id: "regulation_44_2024_art_6"
  }
];

const severityMeta = {
  CRITICAL_REVIEW: { label: "مراجعة حرجة", filterLabel: "حرجة", className: "severity-critical" },
  HIGH_REVIEW: { label: "مراجعة عالية الأولوية", filterLabel: "عالية الأولوية", className: "severity-high" },
  ADVISORY_REVIEW: { label: "مراجعة استشارية", filterLabel: "استشارية", className: "severity-advisory" }
};

const severityOrder = {
  CRITICAL_REVIEW: 0,
  HIGH_REVIEW: 1,
  ADVISORY_REVIEW: 2
};

function textValue(value) {
  if (typeof value === "string") return value;
  if (value == null) return "";
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  if (Array.isArray(value)) return value.map(textValue).filter(Boolean).join(" — ");
  if (typeof value === "object") {
    return value.text || value.summary || value.description || value.message || value.detail || "";
  }
  return "";
}

function DeonticConflictAlert({ conflict }) {
  if (!conflict || conflict.classification !== "ACTUAL_LEGAL_CONFLICT") return null;
  const details = [
    ["التفصيل", textValue(conflict.reason || conflict.explanation || conflict.description)],
    ["التزام النص المقترح", textValue(conflict.proposed_obligation)],
    ["التزام النص المؤثر", textValue(conflict.existing_obligation)],
    ["المادة المرجعية", textValue(conflict.article_id)]
  ].filter(([, value]) => value);

  return (
    <div className="impact-conflict-alert" role="alert">
      <Icon name="alert" size={20} />
      <div>
        <strong>تعارض قانوني فعلي</strong>
        {details.map(([label, value]) => (
          <p key={label}><b>{label}:</b> {value}</p>
        ))}
      </div>
    </div>
  );
}

function ImpactProvisionCard({ item, onOpen, highlighted }) {
  const meta = severityMeta[item?.severity] || { label: "مراجعة غير مصنفة", className: "severity-advisory" };
  const relations = Array.isArray(item?.relation_types) ? item.relation_types.filter(Boolean) : [];
  const identifier = item?.article_id != null ? String(item.article_id) : "";
  return (
    <article id={item?.article_id ? `impact-${item.article_id}` : undefined} className={`impact-provision-card ${meta.className}${highlighted ? " highlighted" : ""}`}>
      <header className="impact-provision-header">
        <div>
          <span className={`impact-severity-badge ${meta.className}`}>{meta.label}</span>
          <h3>المادة {item?.article_number || "غير محدد"} — {item?.legislation_title || "تشريع غير محدد"}</h3>
        </div>
        <span className="impact-depth-badge">العمق {Number(item?.hop_depth || 0).toLocaleString("ar")}</span>
      </header>

      <div className="impact-provision-meta">
        {item?.legislation_type && <span className="badge badge-neutral">{legislationTypeLabel(item.legislation_type)}</span>}
        <StatusBadge status={item?.status} />
        {relations.map((relation) => <RelationBadge key={relation} relation={relation} />)}
      </div>

      {textValue(item?.excerpt) && <p className="impact-excerpt" lang="ar" dir="rtl">{textValue(item.excerpt)}</p>}
      {textValue(item?.recommended_action_ar) && (
        <div className="impact-recommendation">
          <span>الإجراء المقترح للمراجعة</span>
          <strong>{textValue(item.recommended_action_ar)}</strong>
        </div>
      )}
      <DeonticConflictAlert conflict={item?.deontic_conflict} />
      {identifier && (
        <div className="impact-card-actions">
          <Button type="button" variant="secondary" size="sm" icon="book" onClick={() => onOpen(identifier)}>
            عرض المادة كاملة
          </Button>
        </div>
      )}
    </article>
  );
}

function ImpactPathFlow({ paths, nodes, provisions, onOpen, onSelect }) {
  const pathList = Array.isArray(paths) ? paths : [];
  if (!pathList.length) {
    return <EmptyState title="لا توجد سلاسل أثر مسجلة" description="لم تُرجع الخدمة مسارات انتشار لهذه المحاكاة." icon="timeline" />;
  }

  const labelMap = new Map(nodes.map((node) => [String(node.label || ""), node]));

  const findIdentifier = (label) => {
    if (!label) return "";
    const exact = labelMap.get(String(label));
    if (exact?.id) return String(exact.id);
    const provision = provisions.find((item) =>
      String(item.article_number || "") && String(label).includes(String(item.article_number)) &&
      (!item.legislation_title || String(label).includes(String(item.legislation_title)))
    );
    return provision?.article_id ? String(provision.article_id) : "";
  };

  const byDepth = pathList.reduce((groups, path, index) => {
    const depth = Number(path?.depth || 1);
    if (!groups.has(depth)) groups.set(depth, []);
    groups.get(depth).push({ path, index });
    return groups;
  }, new Map());

  return (
    <div className="impact-path-list">
      {[...byDepth.entries()].sort(([a], [b]) => a - b).map(([depth, entries]) => (
        <section className="impact-depth-group" key={depth}>
          <div className="impact-depth-heading"><span>العمق {depth.toLocaleString("ar")}</span></div>
          <div className="impact-path-grid">
            {entries.map(({ path, index }) => {
              const sourceId = findIdentifier(path?.from);
              const targetId = findIdentifier(path?.to);
              return (
                <article className="impact-path-card" key={`${depth}-${index}`}>
                  <button type="button" className="impact-path-node" onClick={() => sourceId && onOpen(sourceId)}>
                    <span>المصدر</span>
                    <strong>{textValue(path?.from) || "مادة المصدر"}</strong>
                  </button>
                  <div className="impact-path-edge">
                    <span className="impact-arrow">←</span>
                    <RelationBadge relation={path?.relation_type} />
                    {textValue(path?.note) && <small>{textValue(path.note)}</small>}
                  </div>
                  <button
                    type="button"
                    className="impact-path-node"
                    onClick={() => {
                      onSelect(targetId);
                      if (targetId) onOpen(targetId);
                    }}
                  >
                    <span>المادة المتأثرة</span>
                    <strong>{textValue(path?.to) || "مادة متأثرة"}</strong>
                  </button>
                </article>
              );
            })}
          </div>
        </section>
      ))}
    </div>
  );
}

export default function ImpactPage() {
  const { openArticle } = usePageActions();
  const [legislationTitle, setLegislationTitle] = useState("");
  const [articleNumber, setArticleNumber] = useState("");
  const [selectedNodeId, setSelectedNodeId] = useState("");
  const [maxDepth, setMaxDepth] = useState("3");
  const [amendmentText, setAmendmentText] = useState("");
  const [result, setResult] = useState(null);
  const [activeFilter, setActiveFilter] = useState("ALL");
  const [selectedProvision, setSelectedProvision] = useState("");
  const [validationError, setValidationError] = useState("");
  const [state, setState] = useState({ loading: false, error: "" });
  const [optionsState, setOptionsState] = useState({ loading: true, nodes: [] });

  useEffect(() => {
    const controller = new AbortController();
    api.graph({ signal: controller.signal, limit: 180 })
      .then((data) => setOptionsState({ loading: false, nodes: Array.isArray(data?.nodes) ? data.nodes : [] }))
      .catch(() => setOptionsState({ loading: false, nodes: [] }));
    return () => controller.abort();
  }, []);

  const legislationOptions = useMemo(() =>
    [...new Set(optionsState.nodes.map((node) => node.legislation_title).filter(Boolean))]
      .sort((a, b) => a.localeCompare(b, "ar")),
  [optionsState.nodes]);

  const applyPreset = (preset) => {
    setLegislationTitle(preset.legislation_title);
    setArticleNumber(preset.article_number);
    setSelectedNodeId(preset.node_id || "");
    setValidationError("");
  };

  const submit = async (event) => {
    event?.preventDefault();
    const title = legislationTitle.trim();
    const number = articleNumber.trim();
    if (!title || !number) {
      setValidationError(!title ? "يرجى اختيار التشريع أو إدخال عنوانه." : "يرجى إدخال رقم المادة.");
      return;
    }
    if (state.loading) return;

    setValidationError("");
    setState({ loading: true, error: "" });
    setResult(null);
    setActiveFilter("ALL");
    setSelectedProvision("");
    try {
      const response = await simulateLegislativeImpact({
        node_id: selectedNodeId || null,
        article_number: number,
        legislation_title: title,
        proposed_amendment_text: amendmentText.trim(),
        max_depth: Number(maxDepth)
      });
      setResult(response);
      setState({ loading: false, error: "" });
    } catch (error) {
      setState({ loading: false, error: getErrorMessage(error) });
    }
  };

  const provisions = Array.isArray(result?.impacted_provisions) ? result.impacted_provisions : [];
  const sortedProvisions = provisions
    .map((item, index) => ({ item, index }))
    .sort((a, b) => {
      const severityDiff = (severityOrder[a.item?.severity] ?? 9) - (severityOrder[b.item?.severity] ?? 9);
      return severityDiff || a.index - b.index;
    })
    .map(({ item }) => item);

  const counts = {
    ALL: sortedProvisions.length,
    CRITICAL_REVIEW: sortedProvisions.filter((item) => item?.severity === "CRITICAL_REVIEW").length,
    HIGH_REVIEW: sortedProvisions.filter((item) => item?.severity === "HIGH_REVIEW").length,
    ADVISORY_REVIEW: sortedProvisions.filter((item) => item?.severity === "ADVISORY_REVIEW").length
  };
  const filteredProvisions = activeFilter === "ALL"
    ? sortedProvisions
    : sortedProvisions.filter((item) => item?.severity === activeFilter);

  const target = result?.target_article && typeof result.target_article === "object" ? result.target_article : null;
  const metrics = result?.metrics && typeof result.metrics === "object" ? result.metrics : {};
  const impactPaths = Array.isArray(result?.impact_paths) ? result.impact_paths : [];

  return (
    <div className="animate-enter">
      <PageHeader
        eyebrow="محاكاة التأثر التشريعي"
        title="محاكي الأثر التشريعي — ماذا يحدث لو؟"
        description="Legislative Impact Analysis | What Happens If?"
        actions={<span className="impact-workspace-state"><span /> محاكاة على بيانات الرسم البياني</span>}
      />

      <Panel className="impact-intro-panel">
        <div className="workspace-intro">
          <span className="workspace-icon"><Icon name="scale" size={23} /></span>
          <div>
            <h2>اكتشف سلسلة الأثر قبل اعتماد التعديل</h2>
            <p>
              يحاكي هذا العمل كيف يؤثر تغيير مادة تشريعية محددة على المواد والأنظمة والتعليمات المرتبطة بها،
              ويبرز الاعتماديات الواصلة والصاعدة، والتعارضات المحتملة، والمواد التي تحتاج إلى مراجعة قانونية.
            </p>
          </div>
        </div>

        <div className="impact-presets" aria-label="محاكاة سريعة">
          <span>بدء سريع:</span>
          {presets.map((preset) => (
            <button type="button" key={preset.title} className="impact-preset-chip" onClick={() => applyPreset(preset)}>
              {preset.title}
            </button>
          ))}
        </div>

        <form className="impact-form" onSubmit={submit}>
          <label className="impact-field">
            <span>التشريع المستهدف</span>
            <input
              list="impact-legislation-options"
              value={legislationTitle}
              onChange={(event) => {
                setLegislationTitle(event.target.value);
                setSelectedNodeId("");
              }}
              placeholder="اختر تشريعاً أو اكتب عنوانه بدقة"
              disabled={state.loading}
              aria-invalid={validationError && !legislationTitle.trim()}
            />
            <datalist id="impact-legislation-options">
              {legislationOptions.map((title) => <option key={title} value={title} />)}
            </datalist>
            <small>يُرسل العنوان كما أدخلته إلى خدمة المحاكاة.</small>
          </label>

          <label className="impact-field">
            <span>رقم المادة</span>
            <input
              type="text"
              value={articleNumber}
              onChange={(event) => {
                setArticleNumber(event.target.value);
                setSelectedNodeId("");
              }}
              placeholder="مثال: 5"
              disabled={state.loading}
              aria-invalid={validationError && !articleNumber.trim()}
            />
          </label>

          <label className="impact-field">
            <span>عمق الأثر</span>
            <select value={maxDepth} onChange={(event) => setMaxDepth(event.target.value)} disabled={state.loading}>
              <option value="1">مستوى واحد — 1</option>
              <option value="2">مستويان — 2</option>
              <option value="3">ثلاثة مستويات — 3</option>
            </select>
            <small>زيادة العمق تتيح استكشاف تبعيات تشريعية أبعد.</small>
          </label>

          <label className="impact-field impact-field-wide">
            <span>نص التعديل المقترح (اختياري)</span>
            <textarea
              value={amendmentText}
              onChange={(event) => setAmendmentText(event.target.value)}
              placeholder="أدخل صياغة التعديل المقترح بالعربية لإجراء تحليل تعارضات إضافي..."
              rows={5}
              disabled={state.loading}
            />
            <small>يتيح النص المقترح للخدمة فحص التعارضات الديونتية مع المواد المتأثرة.</small>
          </label>

          {validationError && (
            <div className="impact-validation-error" role="alert"><Icon name="alert" size={17} />{validationError}</div>
          )}

          <div className="impact-submit-row">
            <Button type="submit" icon="sparkle" disabled={state.loading}>
              {state.loading ? "جارٍ تنفيذ المحاكاة..." : "بدء محاكاة الأثر التشريعي"}
            </Button>
          </div>
        </form>
      </Panel>

      {state.loading && (
        <Panel className="impact-loading-panel">
          <LoadingState label="جارٍ تتبع العلاقات التشريعية وتحليل الأثر..." />
        </Panel>
      )}
      {state.error && (
        <Panel className="impact-error-panel">
          <div className="inline-error" role="alert"><Icon name="alert" size={18} /><span>{state.error}</span></div>
        </Panel>
      )}

      {result && (
        <div className="impact-results" aria-live="polite">
          {target && (
            <section className="impact-target-grid">
              <article className="impact-target-card">
                <div className="impact-target-heading">
                  <span className="eyebrow">المادة محل المحاكاة</span>
                  <h2>المادة {target.article_number || "غير محدد"} — {target.legislation_title || "تشريع غير محدد"}</h2>
                </div>
                <div className="impact-provision-meta">
                  {target.legislation_type && <span className="badge badge-neutral">{legislationTypeLabel(target.legislation_type)}</span>}
                  <StatusBadge status={target.status} />
                </div>
                <div className="impact-current-text" lang="ar" dir="rtl">
                  <span>النص الحالي للمادة</span>
                  <p>{textValue(target.text) || "لا يتوفر نص للمادة في استجابة الخدمة."}</p>
                </div>
              </article>
              {textValue(result.proposed_amendment_text) && (
                <article className="impact-amendment-card">
                  <span className="eyebrow">صياغة مقترحة للمراجعة</span>
                  <h3>نص التعديل المقترح</h3>
                  <p lang="ar" dir="rtl">{textValue(result.proposed_amendment_text)}</p>
                </article>
              )}
            </section>
          )}

          {textValue(result.summary_ar) && (
            <section className="impact-summary-banner" role="status">
              <Icon name="sparkle" size={22} />
              <div><span>ملخص تنفيذي</span><p>{textValue(result.summary_ar)}</p></div>
            </section>
          )}

          <section className="impact-metrics-grid" aria-label="مؤشرات الأثر">
            <article className="impact-kpi impact-kpi-total"><span>إجمالي المواد المتأثرة</span><strong>{Number(metrics.total_impacted || 0).toLocaleString("ar")}</strong></article>
            <article className="impact-kpi impact-kpi-critical"><span>مراجعة إلزامية حرجة</span><strong>{Number(metrics.critical_review || 0).toLocaleString("ar")}</strong></article>
            <article className="impact-kpi impact-kpi-high"><span>مراجعة صياغية عالية</span><strong>{Number(metrics.high_review || 0).toLocaleString("ar")}</strong></article>
            <article className="impact-kpi impact-kpi-advisory"><span>مراجعة استشارية</span><strong>{Number(metrics.advisory_review || 0).toLocaleString("ar")}</strong></article>
          </section>

          <Panel className="impact-provisions-panel">
            <div className="section-heading impact-section-heading">
              <div><p className="eyebrow">نتائج حسب خطورة الأثر</p><h2>المواد والأدوات المتأثرة</h2></div>
              {metrics.max_depth != null && <span className="count-pill">عمق المحاكاة {Number(metrics.max_depth).toLocaleString("ar")}</span>}
            </div>
            <div className="impact-filter-tabs" role="tablist" aria-label="تصفية المواد حسب خطورة الأثر">
              {[
                ["ALL", "الكل"],
                ["CRITICAL_REVIEW", "حرجة"],
                ["HIGH_REVIEW", "عالية الأولوية"],
                ["ADVISORY_REVIEW", "استشارية"]
              ].map(([value, label]) => (
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeFilter === value}
                  className={activeFilter === value ? "active" : ""}
                  key={value}
                  onClick={() => setActiveFilter(value)}
                >
                  {label}<span>{Number(counts[value] || 0).toLocaleString("ar")}</span>
                </button>
              ))}
            </div>

            {filteredProvisions.length ? (
              <div className="impact-provision-grid">
                {filteredProvisions.map((item, index) => (
                  <ImpactProvisionCard
                    key={item?.article_id || `${item?.legislation_title}-${item?.article_number}-${index}`}
                    item={item}
                    highlighted={selectedProvision && String(item?.article_id) === String(selectedProvision)}
                    onOpen={openArticle}
                  />
                ))}
              </div>
            ) : (
              <EmptyState
                title="لا توجد مواد في هذه الفئة"
                description={sortedProvisions.length ? "اختر فئة أخرى للاطلاع على باقي المواد المتأثرة." : "لم تُرجع المحاكاة مواد متأثرة."}
                icon="search"
              />
            )}
          </Panel>

          <Panel className="impact-path-panel">
            <div className="section-heading impact-section-heading">
              <div><p className="eyebrow">سلسلة الانتقال التشريعي</p><h2>خريطة انتشار الأثر</h2></div>
              <span className="count-pill">{impactPaths.length.toLocaleString("ar")} مسار</span>
            </div>
            <ImpactPathFlow
              paths={impactPaths}
              nodes={optionsState.nodes}
              provisions={sortedProvisions}
              onOpen={openArticle}
              onSelect={setSelectedProvision}
            />
          </Panel>
        </div>
      )}
    </div>
  );
}
