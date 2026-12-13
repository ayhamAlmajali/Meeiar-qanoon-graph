import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import cytoscape from "cytoscape";
import { api, getErrorMessage } from "../services/api";
import { getRelationConfig, getRelationMetadata, relationLabel } from "../config/relations";
import { usePageActions } from "../context/PageActionsContext";
import { getGraphVisibility, statusKey } from "../utils/graphVisibility";
import { LegalValidityIndicator, SourceVerificationBadge } from "../components/common/LegalVerificationBadges";
import {
  Button,
  EmptyState,
  ErrorState,
  Icon,
  legislationTypeLabel,
  LoadingState,
  OfficialSource,
  PageHeader,
  Panel,
  RelationBadge,
  RelationshipDefinitionBanner,
  SimilarityBadge,
  StatusBadge
} from "../components/common/UI";

const GRAPH_LAYOUT = Object.freeze({
  name: "cose",
  animate: false,
  animationDuration: 450,
  padding: 52,
  nodeRepulsion: 9000,
  nodeOverlap: 36,
  idealEdgeLength: 150,
  edgeElasticity: 100,
  componentSpacing: 120,
  gravity: 0.25,
  numIter: 900
});

const CONFLICT_RELATIONS = new Set([
  "repeals",
  "amends",
  "overlaps_with"
]);
const CONFLICT_RELATION_LIST = [
  "repeals",
  "incoming_repeals",
  "amends",
  "incoming_amends",
  "overlaps_with",
  "incoming_overlaps_with"
];
const DATA_UNAVAILABLE = "غير متوفر في البيانات الحالية";

function shortenNodeText(value, maxLength = 36) {
  const characters = [...String(value || "")];
  return characters.length > maxLength
    ? `${characters.slice(0, maxLength - 1).join("")}…`
    : characters.join("");
}

function nodeLabel(node) {
  if (node.article_number != null) {
    const shortTitle = shortenNodeText(node.legislation_title || "تشريع غير محدد");
    return `المادة ${node.article_number}\n${shortTitle}`;
  }
  return shortenNodeText(node.label || node.legislation_title || node.id);
}

function nodeStatusClass(status) {
  const key = statusKey(status);
  if (key === "repealed") return "node-repealed";
  if (key === "amended") return "node-amended";
  if (key === "draft") return "node-draft";
  if (key === "active") return "node-active";
  return "node-unknown";
}

function applyImpactHighlight(graph, selectedId, impact, nodeMap) {
  if (!graph) return;
  graph.elements().removeClass("impact-node current-node impact-edge neighbor-node neighbor-edge");
  graph.nodes().unselect();
  const selectedNode = graph.getElementById(String(selectedId));
  selectedNode.addClass("current-node").select();
  selectedNode.closedNeighborhood().nodes().forEach((node) => {
    if (node.id() !== String(selectedId)) node.addClass("neighbor-node");
  });
  selectedNode.connectedEdges().addClass("neighbor-edge");

  const impactedIds = new Set((impact?.impacted_nodes || []).map((node) => String(node.id)));
  const idByLabel = new Map([...nodeMap].map(([id, node]) => [String(node.label || ""), String(id)]));
  const paths = (Array.isArray(impact?.impact_paths) ? impact.impact_paths : []).map((path) => {
    const source = nodeMap.has(String(path.from)) ? String(path.from) : idByLabel.get(String(path.from));
    const target = nodeMap.has(String(path.to)) ? String(path.to) : idByLabel.get(String(path.to));
    if (source) impactedIds.add(source);
    if (target) impactedIds.add(target);
    return {
      source,
      target,
      relation: String(path.relation_type || "").replace(/^incoming_/, "").toLowerCase()
    };
  }).filter((path) => path.source && path.target && path.relation);

  graph.nodes().forEach((node) => {
    if (impactedIds.has(node.id()) && node.id() !== String(selectedId)) node.addClass("impact-node");
  });
  graph.edges().forEach((edge) => {
    const relation = String(edge.data("relation") || "").replace(/^incoming_/, "").toLowerCase();
    const matchesPath = paths.some((path) => path.relation === relation && (
      (path.source === edge.source().id() && path.target === edge.target().id()) ||
      (path.source === edge.target().id() && path.target === edge.source().id())
    ));
    if (matchesPath) edge.addClass("impact-edge");
  });
}

function visibleGraphElements(graph) {
  return graph.elements().filter((element) => !element.hasClass("filtered-out"));
}

function fitVisibleGraph(graph, duration = 420) {
  if (!graph) return false;
  const elements = visibleGraphElements(graph);
  if (!elements.length) return false;
  graph.animate({
    fit: { eles: elements, padding: 56 }
  }, { duration, easing: "ease-out-cubic" });
  return true;
}

function startVisibleLayout(graph, layoutRef) {
  layoutRef.current?.stop();
  const elements = graph ? visibleGraphElements(graph) : null;
  if (!elements || !elements.nodes().length) {
    layoutRef.current = null;
    return null;
  }
  const layout = elements.layout({ ...GRAPH_LAYOUT, animate: true, fit: true });
  layoutRef.current = layout;
  layout.one("layoutstop", () => {
    if (layoutRef.current === layout) layoutRef.current = null;
  });
  layout.run();
  return layout;
}

function changeTitle(edge, nodeMap) {
  const source = nodeMap.get(String(edge.source));
  const target = nodeMap.get(String(edge.target));
  return `${source ? nodeLabel(source).replace("\n", " — ") : edge.source_label || edge.source} ← ${target ? nodeLabel(target).replace("\n", " — ") : edge.target_label || edge.target}`;
}

function ChangeGroup({ title, items, className, nodeMap, onSelectArticle }) {
  const edges = Array.isArray(items) ? items : [];
  return (
    <article className={`graph-change-card ${className}`}>
      <div className="graph-change-heading">
        <h3>{title}</h3>
        <span>{edges.length.toLocaleString("ar")}</span>
      </div>
      {edges.length ? (
        <div className="graph-change-list">
          {edges.map((edge, index) => {
            const targetId = nodeMap.has(String(edge.source)) ? String(edge.source) : nodeMap.has(String(edge.target)) ? String(edge.target) : null;
            return (
              <div className="graph-change-item" key={`${edge.source}-${edge.target}-${index}`}>
                <div className="flex items-start justify-between gap-2">
                  <strong>{changeTitle(edge, nodeMap)}</strong>
                  {targetId && (
                    <button
                      type="button"
                      className="text-button !px-2 !py-0.5 !text-xs shrink-0"
                      onClick={() => onSelectArticle?.(targetId)}
                    >
                      تحديد
                    </button>
                  )}
                </div>
                <RelationBadge relation={edge.relation_type} />
                {edge.note && <p>{edge.note}</p>}
              </div>
            );
          })}
        </div>
      ) : (
        <p className="muted-copy">لا توجد علاقات مسجّلة.</p>
      )}
    </article>
  );
}

