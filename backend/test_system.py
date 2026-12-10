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


def build_evaluation_queries(articles, target_count=30):
    """Builds a diverse 30-query benchmark directly from actual Jordanian legislation articles."""
    curated = [
        ("???? ????? ????? ??????? ?????? ???????", "?????"),
        ("???????? ???? ????? ?? ???? ????? ?????", "?????"),
        ("????? ??? ????? ?????? ??? ??? ??? ???", "?????"),
        ("??????? ?????? ?? ??????? ?? ?????? ???? ???????", "???????"),
        ("????? ??????? ?????? ????? ???????? ?????", "???????"),
        ("??????? ?????? ??????? ???????? ?? ??????? ?? ????????", "???????"),
        ("????? ???? ?????? ??????? ?????? ???????", "???????"),
        ("??????? ?????? ???????? ????????? ?????? ?? ????????", "??????"),
        ("????? ????? ?????? ?????? ????????", "??????"),
        ("??????? ????????? ??????? ?????? ??????", "?????????"),
        ("????????? ????????? ???????? ??????", "?????????"),
        ("????? ?????? ???????? ?? ???????", "????? ??????"),
        ("????? ????? ??????? ?????? ??????? ????? ?????", "????? ???????"),
        ("?????? ????? ??????? ?????? ????? ?????????", "?????? ?????"),
        ("????? ?????? ??????? ????? ?? ????? ?????", "???????"),
    ]

    queries = []
    used_ids = set()
    for q_text, keyword in curated:
        matching_ids = {
            a.get("id")
            for a in articles
            if keyword in (a.get("legislation_title") or a.get("title") or "") or keyword in (a.get("text") or "")
        }
        if matching_ids:
            queries.append((q_text, matching_ids, f"Topic: {keyword}"))
            used_ids.update(matching_ids)

    # Sample evenly across remaining articles so we reach 30 distinct legal queries
    step = max(1, len(articles) // (target_count + 5))
    for art in articles[::step]:
        if len(queries) >= target_count:
            break
        art_id = art.get("id")
        text = (art.get("text") or "").strip()
        law_title = (art.get("legislation_title") or art.get("title") or "????? ?????").strip()
        if not art_id or len(text) < 55:
            continue

        clean_words = [
            w for w in re.findall(r"[\u0600-\u06FF]{4,}", text)
            if w not in {"??????", "????", "????", "????", "????", "?????", "?????", "?????", "????", "?????", "????"}
        ]
        if len(clean_words) >= 6:
            snippet_query = " ".join(clean_words[:8])
            queries.append((snippet_query, {art_id}, f"Art {art.get('article_number')} - {law_title[:32]}"))

    return queries[:target_count]


def run_all_tests():
    print("=" * 74)
    print("MA'YAR (QANOON GRAPH) - COMPREHENSIVE SYSTEM & IR BENCHMARK SUITE")
    print("=" * 74)

    # 1. Engine & Data Integrity
    t0 = time.perf_counter()
    engine = get_engine()
    summary = engine.get_summary()
    t_init = (time.perf_counter() - t0) * 1000

    assert summary["total_articles"] == 204, f"Expected 204 articles, got {summary['total_articles']}"
    assert summary["total_edges"] >= 180, f"Expected >=180 edges, got {summary['total_edges']}"
    print(f"[PASS] 1. Graph Engine Init ({t_init:.1f} ms) -> {summary['total_articles']} articles, {summary['total_edges']} edges")
    print(f"          Relations: {summary['relations_by_type']}")

    # 2. Embeddings Homogeneity
    emb_path = ROOT_DIR / "data" / "embeddings_index.json"
    emb_data = json.loads(emb_path.read_text(encoding="utf-8"))
    vectors = list(emb_data.values()) if isinstance(emb_data, dict) else emb_data
    dims = {len(v) for v in vectors if isinstance(v, list) and v}
    assert len(dims) == 1, f"Inconsistent embedding dimensions: {dims}"
    print(f"[PASS] 2. Embeddings Integrity -> {len(vectors)} vectors, uniform dimension = {dims.pop()}D")

    # 3. REST API Endpoints
    endpoints = [
        "/health",
        "/graph/summary",
        "/graph",
        "/graph/changes",
        "/timeline/evolution",
        "/articles",
    ]
    print("\n--- 3. REST API Endpoints Verification ---")
    for endpoint in endpoints:
        t_ep = time.perf_counter()
        res = client.get(endpoint)
        dt = (time.perf_counter() - t_ep) * 1000
        assert res.status_code == 200, f"{endpoint} failed with {res.status_code}"
        print(f"[PASS] GET {endpoint:<22} -> HTTP 200 ({dt:.1f} ms)")

    # 4. Impact Chain Traversal across top 10 connected hub nodes
    graph_data = client.get("/graph").json()
    nodes = graph_data.get("nodes", [])
    edges = graph_data.get("edges", [])
    degree = {}
    for e in edges:
        degree[e["source"]] = degree.get(e["source"], 0) + 1
        degree[e["target"]] = degree.get(e["target"], 0) + 1
    top_hubs = sorted(nodes, key=lambda n: degree.get(n["id"], 0), reverse=True)[:10]

    print("\n--- 4. Impact Chain Traversal (Top 10 Connected Hub Articles) ---")
    impact_times = []
    for hub in top_hubs:
        t_imp = time.perf_counter()
        res_imp = client.get(f"/graph/impact/{hub['id']}")
        dt_imp = (time.perf_counter() - t_imp) * 1000
        impact_times.append(dt_imp)
        assert res_imp.status_code == 200
    print(f"[PASS] Traversed impact chains for 10 hub nodes | Avg Time: {sum(impact_times)/len(impact_times):.2f} ms")

    # 5. Comprehensive Information Retrieval Benchmark (30 Diverse Legal Queries)
    leg_data = json.loads((ROOT_DIR / "data" / "legislations.json").read_text(encoding="utf-8"))
    articles = leg_data.get("articles", leg_data) if isinstance(leg_data, dict) else leg_data
    eval_queries = build_evaluation_queries(articles, target_count=30)

    print(f"\n--- 5. Information Retrieval Evaluation ({len(eval_queries)} Legal Queries, Top-K=5) ---")
    hit_at_1 = 0
    hit_at_3 = 0
    hit_at_5 = 0
    reciprocal_ranks = []
    latencies = []

    for idx, (query, expected_ids, label) in enumerate(eval_queries, 1):
        t_q = time.perf_counter()
        results = call_search(engine, query, top_k=5)
        dt = (time.perf_counter() - t_q) * 1000
        latencies.append(dt)

        retrieved_ids = [r.get("id") for r in results]
        rank = next((i + 1 for i, rid in enumerate(retrieved_ids) if rid in expected_ids), None)

        if rank is not None:
            if rank == 1:
                hit_at_1 += 1
            if rank <= 3:
                hit_at_3 += 1
            if rank <= 5:
                hit_at_5 += 1
            reciprocal_ranks.append(1.0 / rank)
            status = f"HIT@{rank}"
        else:
            reciprocal_ranks.append(0.0)
            status = "MISS "

        top_title = (results[0].get("legislation_title") or results[0].get("title") or "")[:36] if results else "None"
        print(f"  [{status}] Q{idx:02d} ({dt:5.1f} ms) | {label:<38} -> Top1: {top_title}")

    total_q = len(eval_queries)
    p1 = (hit_at_1 / total_q) * 100
    p3 = (hit_at_3 / total_q) * 100
    p5 = (hit_at_5 / total_q) * 100
    mrr = sum(reciprocal_ranks) / total_q
    avg_lat = sum(latencies) / total_q

    print("\n" + "=" * 74)
    print(f"BENCHMARK RESULTS ({total_q} QUERIES):")
    print(f"  * Hit Rate @1 (Precision@1) : {p1:.1f}% ({hit_at_1}/{total_q})")
    print(f"  * Hit Rate @3 (Recall@3)    : {p3:.1f}% ({hit_at_3}/{total_q})")
    print(f"  * Hit Rate @5 (Recall@5)    : {p5:.1f}% ({hit_at_5}/{total_q})")
    print(f"  * Mean Reciprocal Rank (MRR): {mrr:.3f}")
    print(f"  * Average Search Latency    : {avg_lat:.1f} ms")
    print("=" * 74)

    assert p5 >= 80.0, f"Expected Hit@5 >= 80%, got {p5:.1f}%"
    print("ALL COMPREHENSIVE TESTS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    run_all_tests()
