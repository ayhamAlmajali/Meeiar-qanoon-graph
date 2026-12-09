"""Audit the checked-in legal corpus without silently fixing legal content."""

from __future__ import annotations

import json
import math
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
ALLOWED_SOURCE_HOSTS = {"mol.gov.jo", "www.mol.gov.jo", "pm.gov.jo", "www.pm.gov.jo"}


def _read_json(path: Path, errors: list[str]):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"Missing required file: {path.relative_to(ROOT)}")
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"Cannot read {path.relative_to(ROOT)}: {exc}")
    return None


def audit_dataset(root: Path | None = None) -> dict:
    root = Path(root or ROOT)
    errors: list[str] = []
    warnings: list[str] = []

    payload = _read_json(root / "data" / "legislations.json", errors)
    embedding_index = _read_json(root / "data" / "embeddings_index.json", errors)
    manifest = _read_json(root / "data" / "sources_manifest.json", errors)

    articles = payload.get("articles", []) if isinstance(payload, dict) else []
    if not isinstance(articles, list):
        errors.append("data/legislations.json must contain an 'articles' array.")
        articles = []
    if not isinstance(embedding_index, dict):
        errors.append("data/embeddings_index.json must be a JSON object.")
        embedding_index = {}
    if not isinstance(manifest, dict):
        errors.append("data/sources_manifest.json must be a JSON object.")
        manifest = {}

    article_ids = [str(a.get("id") or "").strip() for a in articles if isinstance(a, dict)]
    article_id_set = set(article_ids)
    if len(article_ids) != len(articles):
        errors.append("One or more article records are not JSON objects.")
    if any(not value for value in article_ids):
        errors.append("One or more article records have an empty id.")
    if len(article_id_set) != len(article_ids):
        errors.append("Duplicate article ids were found.")

    required_fields = ("id", "legislation_title", "canonical_law_id", "article_number", "text")
    for index, article in enumerate(articles):
        if not isinstance(article, dict):
            continue
        missing = [field for field in required_fields if not str(article.get(field) or "").strip()]
        if missing:
            errors.append(f"Article record #{index + 1} is missing required fields: {', '.join(missing)}")

    embedding_ids = set(embedding_index)
    missing_embeddings = sorted(article_id_set - embedding_ids)
    extra_embeddings = sorted(embedding_ids - article_id_set)
    if missing_embeddings:
        errors.append(f"{len(missing_embeddings)} articles have no embedding.")
    if extra_embeddings:
        errors.append(f"{len(extra_embeddings)} embeddings do not match an article id.")

    dimensions: set[int] = set()
    invalid_vectors: list[str] = []
    for article_id, vector in embedding_index.items():
        if not isinstance(vector, list) or not vector:
            invalid_vectors.append(article_id)
            continue
        dimensions.add(len(vector))
        if any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in vector):
            invalid_vectors.append(article_id)
    if invalid_vectors:
        errors.append(f"Invalid or non-finite embedding vectors: {', '.join(invalid_vectors[:10])}")
    if len(dimensions) > 1:
        errors.append(f"Embedding vectors have inconsistent dimensions: {sorted(dimensions)}")

    article_keys: set[tuple[str, str]] = set()
    duplicate_article_keys: list[tuple[str, str]] = []
    relations = []
    relation_types: dict[str, int] = {}
    symmetric_pair_keys: set[tuple[str, str, str]] = set()
    duplicate_relation_pairs: list[tuple[str, str, str]] = []
    missing_relation_metadata = 0
    unresolved_targets: list[str] = []

    for article in articles:
        if not isinstance(article, dict):
            continue
        key = (
            str(article.get("canonical_law_id") or "").strip(),
            str(article.get("article_number") or "").translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")).strip(),
        )
        if all(key):
            if key in article_keys:
                duplicate_article_keys.append(key)
            article_keys.add(key)

        for relation in article.get("relations") or []:
            if not isinstance(relation, dict):
                errors.append(f"Article {article.get('id')} has a non-object relation.")
                continue
            target = str(relation.get("target_ref") or "").strip()
            relation_type = str(relation.get("relation_type") or "").strip()
            note = str(relation.get("note") or "").strip()
            if not target or not relation_type or not note:
                errors.append(f"Article {article.get('id')} has a relation missing target_ref, relation_type, or note.")
            elif target not in article_id_set:
                unresolved_targets.append(f"{article.get('id')} -> {target}")
            pair_key = (min(str(article.get("id")), target), max(str(article.get("id")), target), relation_type)
            if pair_key in symmetric_pair_keys:
                duplicate_relation_pairs.append(pair_key)
            symmetric_pair_keys.add(pair_key)
            relation_types[relation_type or "(missing)"] = relation_types.get(relation_type or "(missing)", 0) + 1
            if not relation.get("verification_status") or not relation.get("provenance"):
                missing_relation_metadata += 1
            relations.append(relation)

    if duplicate_article_keys:
        errors.append(f"Duplicate canonical-law/article-number keys: {duplicate_article_keys[:10]}")
    if unresolved_targets:
        errors.append(f"Unresolved relation targets: {unresolved_targets[:10]}")
    if duplicate_relation_pairs:
        errors.append(f"Duplicate reciprocal relation entries: {duplicate_relation_pairs[:10]}")

    quality_unlabelled = sum(
        1 for a in articles
        if isinstance(a, dict) and not str(a.get("quality_status") or "").strip()
    )
    stale_embedding_count = sum(
        1 for a in articles
        if isinstance(a, dict) and a.get("embedding_status") == "stale"
    )
    quality_status_counts: dict[str, int] = {}
    resolved_source_count = 0
    unresolved_source_count = 0
    invalid_manifest_entries: list[str] = []

    for key, metadata in manifest.items():
        if not isinstance(metadata, dict):
            invalid_manifest_entries.append(str(key))
            continue
        source_url = str(metadata.get("source_url") or "").strip()
        host = (urlparse(source_url).hostname or "").lower()
        if not source_url.startswith("https://") or host not in ALLOWED_SOURCE_HOSTS:
            invalid_manifest_entries.append(str(key))
        if not str(metadata.get("title") or "").strip() or not str(metadata.get("publisher") or "").strip():
            invalid_manifest_entries.append(str(key))
    if invalid_manifest_entries:
        errors.append(f"Invalid official-source manifest entries: {sorted(set(invalid_manifest_entries))}")

    for article in articles:
        if not isinstance(article, dict):
            continue
        status = str(article.get("quality_status") or "(unreviewed)")
        quality_status_counts[status] = quality_status_counts.get(status, 0) + 1
        raw_source = str(article.get("official_source") or "").strip()
        article_url = str(article.get("source_url") or "").strip()
        metadata = manifest.get(Path(raw_source).name) or manifest.get(raw_source)
        resolved = (
            article_url.startswith("https://")
            or raw_source.startswith("https://")
            or (isinstance(metadata, dict) and str(metadata.get("source_url") or "").startswith("https://"))
        )
        if resolved:
            resolved_source_count += 1
        else:
            unresolved_source_count += 1

    if quality_unlabelled:
        warnings.append(f"{quality_unlabelled} article records have no quality_status annotation; they must not be presented as quality-reviewed.")
    if stale_embedding_count:
        warnings.append(f"{stale_embedding_count} article records have corrected text but stale embeddings; semantic similarity is skipped for these records until embeddings are regenerated.")
    if unresolved_source_count:
        warnings.append(f"{unresolved_source_count} article records do not resolve to a verified official URL in sources_manifest.json.")
    if missing_relation_metadata:
        warnings.append(f"{missing_relation_metadata} relation records lack verification_status and/or provenance metadata.")
    if len(articles) and not relations:
        warnings.append("The corpus contains no recorded graph relations.")

    return {
        "articles": len(articles),
        "canonical_law_ids": len({str(a.get("canonical_law_id") or "") for a in articles if isinstance(a, dict)}),
        "embeddings": len(embedding_index),
        "embedding_dimensions": sorted(dimensions),
        "relations": len(relations),
        "relation_types": dict(sorted(relation_types.items())),
        "quality_status_counts": dict(sorted(quality_status_counts.items())),
        "official_source_links_resolved": resolved_source_count,
        "official_source_links_unresolved": unresolved_source_count,
        "unverified_relation_metadata": missing_relation_metadata,
        "stale_embeddings": stale_embedding_count,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    report = audit_dataset()
    print("Legal corpus integrity audit")
    print(f"Articles: {report['articles']} | Canonical law IDs: {report['canonical_law_ids']}")
    print(f"Embeddings: {report['embeddings']} | Dimensions: {report['embedding_dimensions']}")
    print(f"Recorded relations: {report['relations']} | Types: {report['relation_types']}")
    print(f"Official source links resolved: {report['official_source_links_resolved']} | Unresolved: {report['official_source_links_unresolved']}")
    print(f"Stale embeddings: {report['stale_embeddings']}")
    for item in report["warnings"]:
        print(f"WARNING: {item}")
    for item in report["errors"]:
        print(f"ERROR: {item}")
    print("Result: " + ("FAILED" if report["errors"] else "PASS WITH WARNINGS" if report["warnings"] else "PASS"))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