function RelationshipArticleCard({ node, fallbackLabel, caption, onOpenArticle }) {
  const isArticle = Boolean(node && node.kind !== "external_ref");
  const canOpen = isArticle && node.id != null;
  const articleTitle = node?.legislation_title || (typeof fallbackLabel === "string" ? fallbackLabel : "");
  const articleNumber = node?.article_number;
  const legislationDetails = [
    node?.legislation_number && `رقم التشريع ${node.legislation_number}`,
    node?.legislation_year && `لسنة ${node.legislation_year}`
  ].filter(Boolean).join(" · ");

  return (
    <button
      type="button"
      className="edge-article-card"
      disabled={!canOpen}
      onClick={() => canOpen && onOpenArticle?.(node.id)}
    >
      <span className="edge-article-caption">{caption}</span>
      <strong className="edge-article-title">
        {articleNumber != null ? `المادة ${articleNumber}` : fallbackLabel || DATA_UNAVAILABLE}
      </strong>
      {articleTitle && <span className="edge-article-meta">{articleTitle}</span>}
      {legislationDetails && <span className="edge-article-meta">{legislationDetails}</span>}
      {canOpen && <span className="text-xs font-semibold text-[#315f9e]">فتح ملف المادة</span>}
    </button>
  );
}

function EvidenceText({ note }) {
  const value = typeof note === "string" ? note : "";
  if (!value.trim()) return <p className="muted-copy !m-0">لا تتوفر تفاصيل إضافية عن دليل الربط لهذه العلاقة.</p>;
  const percentagePattern = /([\d\u0660-\u0669]+(?:[.,٫][\d\u0660-\u0669]+)?\s*[%٪])/g;
  const pieces = value.split(percentagePattern);
  return (
    <blockquote className="edge-evidence-quote" dir="auto">
      {pieces.map((piece, index) => /^[\d\u0660-\u0669]+(?:[.,٫][\d\u0660-\u0669]+)?\s*[%٪]$/.test(piece)
        ? <mark key={index}><bdi dir="ltr">{piece}</bdi></mark>
        : piece)}
    </blockquote>
  );
}

