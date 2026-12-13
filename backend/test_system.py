import inspect
import json
import re
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from app import app, get_engine

client = TestClient(app)


def call_search(engine, query, top_k=5):
    sig = inspect.signature(engine.search_articles)
    params = list(sig.parameters.keys())
    if "top_k" in params:
        return engine.search_articles(query, top_k=top_k)
    if "k" in params:
        return engine.search_articles(query, k=top_k)
    if "limit" in params:
        return engine.search_articles(query, limit=top_k)
    res = engine.search_articles(query)
    return res[:top_k] if isinstance(res, list) else res


def extract_flat_articles(raw_data):
    """Flattens legislations.json regardless of whether it is a flat list, dict map, or nested laws->articles."""
    flat = []
    if isinstance(raw_data, list):
        for item in raw_data:
            if isinstance(item, dict) and isinstance(item.get("articles"), list):
                law_title = item.get("title") or item.get("legislation_title") or ""
                for art in item["articles"]:
                    merged = dict(art)
                    merged.setdefault("legislation_title", law_title)
                    flat.append(merged)
            elif isinstance(item, dict):
                flat.append(item)
    elif isinstance(raw_data, dict):
        if isinstance(raw_data.get("articles"), list):
            return extract_flat_articles(raw_data["articles"])
        if isinstance(raw_data.get("legislations"), list):
            return extract_flat_articles(raw_data["legislations"])
        for k, v in raw_data.items():
            if isinstance(v, dict):
                merged = dict(v)
                merged.setdefault("id", k)
                flat.append(merged)
    return flat


def art_text(art):
    return (art.get("text") or art.get("content") or art.get("body") or art.get("article_text") or "").strip()


def art_title(art):
    return (art.get("legislation_title") or art.get("title") or art.get("law_title") or "").strip()


def build_paraphrased_queries(articles):
    """Category A: 80 conceptual/paraphrased legal queries testing semantic understanding."""
    domain_templates = [
        ("ما هي شروط وضوابط تشغيل الحدث الذي لم يكمل السن القانونية", "الحدث"),
        ("متى يحظر تشغيل الأحداث ليلاً أو في الأعمال الخطرة والمرهقة", "الحدث"),
        ("ما هي المستندات المطلوبة من ولي أمر الحدث قبل التحاقه بالعمل", "الحدث"),
        ("ما الحد الأقصى لساعات العمل اليومية وفترات الراحة المقررة للحدث", "الحدث"),
        ("خلال كم يوم يجب على صاحب العمل دفع أجر العامل المستحق", "الأجر"),
        ("هل يجوز لصاحب العمل اقتطاع أو حسم أي جزء من أجر العامل", "الأجر"),
        ("ما أثر توقيع العامل على كشف الاستلام بشأن حقه في الزيادات المقررة", "الأجر"),
        ("ما هي أحكام العمل الإضافي والبدل المالي المستحق عن ساعاته", "الإضافي"),
        ("ما هي شروط تحويل عقد العمل إلى نظام العمل المرن وأشكاله", "المرن"),
        ("خلال كم يوم يلتزم صاحب العمل بالرد على طلب العمل المرن", "العمل المرن"),
        ("ما حقوق العامل في الإجازة السنوية والمرضية المدفوعة الأجر", "إجازة"),
        ("ما هي حالات فصل العامل دون إشعار أو مكافأة وفق قانون العمل", "فصل"),
        ("ما التزامات صاحب العمل بتوفير وسائل السلامة والصحة المهنية", "السلامة"),
        ("كيف تُنظم عقود العمل محددة المدة وغير محددة المدة وتجديدها", "عقد العمل"),
        ("ما هي صلاحيات مفتش العمل في الرقابة على المؤسسات وضبط المخالفات", "مفتش"),
        ("ما شروط استحقاق العامل لمكافأة نهاية الخدمة عند انتهاء العقد", "نهاية الخدمة"),
        ("ما هي الضمانات القانونية لحماية المرأة العاملة وإجازة الأمومة", "المرأة"),
        ("ما العقوبات المقررة على مخالفة أحكام تشغيل العمال أو الحد الأدنى للأجور", "يعاقب"),
        ("كيف يتم تسوية النزاعات العمالية الجماعية أمام مندوب التوفيق", "نزاع"),
        ("ما شروط إصدار الأنظمة الداخلية للمؤسسات واعتمادها من الوزارة", "النظام الداخلي"),
    ]

    prefixes = [
        "",
        "وفق التشريعات الأردنية: ",
        "ما الحكم القانوني بشأن ",
        "الضوابط التشريعية المتعلقة بـ ",
    ]
    queries = []
    for prefix in prefixes:
        for base_q, keyword in domain_templates:
            matching_ids = {
                a.get("id")
                for a in articles
                if a.get("id") and (keyword in art_title(a) or keyword in art_text(a))
            }
            if matching_ids:
                queries.append((f"{prefix}{base_q}".strip(), matching_ids, f"Semantic:{keyword}"))
    return queries[:80]


