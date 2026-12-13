import { useMemo, useState } from "react";

const MAX_LCS_CELLS = 250000;

function tokenize(value) {
  return String(value || "").match(/\s+|[^\s]+/g) || [];
}

function mergeOperations(operations) {
  return operations.reduce((merged, operation) => {
    const previous = merged[merged.length - 1];
    if (previous?.kind === operation.kind) previous.text += operation.text;
    else merged.push({ ...operation });
    return merged;
  }, []);
}

function prefixSuffixDiff(beforeTokens, afterTokens) {
  let prefix = 0;
  while (prefix < beforeTokens.length && prefix < afterTokens.length &&
    beforeTokens[prefix] === afterTokens[prefix]) prefix += 1;

  let suffix = 0;
  while (suffix < beforeTokens.length - prefix && suffix < afterTokens.length - prefix &&
    beforeTokens[beforeTokens.length - 1 - suffix] === afterTokens[afterTokens.length - 1 - suffix]) {
    suffix += 1;
  }

  return [
    { kind: "equal", text: beforeTokens.slice(0, prefix).join("") },
    { kind: "removed", text: beforeTokens.slice(prefix, beforeTokens.length - suffix).join("") },
    { kind: "added", text: afterTokens.slice(prefix, afterTokens.length - suffix).join("") },
    { kind: "equal", text: suffix ? beforeTokens.slice(beforeTokens.length - suffix).join("") : "" }
  ].filter((operation) => operation.text);
}

function buildDiff(beforeText, afterText) {
  const before = tokenize(beforeText);
  const after = tokenize(afterText);
  const width = after.length + 1;
  if ((before.length + 1) * width > MAX_LCS_CELLS) {
    return prefixSuffixDiff(before, after);
  }

  const table = new Uint16Array((before.length + 1) * width);
  for (let i = before.length - 1; i >= 0; i -= 1) {
    for (let j = after.length - 1; j >= 0; j -= 1) {
      const current = i * width + j;
      table[current] = before[i] === after[j]
        ? table[(i + 1) * width + j + 1] + 1
        : Math.max(table[(i + 1) * width + j], table[i * width + j + 1]);
    }
  }

  const operations = [];
  let i = 0;
  let j = 0;
  while (i < before.length && j < after.length) {
    if (before[i] === after[j]) {
      operations.push({ kind: "equal", text: before[i] });
      i += 1;
      j += 1;
    } else if (table[(i + 1) * width + j] >= table[i * width + j + 1]) {
      operations.push({ kind: "removed", text: before[i] });
      i += 1;
    } else {
      operations.push({ kind: "added", text: after[j] });
      j += 1;
    }
  }
  while (i < before.length) operations.push({ kind: "removed", text: before[i++] });
  while (j < after.length) operations.push({ kind: "added", text: after[j++] });
  return mergeOperations(operations);
}

function formatLengthChange(beforeText, afterText) {
  const beforeLength = [...String(beforeText || "")].length;
  const afterLength = [...String(afterText || "")].length;
  if (!beforeLength) return null;
  const percentage = ((afterLength - beforeLength) / beforeLength) * 100;
  const formatted = new Intl.NumberFormat("en-US", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
    signDisplay: "always"
  }).format(percentage);
  return `${formatted}%`;
}

export default function TextDiffViewer({
  beforeText,
  afterText,
  beforeLabel = "النص السابق",
  afterLabel = "النص الحالي"
}) {
  const [view, setView] = useState("unified");
  const before = String(beforeText || "");
  const after = String(afterText || "");
  const operations = useMemo(() => buildDiff(before, after), [before, after]);
  const lengthChange = formatLengthChange(before, after);

  return (
    <div className="text-diff-viewer">
      <div className="text-diff-toolbar">
        <div className="text-diff-legend" aria-label="مفتاح مقارنة النصوص">
          <span><i className="diff-key-removed" />محذوف</span>
          <span><i className="diff-key-added" />مضاف</span>
        </div>
        <div className="text-diff-toolbar-actions">
          <span className="text-diff-length">
            تغير عدد المحارف: <bdi dir="ltr">{lengthChange || "غير متاح"}</bdi>
          </span>
          <div className="text-diff-view-toggle" role="group" aria-label="طريقة عرض مقارنة النصوص">
            <button type="button" aria-pressed={view === "unified"} onClick={() => setView("unified")}>
              موحّد
            </button>
            <button type="button" aria-pressed={view === "split"} onClick={() => setView("split")}>
              جنباً إلى جنب
            </button>
          </div>
        </div>
      </div>

      {view === "unified" ? (
        <div className="text-diff-unified" dir="auto" lang="ar">
          {operations.map((operation, index) => {
            if (operation.kind === "removed") return <del key={index}>{operation.text}</del>;
            if (operation.kind === "added") return <ins key={index}>{operation.text}</ins>;
            return <span key={index}>{operation.text}</span>;
          })}
        </div>
      ) : (
        <div className="text-diff-split">
          <section>
            <strong>{beforeLabel}</strong>
            <p dir="auto" lang="ar">{before || "لا يتوفر نص للمقارنة."}</p>
          </section>
          <section>
            <strong>{afterLabel}</strong>
            <p dir="auto" lang="ar">{after || "لا يتوفر نص للمقارنة."}</p>
          </section>
        </div>
      )}
      <p className="text-diff-note">نسبة التغير تقارن عدد المحارف فقط، ولا تقيس الأثر أو الأهمية القانونية للتعديل.</p>
    </div>
  );
}