function GraphCanvas({
  graphData,
  visibleNodeIds,
  visibleEdgeIds,
  showEdgeLabels,
  onSelectNode,
  onSelectEdge,
  onClearSelection,
  onHoverChange,
  graphRef,
  onReady
}) {
  const containerRef = useRef(null);
  const visibilityRef = useRef({ nodeIds: visibleNodeIds, edgeIds: visibleEdgeIds });
  visibilityRef.current = { nodeIds: visibleNodeIds, edgeIds: visibleEdgeIds };
  const { degreeByNode, maxDegree } = useMemo(() => {
    const degree = new Map();
    const graphEdges = Array.isArray(graphData?.edges) ? graphData.edges : [];
    graphEdges.forEach((edge) => {
      if (edge?.source == null || edge?.target == null) return;
      const source = String(edge.source);
      const target = String(edge.target);
      degree.set(source, (degree.get(source) || 0) + 1);
      degree.set(target, (degree.get(target) || 0) + 1);
    });
    return { degreeByNode: degree, maxDegree: Math.max(1, ...degree.values()) };
  }, [graphData]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || !graphData) return undefined;
    const nodes = Array.isArray(graphData.nodes) ? graphData.nodes.filter((node) => node && node.id != null) : [];
    const edges = Array.isArray(graphData.edges)
      ? graphData.edges.map((edge, index) => ({ edge, index })).filter(({ edge }) => edge?.source != null && edge?.target != null)
      : [];
    const elements = nodes.map((node) => ({
      data: {
        id: String(node.id),
        label: nodeLabel(node),
        title: node.legislation_title || "",
        articleNumber: String(node.article_number ?? ""),
        status: node.status || "",
        kind: node.kind || "article",
        degree: degreeByNode.get(String(node.id)) || 0
      },
      classes: [
        nodeStatusClass(node.status),
        node.kind === "external_ref" ? "node-external" : "",
        visibilityRef.current.nodeIds.has(String(node.id)) ? "" : "filtered-out"
      ].filter(Boolean).join(" ")
    })).concat(edges.map(({ edge, index }) => {
      const relation = String(edge.relation_type || "").toLowerCase();
      const relationClass = getRelationConfig(relation).edgeClassName;
      return {
        data: {
          id: `relationship-${index}`,
          source: String(edge.source),
          target: String(edge.target),
          relation,
          relationText: relationLabel(relation),
          note: edge.note ?? null,
          sourceLabel: edge.source_label || "",
          targetLabel: edge.target_label || ""
        },
        classes: [
          relationClass,
          visibilityRef.current.edgeIds.has(`relationship-${index}`) ? "" : "filtered-out"
        ].filter(Boolean).join(" ")
      };
    }));

    const instance = cytoscape({
      container,
      elements,
      minZoom: 0.2,
      maxZoom: 2.8,
      layout: { ...GRAPH_LAYOUT, fit: true },
      style: [
        {
          selector: "node",
          style: {
            "shape": "round-rectangle",
            "background-color": "#FFFFFF",
            "border-color": "#233863",
            "border-width": 2,
            "label": "data(label)",
            "font-family": "IBM Plex Sans Arabic, sans-serif",
            "font-size": 14,
            "font-weight": 600,
            "color": "#162544",
            "text-wrap": "wrap",
            "text-max-width": 232,
            "text-valign": "center",
            "text-halign": "center",
            "width": `mapData(degree, 0, ${maxDegree}, 228, 270)`,
            "height": `mapData(degree, 0, ${maxDegree}, 88, 100)`,
            "padding": "10px",
            "text-outline-width": 1,
            "text-outline-color": "#FFFFFF",
            "overlay-opacity": 0,
            "transition-property": "background-color, border-color, border-width, opacity",
            "transition-duration": "160ms"
          }
        },
        {
          selector: "node.node-repealed",
          style: { "background-color": "#FCECEB", "border-color": "#A63A31", "color": "#73231C" }
        },
        {
          selector: "node.node-active",
          style: { "background-color": "#EAF5EF", "border-color": "#1F5E48", "color": "#162544" }
        },
        {
          selector: "node.node-amended",
          style: { "background-color": "#FDF4E3", "border-color": "#B48332", "color": "#6E4810" }
        },
        {
          selector: "node.node-draft",
          style: { "background-color": "#EEF0FA", "border-color": "#5D6BA3", "border-style": "dashed", "color": "#2D3564" }
        },
        {
          selector: "node.node-unknown",
          style: { "background-color": "#F0ECE2", "border-color": "#9DA3AE", "color": "#3D434F" }
        },
        {
          selector: "node.node-external",
          style: {
            "shape": "ellipse",
            "width": 214,
            "height": 74,
            "background-color": "#EDF2FA",
            "border-color": "#334D82",
            "border-style": "dashed",
            "color": "#162544"
          }
        },
        {
          selector: "edge",
          style: {
            "width": 1.8,
            "line-color": "#9DA3AE",
            "target-arrow-shape": "triangle",
            "target-arrow-color": "#9DA3AE",
            "arrow-scale": 0.85,
            "curve-style": "bezier",
            "opacity": 0.45,
            "overlay-opacity": 0,
            "font-family": "IBM Plex Sans Arabic, sans-serif",
            "font-size": 11,
            "color": "#162544",
            "text-background-color": "#FFFFFF",
            "text-background-opacity": 0.9,
            "text-background-padding": "3px",
            "text-border-color": "#E3DFD4",
            "text-border-width": 1,
            "text-border-opacity": 0.9,
            "transition-property": "line-color, target-arrow-color, width, opacity",
            "transition-duration": "160ms"
          }
        },
        { selector: "edge.show-label", style: { "label": "data(relationText)" } },
        { selector: "edge.edge-repeal", style: { "line-color": "#A63A31", "target-arrow-color": "#A63A31", "width": 2.8, "line-style": "solid" } },
        { selector: "edge.edge-amendment", style: { "line-color": "#B48332", "target-arrow-color": "#B48332", "width": 2.3, "line-style": "solid" } },
        { selector: "edge.edge-overlap", style: { "line-color": "#7957A4", "target-arrow-color": "#7957A4", "width": 1.9, "line-style": "solid" } },
        { selector: "edge.edge-reference", style: { "line-color": "#315F9E", "target-arrow-color": "#315F9E", "width": 2.1, "line-style": "dotted" } },
        { selector: "edge.edge-implementation", style: { "line-color": "#23816B", "target-arrow-color": "#23816B", "width": 2.2, "line-style": "dashed" } },
        { selector: "edge.edge-contradiction", style: { "line-color": "#932E26", "target-arrow-color": "#932E26", "width": 3, "line-style": "solid" } },
        { selector: "edge.edge-link", style: { "line-color": "#718096", "target-arrow-color": "#718096", "width": 1.8, "line-style": "dotted" } },
        { selector: "node:selected", style: { "border-color": "#162544", "border-width": 4, "background-blacken": -0.05 } },
        { selector: "node.hovered", style: { "border-color": "#B48332", "border-width": 3, "z-index": 7 } },
        { selector: "node.impact-node", style: { "background-color": "#DFF2E8", "border-color": "#1F5E48", "border-width": 3, "z-index": 5 } },
        { selector: "node.current-node", style: { "border-color": "#162544", "border-width": 4, "z-index": 6 } },
        { selector: "node.neighbor-node", style: { "border-color": "#23816B", "border-width": 3, "z-index": 5 } },
        { selector: "edge.impact-edge", style: { "line-color": "#A63A31", "target-arrow-color": "#A63A31", "width": 3.5, "opacity": 1, "z-index": 4 } },
        { selector: "edge.neighbor-edge", style: { "width": 2.8, "opacity": 0.9, "z-index": 5 } },
        { selector: "edge.hovered-edge", style: { "label": "data(relationText)", "width": 3.2, "opacity": 1, "z-index": 9 } },
        { selector: "node.edge-source", style: { "border-color": "#315F9E", "border-width": 4, "z-index": 7 } },
        { selector: "node.edge-target", style: { "border-color": "#23816B", "border-width": 4, "z-index": 7 } },
        { selector: "edge.selected-edge", style: { "label": "data(relationText)", "line-color": "#162544", "target-arrow-color": "#162544", "width": 4, "opacity": 1, "z-index": 10 } },
        { selector: ".filtered-out", style: { "display": "none" } },
        { selector: ".faded", style: { "opacity": 0.16, "text-opacity": 0.2 } }
      ]
    });

    graphRef.current = instance;
    instance.on("tap", "node", (event) => {
      instance.nodes().unselect();
      event.target.select();
      onSelectNode(event.target.data("id"));
    });
    instance.on("tap", "edge", (event) => onSelectEdge({
      id: event.target.id(),
      relation_type: event.target.data("relation"),
      note: event.target.data("note"),
      source: event.target.data("source"),
      target: event.target.data("target"),
      source_label: event.target.data("sourceLabel"),
      target_label: event.target.data("targetLabel")
    }));
    instance.on("tap", (event) => {
      if (event.target === instance) onClearSelection();
    });
    const preserveSelectedElements = () => {
      instance.elements().forEach((element) => {
        if (element.hasClass("current-node") || element.hasClass("selected-edge") ||
            element.hasClass("edge-source") || element.hasClass("edge-target")) {
          element.removeClass("faded");
        }
      });
    };
    instance.on("mouseover", "node", (event) => {
      instance.elements().addClass("faded");
      const neighborhood = event.target.closedNeighborhood();
      neighborhood.removeClass("faded");
      neighborhood.edges().addClass("hovered-edge");
      event.target.addClass("hovered");
      preserveSelectedElements();
      onHoverChange?.({
        kind: "node",
        title: String(event.target.data("label") || "").replace("\n", " — "),
        meta: event.target.data("status") || "مادة"
      });
    });
    instance.on("mouseout", "node", (event) => {
      instance.elements().removeClass("faded hovered hovered-edge");
      onHoverChange?.(null);
    });
    instance.on("mouseover", "edge", (event) => {
      instance.elements().addClass("faded");
      const neighborhood = event.target.closedNeighborhood();
      neighborhood.removeClass("faded");
      neighborhood.edges().addClass("hovered-edge");
      preserveSelectedElements();
      onHoverChange?.({
        kind: "edge",
        title: `${event.target.data("sourceLabel") || event.target.data("source")} ← ${event.target.data("targetLabel") || event.target.data("target")}`,
        meta: event.target.data("relationText")
      });
    });
    instance.on("mouseout", "edge", () => {
      instance.elements().removeClass("faded hovered-edge");
      onHoverChange?.(null);
    });

    const resize = () => instance.resize();
    window.addEventListener("resize", resize);
    const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(resize);
    observer?.observe(container);
    onReady(instance);

    return () => {
      window.removeEventListener("resize", resize);
      observer?.disconnect();
      instance.destroy();
      if (graphRef.current === instance) graphRef.current = null;
    };
  }, [degreeByNode, graphData, graphRef, onClearSelection, onHoverChange, onReady, onSelectEdge, onSelectNode, maxDegree]);

  useEffect(() => {
    const instance = graphRef.current;
    if (!instance) return;
    instance.edges().toggleClass("show-label", showEdgeLabels);
  }, [showEdgeLabels, graphRef, graphData]);

  return <div ref={containerRef} className="graph-canvas" role="img" aria-label="خريطة تفاعلية للعلاقات التشريعية" />;
}

