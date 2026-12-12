export function statusKey(value) {
  const text = String(value || "").toLowerCase().replace(/[\u064B-\u065F\u0670]/g, "");
  if (/ملغ|منسوخ|repeal|cancel/.test(text)) return "repealed";
  if (/معدل|amend/.test(text)) return "amended";
  if (/مسودة|draft|proposed/.test(text)) return "draft";
  if (/ساري|نافذ|active|in_force|effective|valid/.test(text)) return "active";
  return "unknown";
}

const CONFLICT_RELATIONS = new Set(["repeals", "amends", "overlaps_with"]);

export function getGraphVisibility({
  nodes,
  edges,
  statusFilter = "all",
  relationFilter = "all",
  legislationFilter = "all",
  conflictLab = false,
  hideIsolatedNodes = true
}) {
  const nodeFilterMatches = new Map((Array.isArray(nodes) ? nodes : []).map((node) => {
    const matchesStatus = statusFilter === "all" || statusKey(node.status) === statusFilter;
    const matchesLegislation = legislationFilter === "all" || node.legislation_title === legislationFilter;
    return [String(node.id), matchesStatus && matchesLegislation];
  }));
  const activeEdges = (Array.isArray(edges) ? edges : [])
    .map((edge, index) => ({ edge, index }))
    .filter(({ edge }) => {
      const relation = String(edge?.relation_type || "").toLowerCase();
      const baseRelation = relation.replace(/^incoming_/, "");
      return edge?.source != null && edge?.target != null &&
        (relationFilter === "all" || relation === relationFilter) &&
        (!conflictLab || CONFLICT_RELATIONS.has(baseRelation)) &&
        nodeFilterMatches.get(String(edge.source)) === true &&
        nodeFilterMatches.get(String(edge.target)) === true;
    });
  const connectedNodeIds = new Set();
  activeEdges.forEach(({ edge }) => {
    connectedNodeIds.add(String(edge.source));
    connectedNodeIds.add(String(edge.target));
  });
  const visibleNodes = (Array.isArray(nodes) ? nodes : []).filter((node) => {
    const id = String(node.id);
    if (!nodeFilterMatches.get(id)) return false;
    if (hideIsolatedNodes) return connectedNodeIds.has(id);
    return true;
  });

  return {
    activeEdges,
    connectedNodeIds,
    visibleNodes,
    visibleNodeIds: new Set(visibleNodes.map((node) => String(node.id))),
    visibleEdgeIds: new Set(activeEdges.map(({ index }) => `relationship-${index}`))
  };
}