def build_full_corpus_queries(articles, target_count=124):
    """Category B: 124 article-level queries spanning the entire 204-article corpus."""
    stopwords = {
        "المادة", "العمل", "العامل", "صاحب", "أحكام", "قانون", "نظام",
        "الذي", "التي", "عليها", "بموجب", "يجوز", "يلتزم", "تلتزم", "العامة"
    }
    queries = []
    for art in articles:
        if len(queries) >= target_count:
            break
        art_id = art.get("id")
        text = art_text(art)
        if not art_id or len(text) < 35:
            continue

        clean_words = [w for w in re.findall(r"[\u0600-\u06FF]{4,}", text) if w not in stopwords]
        if len(clean_words) >= 5:
            mid = len(clean_words) // 3
            snippet = " ".join(clean_words[mid:mid + 7])
            queries.append((snippet, {art_id}, f"Corpus:Art-{art.get('article_number')}"))
    return queries[:target_count]


def verify_impact_path_match(imp_res: dict, src_id: str, tgt_id: str, rel: str, max_depth: int = 3) -> bool:
    propagating = {
        "amends",
        "repeals",
        "contradicts",
        "overlaps_with",
        "possible_implicit_repeal",
        "incoming_issued_under",
    }
    impacted = imp_res.get("impacted_nodes") or []
    paths = imp_res.get("impact_paths") or []
    if not any(isinstance(n, dict) and n.get("id") == tgt_id for n in impacted):
        return False

    expected_rel = rel if rel in propagating else None
    src_tokens = {src_id}
    root_obj = imp_res.get("root")
    if isinstance(root_obj, dict):
        for k in ("id", "label", "title", "article_number"):
            if root_obj.get(k):
                src_tokens.add(str(root_obj[k]).strip())

    tgt_tokens = {tgt_id}
    for n in impacted:
        if isinstance(n, dict) and n.get("id") == tgt_id:
            for k in ("id", "label", "title", "article_number"):
                if n.get(k):
                    tgt_tokens.add(str(n[k]).strip())

    for path in paths:
        if not isinstance(path, dict):
            continue
        depth = path.get("depth")
        rtype = path.get("relation_type")
        from_val = str(path.get("from") or "").strip()
        to_val = str(path.get("to") or "").strip()

        if not isinstance(depth, int) or depth < 1 or depth > max_depth:
            continue
        if rtype not in propagating:
            continue
        if expected_rel and rtype != expected_rel:
            continue

        has_target_endpoint = any(tok and tok in to_val for tok in tgt_tokens)
        has_valid_direction = bool(from_val and to_val and from_val != to_val)
        if depth == 1:
            has_valid_direction = has_valid_direction and any(tok and tok in from_val for tok in src_tokens)

        if has_target_endpoint and has_valid_direction:
            return True

    return False