export default function GraphPage() {
  const { openArticle } = usePageActions();
  const [graphState, setGraphState] = useState({ loading: true, data: null, error: "" });
  const [changes, setChanges] = useState(null);
  const [changesError, setChangesError] = useState("");
  const [selectedNode, setSelectedNode] = useState(null);
  const [detailState, setDetailState] = useState({ loading: false, article: null, neighbors: [], impact: null, error: "" });
  const [selectedEdge, setSelectedEdge] = useState(null);
  const [impactLoading, setImpactLoading] = useState(false);
  const [impactError, setImpactError] = useState("");
  const [search, setSearch] = useState("");
  const [searchNotice, setSearchNotice] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [relationFilter, setRelationFilter] = useState("all");
  const [legislationFilter, setLegislationFilter] = useState("all");
  const [hideIsolatedNodes, setHideIsolatedNodes] = useState(true);
  const [conflictLab, setConflictLab] = useState(false);
  const [showEdgeLabels, setShowEdgeLabels] = useState(false);
  const [expandedView, setExpandedView] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [fullscreenError, setFullscreenError] = useState("");
  const [hoveredInfo, setHoveredInfo] = useState(null);
  const [copiedArticle, setCopiedArticle] = useState(false);
  const [changeTab, setChangeTab] = useState("all");
  const graphRef = useRef(null);
  const graphViewportRef = useRef(null);
  const selectedEdgeRef = useRef(null);
  const selectedNodeRef = useRef(null);
  const detailRequestRef = useRef(0);
  const visibleLayoutRef = useRef(null);
  const [graphInstanceVersion, setGraphInstanceVersion] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setGraphState({ loading: true, data: null, error: "" });
    Promise.allSettled([api.graph({ signal: controller.signal }), api.changes({ signal: controller.signal })]).then(([graphResult, changesResult]) => {
      if (controller.signal.aborted) return;
      if (graphResult.status === "fulfilled" && Array.isArray(graphResult.value?.nodes)) {
        setGraphState({ loading: false, data: graphResult.value, error: "" });
      } else {
        setGraphState({
          loading: false,
          data: null,
          error: graphResult.status === "rejected" ? getErrorMessage(graphResult.reason) : "استجابة الرسم البياني غير متوقعة."
        });
      }
      if (changesResult.status === "fulfilled") setChanges(changesResult.value);
      else setChangesError(getErrorMessage(changesResult.reason));
    });
    return () => controller.abort();
  }, []);

  const nodes = graphState.data?.nodes || [];
  const edges = graphState.data?.edges || [];
  const nodeMap = useMemo(() => new Map(nodes.map((node) => [String(node.id), node])), [nodes]);
  const legislations = useMemo(() => [...new Set(nodes.map((node) => node.legislation_title).filter(Boolean))].sort((a, b) => a.localeCompare(b, "ar")), [nodes]);
  const relationTypes = useMemo(() => [...new Set(edges.map((edge) => edge.relation_type).filter(Boolean))], [edges]);
  const changeRelation = {
    repeals: "repeals",
    amendments: "amends",
    overlaps: "overlaps_with"
  }[changeTab];
  const graphVisibility = useMemo(() => getGraphVisibility({
    nodes,
    edges,
    statusFilter,
    relationFilter,
    legislationFilter,
    conflictLab,
    hideIsolatedNodes
  }), [nodes, edges, statusFilter, relationFilter, legislationFilter, conflictLab, hideIsolatedNodes]);
  const { visibleNodes, visibleNodeIds, visibleEdgeIds } = graphVisibility;
  const searchResults = useMemo(() => {
    const query = search.trim().toLocaleLowerCase();
    if (!query) return [];
    return nodes.filter((node) => [node.id, node.label, node.legislation_title, node.article_number, nodeLabel(node)]
      .some((value) => String(value || "").toLocaleLowerCase().includes(query)))
      .sort((a, b) => {
        const aExact = String(a.article_number || "").toLocaleLowerCase() === query ? -1 : 0;
        const bExact = String(b.article_number || "").toLocaleLowerCase() === query ? -1 : 0;
        return aExact - bExact;
      })
      .slice(0, 6);
  }, [nodes, search]);

  const visibleStats = useMemo(() => {
    const stats = { active: 0, amended: 0, repealed: 0, draft: 0, external: 0 };
    visibleNodes.forEach((node) => {
      if (node.kind === "external_ref") {
        stats.external += 1;
        return;
      }
      const key = statusKey(node.status);
      if (key === "active") stats.active += 1;
      else if (key === "amended") stats.amended += 1;
      else if (key === "repealed") stats.repealed += 1;
      else if (key === "draft") stats.draft += 1;
    });
    return stats;
  }, [visibleNodes]);

  const onReady = useCallback(() => setGraphInstanceVersion((value) => value + 1), []);

  const clearGraphSelection = useCallback(() => {
    detailRequestRef.current += 1;
    selectedEdgeRef.current = null;
    selectedNodeRef.current = null;
    const graph = graphRef.current;
    graph?.nodes().unselect();
    graph?.elements().removeClass(
      "impact-node current-node impact-edge neighbor-node neighbor-edge faded hovered hovered-edge selected-edge edge-source edge-target"
    );
    setSelectedNode(null);
    setSelectedEdge(null);
    setDetailState({ loading: false, article: null, neighbors: [], impact: null, error: "" });
    setImpactLoading(false);
    setImpactError("");
  }, []);

  const onSelectNode = useCallback((identifier) => {
    const node = nodeMap.get(String(identifier));
    if (!node) return;
    const requestId = ++detailRequestRef.current;
    const graph = graphRef.current;
    applyImpactHighlight(graph, identifier, null, nodeMap);
    if (graph) {
      const selected = graph.getElementById(String(identifier));
      graph.animate({ center: { eles: selected }, zoom: Math.max(graph.zoom(), 0.85) }, { duration: 250 });
    }
    graph?.elements().removeClass("selected-edge edge-source edge-target faded hovered hovered-edge");
    selectedEdgeRef.current = null;
    selectedNodeRef.current = node;
    setSelectedEdge(null);
    setSelectedNode(node);
    setCopiedArticle(false);
    setImpactError("");
    setImpactLoading(false);
    if (node.kind !== "external_ref") {
      setDetailState({ loading: true, article: null, neighbors: [], impact: null, error: "" });
      api.article(node.id)
        .then((response) => {
          if (detailRequestRef.current !== requestId) return;
          const impact = response?.impact || null;
          applyImpactHighlight(graphRef.current, identifier, impact, nodeMap);
          setDetailState({
            loading: false,
            article: response?.article || node,
            neighbors: Array.isArray(response?.neighbors) ? response.neighbors : [],
            impact,
            error: ""
          });
        })
        .catch((error) => {
          if (detailRequestRef.current === requestId) {
            setDetailState({ loading: false, article: node, neighbors: [], impact: null, error: getErrorMessage(error) });
          }
        });
    } else {
      setDetailState({ loading: false, article: node, neighbors: [], impact: null, error: "" });
    }
  }, [nodeMap]);

  const onSelectEdge = useCallback((edge) => {
    const graph = graphRef.current;
    if (selectedEdgeRef.current?.id === edge.id) {
      clearGraphSelection();
      return;
    }
    detailRequestRef.current += 1;
    graph?.elements().removeClass(
      "impact-node current-node impact-edge neighbor-node neighbor-edge hovered hovered-edge selected-edge edge-source edge-target"
    );
    graph?.nodes().unselect();
    if (graph) {
      graph.elements().addClass("faded");
      const selectedGraphEdge = graph.getElementById(String(edge.id));
      const sourceNode = graph.getElementById(String(edge.source));
      const targetNode = graph.getElementById(String(edge.target));
      selectedGraphEdge.removeClass("faded").addClass("selected-edge");
      sourceNode.removeClass("faded").addClass("edge-source");
      targetNode.removeClass("faded").addClass("edge-target");
      graph.animate({
        center: { eles: selectedGraphEdge },
        zoom: Math.max(graph.zoom(), 0.9)
      }, { duration: 300, easing: "ease-out-cubic" });
    }
    selectedEdgeRef.current = edge;
    selectedNodeRef.current = null;
    setSelectedNode(null);
    setSelectedEdge(edge);
    setImpactLoading(false);
    setImpactError("");
    setDetailState({ loading: false, article: null, neighbors: [], impact: null, error: "" });
  }, [clearGraphSelection]);

  useEffect(() => {
    const graph = graphRef.current;
    if (!graph) return;
    graph.batch(() => {
      graph.nodes().forEach((node) => {
        node.toggleClass("filtered-out", !visibleNodeIds.has(node.id()));
      });
      graph.edges().forEach((edge) => {
        edge.toggleClass("filtered-out", !visibleEdgeIds.has(edge.id()));
      });
    });
    const layout = startVisibleLayout(graph, visibleLayoutRef);
    return () => {
      if (layout && visibleLayoutRef.current === layout) {
        layout.stop();
        visibleLayoutRef.current = null;
      }
    };
  }, [visibleNodeIds, visibleEdgeIds, graphInstanceVersion]);

  useEffect(() => () => {
    visibleLayoutRef.current?.stop();
    visibleLayoutRef.current = null;
  }, []);

  useEffect(() => {
    const graph = graphRef.current;
    if (!graph) return;
    const nodeHidden = selectedNode && !visibleNodeIds.has(String(selectedNode.id));
    const edgeHidden = selectedEdge && !visibleEdgeIds.has(String(selectedEdge.id));
    if (nodeHidden || edgeHidden) {
      detailRequestRef.current += 1;
      selectedNodeRef.current = null;
      selectedEdgeRef.current = null;
      graph.nodes().unselect();
      graph.elements().removeClass(
        "impact-node current-node impact-edge neighbor-node neighbor-edge faded hovered hovered-edge selected-edge edge-source edge-target"
      );
      setSelectedNode(null);
      setSelectedEdge(null);
      setDetailState({ loading: false, article: null, neighbors: [], impact: null, error: "" });
      setImpactLoading(false);
    }
  }, [visibleNodeIds, visibleEdgeIds, graphInstanceVersion, selectedNode, selectedEdge]);

  const focusSearchResult = (node) => {
    if (!node) {
      setSearchNotice(searchResults.length ? "اختر مادة من نتائج البحث لعرضها." : "لا توجد مواد مطابقة لعبارة البحث.");
      return;
    }
    if (!visibleNodeIds.has(String(node.id))) {
      setSearchNotice("هذه المادة مخفية بسبب عوامل التصفية الحالية. عدّل المرشحات لإظهارها.");
      return;
    }
    setSearchNotice("");
    onSelectNode(node.id);
  };

  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(document.fullscreenElement === graphViewportRef.current);
      const graph = graphRef.current;
      if (graph) {
        graph.resize();
        window.requestAnimationFrame(() => fitVisibleGraph(graph, 300));
      }
    };
    document.addEventListener("fullscreenchange", handleFullscreenChange);
    return () => document.removeEventListener("fullscreenchange", handleFullscreenChange);
  }, []);

  const runImpact = async () => {
    if (!selectedNode || impactLoading) return;
    const selectedId = String(selectedNode.id);
    setImpactLoading(true);
    setImpactError("");
    try {
      const impact = await api.impact(selectedNode.id);
      if (String(selectedNodeRef.current?.id) !== selectedId) return;
      setDetailState((current) => ({ ...current, impact }));
      applyImpactHighlight(graphRef.current, selectedNode.id, impact, nodeMap);
    } catch (error) {
      if (String(selectedNodeRef.current?.id) === selectedId) setImpactError(getErrorMessage(error));
    } finally {
      setImpactLoading(false);
    }
  };

  const fitGraph = () => {
    fitVisibleGraph(graphRef.current);
  };

  const zoomBy = (scale) => {
    const graph = graphRef.current;
    if (!graph) return;
    const currentZoom = graph.zoom();
    const nextZoom = Math.min(graph.maxZoom(), Math.max(graph.minZoom(), currentZoom * scale));
    const center = { x: graph.width() / 2, y: graph.height() / 2 };
    const pan = graph.pan();
    const worldCenter = { x: (center.x - pan.x) / currentZoom, y: (center.y - pan.y) / currentZoom };
    graph.animate({
      zoom: nextZoom,
      pan: { x: center.x - worldCenter.x * nextZoom, y: center.y - worldCenter.y * nextZoom }
    }, { duration: 180, easing: "ease-out-cubic" });
  };

  const resetGraph = () => {
    const graph = graphRef.current;
    if (!graph) return;
    resetFilters();
    clearGraphSelection();
    startVisibleLayout(graph, visibleLayoutRef);
  };

  const resetFilters = () => {
    setSearch("");
    setSearchNotice("");
    setStatusFilter("all");
    setRelationFilter("all");
    setLegislationFilter("all");
    setHideIsolatedNodes(true);
    setConflictLab(false);
  };

  const toggleFullscreen = async () => {
    const target = graphViewportRef.current;
    if (!target) return;
    setFullscreenError("");
    try {
      if (document.fullscreenElement) {
        await document.exitFullscreen();
      } else if (typeof target.requestFullscreen === "function") {
        await target.requestFullscreen();
      } else {
        setFullscreenError("وضع ملء الشاشة غير مدعوم في هذا المتصفح.");
      }
    } catch (error) {
      setFullscreenError(getErrorMessage(error, "تعذّر تفعيل وضع ملء الشاشة."));
    }
  };
  const closeSelectedEdge = clearGraphSelection;

  const copySelectedText = async () => {
    const text = detailState.article?.text || selectedNode?.text;
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      setCopiedArticle(true);
    } catch {
      setCopiedArticle(false);
    }
  };

  const hasActiveFilters = Boolean(
    search.trim() || statusFilter !== "all" || relationFilter !== "all" ||
    legislationFilter !== "all" || conflictLab || !hideIsolatedNodes
  );
  const article = detailState.article || selectedNode;
  const topicTags = Array.isArray(article?.topic_tags) ? article.topic_tags : [];
  const paths = detailState.impact?.impact_paths;
  const impacted = detailState.impact?.impacted_nodes || [];
  const outdatedRegs = detailState.impact?.potentially_outdated_regulations || [];
  const selectedEdgeSource = selectedEdge ? nodeMap.get(String(selectedEdge.source)) : null;
  const selectedEdgeTarget = selectedEdge ? nodeMap.get(String(selectedEdge.target)) : null;
  const selectedRelationMetadata = selectedEdge ? getRelationMetadata(selectedEdge.relation_type) : null;
  const hasContradictions = Array.isArray(changes?.contradictions) && changes.contradictions.length > 0;

  return (
    <div className="animate-enter">
      <PageHeader
        eyebrow="استكشاف الروابط القانونية"
        title="الخريطة التشريعية"
        description="تصفّح شبكة المواد والعلاقات الفعلية في قاعدة المعرفة، فعّل مختبر التعارضات، وتتبّع سلسلة الأثر التشريعي لأي مادة."
        actions={
          <div className="flex items-center gap-2">
            <span className="count-pill">{nodes.length ? `${nodes.length.toLocaleString("ar")} عقدة` : "—"}</span>
            <span className="count-pill">{edges.length ? `${edges.length.toLocaleString("ar")} رابط` : "—"}</span>
          </div>
        }
      />

      {graphState.loading ? (
        <LoadingState label="جارٍ بناء خريطة الترابط التشريعي..." />
      ) : graphState.error ? (
        <ErrorState message={graphState.error} onRetry={() => window.location.reload()} />
      ) : (
        <Panel className="graph-workspace">
          <div className={`conflict-lab-banner ${conflictLab ? "active" : ""}`}>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2.5">
                <h2 className="m-0 text-base font-bold text-slate-900">مختبر التعارضات والتعديلات</h2>
                <span className="badge badge-neutral">{visibleNodes.length.toLocaleString("ar")} مادة ظاهرة</span>
              </div>
              <p className="mb-2 mt-1 text-sm leading-6 text-slate-600">
                يعزل المواد المرتبطة بإلغاء أو تعديل أو تداخل مسجّل لتسليط الضوء على نقاط التقاطع الحرجة. وجود علاقة تداخل لا يثبت وحده تعارضاً قانونياً.
              </p>
              <div className="flex flex-wrap gap-1.5">
                {CONFLICT_RELATION_LIST.map((relation) => (
                  <RelationBadge key={relation} relation={relation} />
                ))}
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {hasActiveFilters && (
                <Button variant="quiet" size="sm" icon="refresh" onClick={resetFilters}>
                  إعادة ضبط الكل
                </Button>
              )}
              <Button
                type="button"
                variant={conflictLab ? "gold" : "secondary"}
                icon="alert"
                aria-pressed={conflictLab}
                onClick={() => setConflictLab((active) => !active)}
              >
                {conflictLab ? "إيقاف مختبر التعارضات" : "تفعيل مختبر التعارضات"}
              </Button>
            </div>
          </div>

          <div className="graph-filter-bar">
            <label className="filter-field">
              <span>التشريع</span>
              <select value={legislationFilter} onChange={(event) => setLegislationFilter(event.target.value)}>
                <option value="all">كل التشريعات</option>
                {legislations.map((title) => <option key={title} value={title}>{title}</option>)}
              </select>
            </label>
            <label className="filter-field">
              <span>الحالة</span>
              <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
                <option value="all">كل الحالات</option>
                <option value="active">ساري</option>
                <option value="amended">معدّل</option>
                <option value="repealed">ملغى</option>
                <option value="draft">مسودة</option>
              </select>
            </label>
            <label className="filter-field">
              <span>العلاقة</span>
              <select value={relationFilter} onChange={(event) => setRelationFilter(event.target.value)}>
                <option value="all">كل العلاقات</option>
                {relationTypes.map((relation) => <option key={relation} value={relation}>{relationLabel(relation)}</option>)}
              </select>
            </label>
          </div>
          <RelationshipDefinitionBanner relation={relationFilter === "all" ? null : relationFilter} />

          <div className="graph-toolbar">
            <span className="graph-hint">
              <span className="health-dot" />
              <span>انقر على أي عقدة مادة أو خط علاقة لفحص النصوص والأثر التشريعي</span>
            </span>
            <div className="toolbar-actions">
              <button
                type="button"
                className={hideIsolatedNodes ? "active-tool" : ""}
                aria-pressed={hideIsolatedNodes}
                onClick={() => setHideIsolatedNodes((hidden) => !hidden)}
              >
                <Icon name={hideIsolatedNodes ? "check" : "minus"} />
                <span>إخفاء المواد غير المرتبطة</span>
              </button>
              <button
                type="button"
                className={showEdgeLabels ? "active-tool" : ""}
                aria-pressed={showEdgeLabels}
                onClick={() => setShowEdgeLabels((v) => !v)}
              >
                <Icon name="tag" />
                <span>{showEdgeLabels ? "إخفاء أسماء العلاقات" : "إظهار أسماء العلاقات"}</span>
              </button>
              <button
                type="button"
                className={expandedView ? "active-tool" : ""}
                aria-pressed={expandedView}
                onClick={() => setExpandedView((v) => !v)}
              >
                <Icon name={expandedView ? "minimize" : "expand"} />
                <span>{expandedView ? "عرض جانبي" : "توسيع الخريطة"}</span>
              </button>
              <button type="button" title="ملاءمة الشاشة" onClick={fitGraph}>
                <Icon name="fit" />
                <span>ملاءمة الشاشة</span>
              </button>
              <button type="button" aria-pressed={isFullscreen} onClick={toggleFullscreen}>
                <Icon name={isFullscreen ? "minimize" : "expand"} />
                <span>{isFullscreen ? "الخروج من ملء الشاشة" : "ملء الشاشة"}</span>
              </button>
              <button type="button" title="إعادة ترتيب الرسم" onClick={resetGraph}>
                <Icon name="refresh" />
                <span>إعادة الترتيب</span>
              </button>
            </div>
          </div>

          <div className={`graph-layout ${expandedView ? "graph-expanded" : ""}`}>
            <div className="graph-main">
              <div className="graph-viewport" ref={graphViewportRef}>
                <GraphCanvas
                  graphData={graphState.data}
                  visibleNodeIds={visibleNodeIds}
                  visibleEdgeIds={visibleEdgeIds}
                  showEdgeLabels={showEdgeLabels}
                  graphRef={graphRef}
                  onReady={onReady}
                  onSelectNode={onSelectNode}
                  onSelectEdge={onSelectEdge}
                  onClearSelection={clearGraphSelection}
                  onHoverChange={setHoveredInfo}
                />
                <div
                  className="graph-search-overlay"
                  role="search"
                  onMouseDown={(event) => event.stopPropagation()}
                >
                  <div className="graph-search-input">
                    <Icon name="search" size={17} />
                    <input
                      value={search}
                      onChange={(event) => {
                        setSearch(event.target.value);
                        setSearchNotice("");
                      }}
                      onKeyDown={(event) => {
                        if (event.key === "Enter") focusSearchResult(searchResults[0]);
                        if (event.key === "Escape") {
                          setSearch("");
                          setSearchNotice("");
                        }
                      }}
                      placeholder="ابحث عن مادة أو تشريع..."
                      aria-label="ابحث عن مادة أو تشريع"
                      aria-controls="graph-search-results"
                    />
                    {search && (
                      <button
                        type="button"
                        aria-label="مسح البحث"
                        onClick={() => {
                          setSearch("");
                          setSearchNotice("");
                        }}
                      >
                        <Icon name="close" size={15} />
                      </button>
                    )}
                  </div>
                  {search.trim() && (
                    <div className="graph-search-results" id="graph-search-results">
                      {searchResults.length ? searchResults.map((node) => (
                        <button
                          key={node.id}
                          type="button"
                          className={!visibleNodeIds.has(String(node.id)) ? "search-result-hidden" : ""}
                          onClick={() => focusSearchResult(node)}
                        >
                          <span>{nodeLabel(node).replace("\n", " — ")}</span>
                          {!visibleNodeIds.has(String(node.id)) && <small>مخفي بالمرشحات</small>}
                        </button>
                      )) : (
                        <p>لا توجد مواد مطابقة.</p>
                      )}
                    </div>
                  )}
                  {searchNotice && <p className="graph-search-notice" role="status">{searchNotice}</p>}
                </div>
                <div className="graph-hud-floating" aria-label="أدوات التكبير">
                  <button type="button" aria-label="تكبير" title="تكبير" onClick={() => zoomBy(1.22)}>
                    <Icon name="plus" size={16} />
                  </button>
                  <button type="button" aria-label="تصغير" title="تصغير" onClick={() => zoomBy(1 / 1.22)}>
                    <Icon name="minus" size={16} />
                  </button>
                  <button type="button" aria-label="ملاءمة العرض" title="ملاءمة العرض" onClick={fitGraph}>
                    <Icon name="fit" size={16} />
                  </button>
                  <button
                    type="button"
                    aria-label={isFullscreen ? "الخروج من ملء الشاشة" : "ملء الشاشة"}
                    title={isFullscreen ? "الخروج من ملء الشاشة" : "ملء الشاشة"}
                    onClick={toggleFullscreen}
                  >
                    <Icon name={isFullscreen ? "minimize" : "expand"} size={16} />
                  </button>
                </div>
                {!visibleNodes.length && (
                  <div className="graph-empty-overlay" role="status">
                    لا توجد مواد مرتبطة تطابق المرشحات الحالية.
                  </div>
                )}
                {hoveredInfo && (
                  <div className="graph-hover-pill" role="status">
                    <span className="font-semibold">{hoveredInfo.title}</span>
                    {hoveredInfo.meta && <span className="opacity-75">· {hoveredInfo.meta}</span>}
                  </div>
                )}
              </div>
              {fullscreenError && <p className="inline-error mt-2" role="alert">{fullscreenError}</p>}

              <div className="graph-legend" aria-label="مفتاح الخريطة">
                <section className="graph-legend-section">
                  <strong>حالة العقد</strong>
                  <div>
                    <span><i className="legend-node legend-active" />سارية</span>
                    <span><i className="legend-node legend-amended" />معدّلة</span>
                    <span><i className="legend-node legend-repealed" />ملغاة</span>
                    <span><i className="legend-node legend-draft" />مسودة</span>
                    <span><i className="legend-node legend-external" />مرجع خارجي</span>
                  </div>
                </section>
                <section className="graph-legend-section">
                  <strong>أنواع العلاقات</strong>
                  <div>
                    <span><i className="legend-line legend-repeal" />إلغاء / نسخ</span>
                    <span><i className="legend-line legend-amendment" />تعديل</span>
                    <span><i className="legend-line legend-overlap" />تداخل</span>
                    <span><i className="legend-line legend-reference" />إحالة</span>
                    <span><i className="legend-line legend-implementation" />تنفيذ / تطبيق</span>
                  </div>
                </section>
              </div>

              <details className="graph-accessible-list">
                <summary>
                  استعراض المواد الظاهرة في قائمة قابلة للتنقل ({visibleNodes.length.toLocaleString("ar")})
                </summary>
                <div>
                  {visibleNodes.length ? (
                    visibleNodes.map((node) => (
                      <button type="button" key={node.id} onClick={() => onSelectNode(node.id)}>
                        <span>{nodeLabel(node).replace("\n", " — ")}</span>
                        <StatusBadge status={node.status} />
                      </button>
                    ))
                  ) : (
                    <p className="muted-copy p-3">لا توجد مواد تطابق المرشحات الحالية.</p>
                  )}
                </div>
              </details>
            </div>

            <aside className="node-detail-panel" aria-live="polite">
              {selectedEdge ? (
                <div className="node-details">
                  <div className="edge-inspector-header">
                    <div>
                      <p className="eyebrow">فحص العلاقة القانونية</p>
                      <RelationBadge relation={selectedEdge.relation_type} />
                    </div>
                    <Button variant="icon" icon="close" aria-label="إغلاق فاحص العلاقة" onClick={closeSelectedEdge} />
                  </div>
                  <div className="mt-3 grid gap-2">
                    <RelationshipArticleCard
                      node={selectedEdgeSource}
                      fallbackLabel={selectedEdge.source_label}
                      caption="المادة المصدر"
                      onOpenArticle={openArticle}
                    />
                    <div className="edge-direction" aria-label="المصدر باتجاه الهدف">
                      <span>المصدر</span>
                      <Icon name="arrow" size={15} />
                      <span>الهدف</span>
                    </div>
                    <RelationshipArticleCard
                      node={selectedEdgeTarget}
                      fallbackLabel={selectedEdge.target_label}
                      caption="المادة المرتبطة"
                      onOpenArticle={openArticle}
                    />
                  </div>
                  <section className="edge-meaning-card">
                    <h3>ماذا تعني هذه العلاقة؟</h3>
                    <RelationBadge relation={selectedEdge.relation_type} />
                    <p>{selectedRelationMetadata.shortDefinition}</p>
                  </section>
                  <section className="edge-evidence-card">
                    <h3>بناءً على ماذا تم استنتاج العلاقة؟</h3>
                    <EvidenceText note={selectedEdge.note} />
                  </section>
                  <section className="edge-method-card">
                    <h3>منهجية الاكتشاف</h3>
                    <div className="edge-method-row">
                      {selectedRelationMetadata.detectionMethodLabel && (
                        <span className="relation-method-indicator">{selectedRelationMetadata.detectionMethodLabel}</span>
                      )}
                    </div>
                    <p>{selectedRelationMetadata.detectionBasis}</p>
                  </section>
                </div>
              ) : !selectedNode ? (
                <div className="grid gap-4">
                  <EmptyState
                    title="اختر عقدة أو علاقة للفحص"
                    description="انقر على أي مادة في الخريطة لعرض نصها القانوني وروابطها وتتبع سلسلة أثرها."
                    icon="graph"
                  />
                  <div className="rounded-xl border border-slate-200 bg-white p-4 grid gap-2.5">
                    <span className="text-xs font-bold text-slate-500">توزيع العقد الظاهرة حالياً</span>
                    <div className="grid grid-cols-2 gap-2 text-xs">
                      <div className="flex items-center justify-between rounded-lg bg-[#eaf5ef] px-3 py-2 text-[#1f6b4e]">
                        <span>سارية</span>
                        <strong>{visibleStats.active.toLocaleString("ar")}</strong>
                      </div>
                      <div className="flex items-center justify-between rounded-lg bg-[#fdf4e3] px-3 py-2 text-[#8f5c14]">
                        <span>معدّلة</span>
                        <strong>{visibleStats.amended.toLocaleString("ar")}</strong>
                      </div>
                      <div className="flex items-center justify-between rounded-lg bg-[#fceceb] px-3 py-2 text-[#a63a31]">
                        <span>ملغاة</span>
                        <strong>{visibleStats.repealed.toLocaleString("ar")}</strong>
                      </div>
                      <div className="flex items-center justify-between rounded-lg bg-[#eef0fa] px-3 py-2 text-[#4e5687]">
                        <span>مسودة</span>
                        <strong>{visibleStats.draft.toLocaleString("ar")}</strong>
                      </div>
                      <div className="flex items-center justify-between rounded-lg bg-[#edf2fa] px-3 py-2 text-[#23477c]">
                        <span>مراجع خارجية</span>
                        <strong>{visibleStats.external.toLocaleString("ar")}</strong>
                      </div>
                    </div>
                  </div>
                </div>
              ) : detailState.loading ? (
                <LoadingState label="جارٍ تحميل تفاصيل المادة..." />
              ) : (
                <div className="node-details">
                  <div className="node-detail-heading">
                    <p className="eyebrow !m-0">{article?.kind === "external_ref" ? "مرجع تشريعي مرتبط" : "ملف المادة"}</p>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={article?.status} />
                      <Button variant="icon" icon="close" aria-label="إغلاق تفاصيل المادة" onClick={clearGraphSelection} />
                    </div>
                  </div>
                  <h2>{article?.article_number != null ? `المادة ${article.article_number}` : article?.label || "مرجع تشريعي"}</h2>
                  <h3>{article?.legislation_title || "تشريع غير محدد"}</h3>

                  <div className="article-meta">
                    {article?.legislation_type && <span className="badge badge-neutral">{legislationTypeLabel(article.legislation_type)}</span>}
                    {article?.effective_date && (
                      <span className="badge badge-neutral">
                        <Icon name="calendar" size={13} />
                        <bdi dir="ltr">{article.effective_date}</bdi>
                      </span>
                    )}
                    <SimilarityBadge article={article} showMeter />
                  </div>
                  <div className="article-legal-metadata">
                    <SourceVerificationBadge verification={article.source_verification || article.verification || article} />
                    <LegalValidityIndicator validity={article.effective_date_tracking || article.validity || article} compact />
                  </div>

                  {topicTags.length > 0 && (
                    <div className="tag-list">
                      {topicTags.map((tag) => <span className="topic-tag" key={tag}>{tag}</span>)}
                    </div>
                  )}

                  {detailState.error && (
                    <div className="inline-error" role="alert">
                      <Icon name="alert" size={16} />
                      <span>{detailState.error}</span>
                    </div>
                  )}

                  {article?.text && (
                    <div>
                      <div className="flex justify-end mb-1">
                        <button type="button" className="text-button !text-xs" onClick={copySelectedText}>
                          <Icon name={copiedArticle ? "check" : "copy"} size={13} />
                          <span>{copiedArticle ? "تم النسخ" : "نسخ نص المادة"}</span>
                        </button>
                      </div>
                      <div className="legal-text node-legal-text" dir="rtl" lang="ar">{article.text}</div>
                    </div>
                  )}

                  <OfficialSource
                    className="source-row"
                    sourceUrl={article?.source_url}
                    sourceLabel={article?.source_label}
                    officialSource={article?.official_source}
                  />

                  {detailState.neighbors.length > 0 && (
                    <section className="node-subsection">
                      <h4>
                        <span>مواد وعقد مرتبطة</span>
                        <span className="count-pill">{detailState.neighbors.length.toLocaleString("ar")}</span>
                      </h4>
                      {detailState.neighbors.slice(0, 8).map((edge, index) => {
                        const relatedId = edge.source === article?.id ? edge.target : edge.source;
                        const relatedNode = nodeMap.get(String(relatedId));
                        return (
                          <button
                            className="related-row"
                            key={`${edge.source}-${edge.target}-${index}`}
                            type="button"
                            disabled={!relatedNode || relatedNode.kind === "external_ref"}
                            onClick={() => onSelectNode(relatedId)}
                          >
                            <span>{relatedNode ? nodeLabel(relatedNode).replace("\n", " — ") : edge.source_label || edge.target_label}</span>
                            <RelationBadge relation={edge.relation_type} />
                          </button>
                        );
                      })}
                    </section>
                  )}

                  <div className="impact-action-row">
                    <Button variant="secondary" icon="timeline" onClick={runImpact} disabled={impactLoading}>
                      {impactLoading ? "جارٍ تتبّع الأثر..." : "تتبّع الأثر التشريعي"}
                    </Button>
                  </div>

                  {impactError && (
                    <div className="inline-error" role="alert">
                      <Icon name="alert" size={16} />
                      <span>{impactError}</span>
                    </div>
                  )}

                  {detailState.impact && (
                    <section className="node-subsection">
                      <h4>
                        <span>سلسلة الأثر التشريعي</span>
                        <span className="count-pill">{impacted.length.toLocaleString("ar")}</span>
                      </h4>
                      {impacted.length ? (
                        <div className="impact-nodes">
                          {impacted.map((node) => (
                            <button
                              key={node.id}
                              type="button"
                              className="impact-node-link"
                              onClick={() => nodeMap.has(String(node.id)) && onSelectNode(node.id)}
                            >
                              {nodeLabel(node).replace("\n", " — ")}
                            </button>
                          ))}
                        </div>
                      ) : (
                        <p className="muted-copy">لا توجد مواد متأثرة مسجّلة.</p>
                      )}

                      {outdatedRegs.length > 0 && (
                        <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3">
                          <strong className="block text-xs text-amber-900 mb-1.5">
                            أنظمة فرعية قد تتأثر بالتغيير ({outdatedRegs.length.toLocaleString("ar")})
                          </strong>
                          <div className="grid gap-1">
                            {outdatedRegs.map((reg) => (
                              <button
                                key={reg.id}
                                type="button"
                                className="text-right text-xs text-amber-800 hover:underline"
                                onClick={() => nodeMap.has(String(reg.id)) && onSelectNode(reg.id)}
                              >
                                • {nodeLabel(reg).replace("\n", " — ")}
                              </button>
                            ))}
                          </div>
                        </div>
                      )}

                      {Array.isArray(paths) && paths.length > 0 && (
                        <div className="impact-paths">
                          {paths.slice(0, 12).map((path, index) => (
                            <div key={index}>
                              <span>{path.from || "مادة"}</span>
                              <Icon name="arrow" size={13} />
                              <span>{path.to || "مرجع"}</span>
                              <RelationBadge relation={path.relation_type} />
                            </div>
                          ))}
                        </div>
                      )}
                    </section>
                  )}
                </div>
              )}
            </aside>
          </div>
        </Panel>
      )}

      <Panel className="changes-workspace">
        <div className="section-heading">
          <div>
            <p className="eyebrow">تتبّع الأثر القانوني</p>
            <h2>سجل التغييرات التشريعية</h2>
            <p className="muted-copy">علاقات الإلغاء والتعديل والتداخل كما أعادتها الخدمة. انقر على "تحديد" لعرض المادة على الخريطة.</p>
          </div>
          {changes && (
            <div className="chip-list" role="tablist" aria-label="تصفية التغييرات">
              {[
                ["all", "الكل"],
                ["repeals", "الإلغاءات"],
                ["amendments", "التعديلات"],
                ["overlaps", "التداخلات"],
                ...(hasContradictions ? [["contradictions", "التعارضات"]] : [])
              ].map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  role="tab"
                  aria-selected={changeTab === key}
                  className={`sample-chip ${changeTab === key ? "active-chip" : ""}`}
                  onClick={() => setChangeTab(key)}
                >
                  {label}
                </button>
              ))}
            </div>
          )}
        </div>
        <RelationshipDefinitionBanner relation={changeRelation || null} />

        {changesError ? (
          <div className="inline-error" role="alert">{changesError}</div>
        ) : !changes ? (
          <LoadingState label="جارٍ تحميل التغييرات..." />
        ) : (
          <div className="graph-changes-grid">
            {(changeTab === "all" || changeTab === "repeals") && (
              <ChangeGroup title="الإلغاءات" items={changes.repeals} className="tone-danger" nodeMap={nodeMap} onSelectArticle={onSelectNode} />
            )}
            {(changeTab === "all" || changeTab === "amendments") && (
              <ChangeGroup title="التعديلات" items={changes.amendments} className="tone-warning" nodeMap={nodeMap} onSelectArticle={onSelectNode} />
            )}
            {(changeTab === "all" || changeTab === "overlaps") && (
              <ChangeGroup title="التداخلات" items={changes.overlaps} className="tone-info" nodeMap={nodeMap} onSelectArticle={onSelectNode} />
            )}
            {hasContradictions && (changeTab === "all" || changeTab === "contradictions") && (
              <ChangeGroup title="التعارضات" items={changes.contradictions} className="tone-danger" nodeMap={nodeMap} onSelectArticle={onSelectNode} />
            )}
          </div>
        )}
      </Panel>
    </div>
  );
}