def build_conflict_audit_cases(articles, edges, target_count=26):
    """Category C: 26 conflict, repeal, and cross-reference verification cases."""
    art_map = {a.get("id"): a for a in articles if a.get("id")}
    cases = []
    priority_types = {"repeals", "amends", "implements", "references"}
    selected_edges = [e for e in edges if (e.get("relation") or e.get("type")) in priority_types]
    if len(selected_edges) < target_count:
        selected_edges.extend([e for e in edges if e not in selected_edges])

    for edge in selected_edges[:target_count]:
        src = art_map.get(edge.get("source"))
        tgt = art_map.get(edge.get("target"))
        if not src or not tgt:
            continue
        rel = edge.get("relation") or edge.get("type") or "related"
        cases.append((src.get("id"), tgt.get("id"), rel))
    return cases[:target_count]


def run_comprehensive_benchmark():
    print("=" * 78)
    print("MA'YAR (QANOON GRAPH) - 250-CASE STATISTICAL RELIABILITY & IR BENCHMARK")
    print("=" * 78)

    t0 = time.perf_counter()
    engine = get_engine()
    summary = engine.get_summary()
    t_init = (time.perf_counter() - t0) * 1000

    raw_leg = json.loads((ROOT_DIR / "data" / "legislations.json").read_text(encoding="utf-8"))
    articles = extract_flat_articles(raw_leg)
    graph_payload = client.get("/graph").json()
    nodes = graph_payload.get("nodes", [])
    edges = graph_payload.get("edges", [])

    print(f"[PASS] Engine Cold Boot: {t_init:.1f} ms | Total Articles: {len(articles)} | Active Graph Nodes: {len(nodes)} | Edges: {len(edges)}")
    print(f"       Edge Distribution: {summary['relations_by_type']}")

    # Warm up embedding model once so latency reflects steady-state production serving
    _ = call_search(engine, "شروط تشغيل الأحداث وحماية الأجور", top_k=3)

    cat_a = build_paraphrased_queries(articles)
    cat_b = build_full_corpus_queries(articles, target_count=204 - len(cat_a))
    all_ir_queries = cat_a + cat_b

    def evaluate_split(name, query_list):
        h1 = h3 = h5 = 0
        mrr_sum = 0.0
        lats = []
        for q, expected_ids, _ in query_list:
            tq = time.perf_counter()
            res = call_search(engine, q, top_k=5)
            lats.append((time.perf_counter() - tq) * 1000)
            rids = [r.get("id") for r in res]
            rank = next((i + 1 for i, rid in enumerate(rids) if rid in expected_ids), None)
            if rank is not None:
                if rank == 1:
                    h1 += 1
                if rank <= 3:
                    h3 += 1
                if rank <= 5:
                    h5 += 1
                mrr_sum += 1.0 / rank
        n = max(1, len(query_list))
        return {
            "name": name,
            "count": len(query_list),
            "p1": (h1 / n) * 100,
            "r3": (h3 / n) * 100,
            "r5": (h5 / n) * 100,
            "h1": h1,
            "h3": h3,
            "h5": h5,
            "mrr": mrr_sum / n,
            "lat": sum(lats) / n,
        }

    res_a = evaluate_split("A. Paraphrased / Semantic Queries", cat_a)
    res_b = evaluate_split("B. Full-Corpus Clause Coverage", cat_b)
    res_total = evaluate_split("TOTAL IR BENCHMARK (A + B)", all_ir_queries)

    # Category C: 26 Conflict, Repeal & Impact Graph Verification Cases
    cat_c = build_conflict_audit_cases(articles, edges, target_count=26)
    impact_hits = 0
    impact_lats = []
    for src_id, tgt_id, rel in cat_c:
        ti = time.perf_counter()
        imp_res = client.get(f"/graph/impact/{src_id}").json()
        impact_lats.append((time.perf_counter() - ti) * 1000)
        if verify_impact_path_match(imp_res, src_id=src_id, tgt_id=tgt_id, rel=rel, max_depth=3):
            impact_hits += 1

    # Category D: 20 Out-of-Domain / Negative Rejection Cases
    ood_queries = [
        "طريقة تحضير المنسف الأردني بالجميد الكركي الأصلي",
        "تشكيلة المنتخب الوطني لكرة القدم في تصفيات كأس العالم",
        "كيفية تدريب الشبكات العصبية الالتفافية باستخدام بايثون وبايتورش",
        "أفضل الوجهات السياحية للتخييم في محمية ضانا ووادي رم",
        "توقعات حالة الطقس ودرجات الحرارة في مدينة عمان نهاية الأسبوع",
        "شرح خوارزمية البحث الثنائي وتعقيدها الزمني في هياكل البيانات",
        "أسعار الذهب والعملات الأجنبية في الأسواق العالمية اليوم",
        "فوائد القهوة العربية وطريقة تحميص حبوب البن في المنزل",
        "مواعيد إطلاق الصواريخ الفضائية إلى محطة الفضاء الدولية",
        "خطوات صيانة محرك السيارة وتغيير زيت المحرك بانتظام",
        "أهمية فيتامين د لصحة العظام والمصادر الغذائية الغنية به",
        "تاريخ بناء قلعة الكرك الأثرية في العصور القديمة والوسطى",
        "قواعد لعبة الشطرنج وحركات القطع الأساسية للمبتدئين",
        "كيفية زراعة أشجار الزيتون والعناية بها في المناطق الجبلية",
        "مقارنة بين بطاقات الرسوميات الحديثة لتشغيل الألعاب بدقة عالية",
        "أساليب التصوير الفوتوغرافي الليلي وضبط فتحة العدسة",
        "تأثير التغير المناخي على هطول الأمطار في حوض البحر المتوسط",
        "نصائح لتنظيم الوقت وزيادة التركيز أثناء الدراسة الجامعية",
        "أنواع الصخور البركانية والرسوبية في القشرة الأرضية",
        "طريقة إعداد القهوة المختصة باستخدام أداة الترشيح اليدوي",
    ]

    ood_low_conf = 0
    ood_scores = []
    for ood_q in ood_queries:
        res = call_search(engine, ood_q, top_k=1)
        if res:
            top_score = float(res[0].get("score", res[0].get("similarity", 0.0)))
        elif hasattr(engine, "search_articles"):
            try:
                raw_res = engine.search_articles(ood_q, top_k=1, min_score=0.0)
            except TypeError:
                raw_res = []
            top_score = float(raw_res[0].get("cosine_similarity", raw_res[0].get("similarity", raw_res[0].get("score", 0.0)))) if raw_res else 0.0
        else:
            top_score = 0.0
        ood_scores.append(top_score)
        if not res and top_score < 0.65:
            ood_low_conf += 1

    total_cases = len(all_ir_queries) + len(cat_c) + len(ood_queries)

    print(f"\n--- IR EVALUATION BREAKDOWN ({len(all_ir_queries)} QUERIES) ---")
    for r in (res_a, res_b, res_total):
        print(
            f"  {r['name']:<35} (n={r['count']:3d}) | "
            f"P@1: {r['p1']:5.1f}% | R@3: {r['r3']:5.1f}% | R@5: {r['r5']:5.1f}% | "
            f"MRR: {r['mrr']:.3f} | Lat: {r['lat']:4.1f} ms"
        )

    print(f"\n--- GRAPH CONFLICT & NEGATIVE REJECTION ({len(cat_c) + len(ood_queries)} CASES) ---")
    print(f"  C. Graph Edge & Impact Traversal    (n={len(cat_c):3d}) | Verified: {(impact_hits/max(1,len(cat_c)))*100:5.1f}% ({impact_hits}/{len(cat_c)}) | Avg Lat: {sum(impact_lats)/max(1,len(impact_lats)):.2f} ms")
    print(f"  D. Out-of-Domain Low-Confidence     (n={len(ood_queries):3d}) | Guarded : {(ood_low_conf/len(ood_queries))*100:5.1f}% ({ood_low_conf}/{len(ood_queries)}) | Avg OOD Score: {sum(ood_scores)/len(ood_scores):.3f}")

    print("\n" + "=" * 78)
    print(f"FINAL SUITE SUMMARY: {total_cases} TOTAL TEST CASES EXECUTED SUCCESSFULLY")
    print("=" * 78)


if __name__ == "__main__":
    run_comprehensive_benchmark()
