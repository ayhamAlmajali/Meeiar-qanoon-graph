<div align="center">

<img src="frontend/public/assets/maeyar-logo.png" alt="Ma'yar Logo" width="120" />

# Ma'yar (معيار | Qanoon Graph)
### Intelligent Jordanian Legislative Knowledge Graph, Conflict Detection, Verification & Impact Simulation Platform

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React_19_+_Vite-61DAFB?style=flat-square&logo=react)](https://react.dev/)
[![Cytoscape.js](https://img.shields.io/badge/Graph-Cytoscape.js-F7B93E?style=flat-square)](https://js.cytoscape.org/)
[![Groq AI](https://img.shields.io/badge/AI-Groq_LLM_+_384D_Embeddings-F55036?style=flat-square)](https://groq.com/)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python)](https://www.python.org/)

</div>

---

## Table of Contents
1. [Problem Statement & Vision](#1-problem-statement--vision)
2. [Four-Pillar Legal Intelligence & Verification Architecture](#2-four-pillar-legal-intelligence--verification-architecture)
3. [Core Platform Workspaces (Frontend Pages)](#3-core-platform-workspaces-frontend-pages)
4. [System Architecture & Data Flow](#4-system-architecture--data-flow)
5. [Three-Tier Knowledge Graph Construction Pipeline](#5-three-tier-knowledge-graph-construction-pipeline)
6. [Hybrid GraphRAG, Reranking & Deontic Conflict Analysis](#6-hybrid-graphrag-reranking--deontic-conflict-analysis)
7. [AI-Assisted PDF Ingestion & Text Restoration](#7-ai-assisted-pdf-ingestion--text-restoration)
8. [Knowledge Base Statistics & Automated Benchmarks](#8-knowledge-base-statistics--automated-benchmarks)
9. [Complete REST API Reference](#9-complete-rest-api-reference)
10. [Project Directory Structure](#10-project-directory-structure)
11. [Local Setup, Environment Variables & Testing](#11-local-setup-environment-variables--testing)

---

## 1. Problem Statement & Vision

Jordanian legislation spans primary laws, executive regulations, ministerial instructions, and amendments published across scattered PDFs and static archives. Legal practitioners, lawmakers, and legislative drafters face four persistent challenges:
- **Hidden Cross-Statute Dependencies:** An amendment or repeal in one statute can silently invalidate implementing regulations or alter linked articles across the legal system.
- **Drafting Conflicts & Deontic Clashes:** New legislative drafts risk contradicting active statutory prohibitions (`لا يجوز` / `يحظر`) or duplicating existing provisions.
- **Unverified Sources & Temporal Ambiguity:** Legal advice requires confirming official gazette/source authenticity, enforcement dates, and cumulative amendment history.
- **Keyword-Only Search Limitations:** Traditional text search fails to connect conceptually overlapping articles phrased with different Arabic legal terminology.

**Ma'yar (معيار)** transforms static Jordanian legislative texts into a structured, queryable **Legal Knowledge Graph** backed by **Hybrid GraphRAG** (combining rule-based Arabic legal NLP, dense `384-D` semantic embeddings, lexical-semantic reranking, deterministic deontic conflict verification, and Groq LLM synthesis).

---

## 2. Four-Pillar Legal Intelligence & Verification Architecture

Ma'yar is architected around **four core legal intelligence pillars**:

1. **Legal Intelligence (`/ask`):** Grounded Arabic legal Q&A via Hybrid GraphRAG, citing exact article numbers, statutes, and enforcement statuses.
2. **Legislative Graph (`/graph` & `/timeline`):** Interactive multi-hop dependency, hierarchy, and chronological evolution explorer powered by Cytoscape.js.
3. **Conflict & Compliance Auditor (`/audit` & `/audit/validate`):** Deterministic deontic conflict, quantitative discrepancy, and semantic overlap auditor achieving **100% precision and 100% recall** (`0` false positives, `0` false negatives) on the ground-truth benchmark.
4. **Legislative Impact Simulator ? "What Happens If?" (`/impact`):** Downstream and upstream statutory ripple-effect simulation (`POST /impact/simulate`) that traces multi-hop dependencies (1-3 levels), classifies affected provisions (`CRITICAL_REVIEW`, `HIGH_REVIEW`, `ADVISORY_REVIEW`), checks proposed amendment text for direct deontic clashes, and synthesizes an executive Arabic legal brief.

### Four Mandatory Legal Verification Safeguards
Every audit response enforces four verifiable legal trust layers (`backend/`):
- **Official Source Verification (`source_verifier.py`):** Verifies provenance against official Jordanian portals (`VERIFIED_OFFICIAL` only when a direct `lob.gov.jo` / `pm.gov.jo` / `moj.gov.jo` URL is attached **and** the article text is fetched and verified against the official document content; all 204 currently indexed local corpus articles evaluate transparently as `PARTIAL_SOURCE` until direct gazette URLs are linked).
- **Effective Date & Enforceability Tracking (`effective_date_tracker.py`):** Evaluates temporal validity (`IN_FORCE`, `REPEALED`, `PENDING`) and enforceability.
- **Amendment History Reconstruction (`amendment_history.py`):** Reconstructs chronological modifications and superseding instruments.
- **Human-in-the-Loop Legal Sign-Off (`human_validation.py`):** Enables formal legal reviewer approval/rejection (`POST /audit/validate`) before legislative adoption.

---

## 3. Core Platform Workspaces (Frontend Pages)

The React 19 + Vite RTL Arabic application provides six specialized workspaces:

1. **Executive Dashboard (`/` ? `DashboardPage.jsx`):**
   - Displays real-time knowledge graph KPIs (indexed articles, active/amended/repealed counts, total deduplicated relations, and relation type breakdown) alongside quick-access cards for recorded repeals, amendments, and thematic overlaps.
2. **Grounded Legal Q&A (`/ask` ? `AskPage.jsx`):**
   - Answers natural-language Arabic legal questions strictly from indexed Jordanian provisions, showing cited articles, confidence scores, and connected graph dependencies.
3. **AI Legislative Conflict Auditor (`/audit` ? `AuditPage.jsx`):**
   - Reviews draft clauses or uploaded legislative texts against active laws, separating actual deontic conflicts from permissible overlaps and non-conflicting semantic similarity, complete with the four verification panels.
4. **Interactive Legislative Graph (`/graph` ? `GraphPage.jsx`):**
   - Powered by **Cytoscape.js** with color-coded nodes (`active`, `amended`, `repealed`, `draft`) and directed edges (`repeals`, `amends`, `implements`, `references`, `overlaps_with`), supporting relation filtering, isolated-node pruning (`graphVisibility.js`), and multi-hop impact tracing.
5. **Legislative Evolution Timeline (`/timeline` ? `TimelinePage.jsx`):**
   - Visualizes the chronological progression of Jordanian laws and regulations from issuance through subsequent amendments and repeals.
6. **Legislative Impact Simulator ? "What Happens If?" (`/impact` ? `ImpactPage.jsx`):**
   - Simulates proposing an amendment to any article (with one-click presets for high-connectivity articles such as Labor Law Art. 2, Labor Law Art. 78, and Flexible Work Regulation Art. 9), displaying severity counts, Groq executive synthesis, affected provision cards, and a directional propagation map across depth levels 1-3.

---

## 4. System Architecture & Data Flow

```text
+---------------------------------------------------------------------------------------------------+
|                           FRONTEND (React 19 + Vite + Cytoscape.js ? RTL Arabic)                  |
|   [Dashboard]   [GraphRAG Ask]   [Conflict Audit]   [Interactive Graph]   [Timeline]   [Impact]   |
+-------------------------------------------------+-------------------------------------------------+
                                                  | REST / JSON (HTTP)
                                                  v
+---------------------------------------------------------------------------------------------------+
|                                   BACKEND API LAYER (FastAPI)                                     |
|  /graph/*     /ask     /audit & /audit/validate     /impact/simulate     /timeline     /ingest/*  |
+--------------+---------------------+-------------------------------+------------------------------+
               |                     |                               |
               v                     v                               v
+----------------------+  +-----------------------+  +----------------------------------------------+
|  QanoonGraphEngine   |  |  Audit & Impact Core  |  |           AI Ingestion Pipeline              |
|  (graph_engine.py)   |  |  - conflict_analyzer  |  |              (ai_ingest.py)                |
|                      |  |  - impact_simulator   |  |                                              |
| - 3-Tier Extractor   |  |  - source_verifier    |  | - PyMuPDF / pdfplumber / pypdf Extraction    |
| - Label-Level Edge   |  |  - effective_date     |  | - Groq OCR & Arabic Encoding Restoration     |
|   Deduplication      |  |  - amendment_history  |  | - Article Segmentation & 384-D Indexing      |
| - BFS Impact Tracer  |  |  - human_validation   |  +----------------------------------------------+
+----------+-----------+  +-----------+-----------+                         |
           |                          |                                     |
           +--------------------------+-------------------------------------+
                                      |
                                      v
+---------------------------------------------------------------------------------------------------+
|                              STRUCTURED CORPUS & VECTOR STORE (/data)                             |
|        legislations.json (204 Articles)                 embeddings_index.json (384-D)             |
+---------------------------------------------------------------------------------------------------+
```

---

## 5. Three-Tier Knowledge Graph Construction Pipeline

Implemented in `backend/graph_engine.py`, the graph builder constructs nodes and deduplicated directed edges in three stages:

1. **Tier 1 ? Explicit Structural & Hierarchical Links (`implements`):**
   - Maps executive instruments (regulations and instructions) to the specific articles of the primary statute under which they were issued (e.g., linking Flexible Work Regulation No. 44 of 2024 and Occupational Safety regulations to enabling articles in Jordanian Labor Law No. 8 of 1996).
2. **Tier 2 ? Rule-Based Arabic Legal NLP (`repeals`, `amends`, `references`):**
   - Applies curated Arabic legislative regex patterns across article texts to detect explicit abrogations, amendments, and statutory cross-references with verbatim evidence snippets.
3. **Tier 3 ? Cross-Legislation Semantic Similarity (`overlaps_with`):**
   - Computes pairwise cosine similarity across homogenized `384-D` embeddings (`data/embeddings_index.json`) between articles belonging to *different* legislations, enforcing symmetric label-level deduplication so each thematic overlap is recorded once.

---

## 6. Hybrid GraphRAG, Reranking & Deontic Conflict Analysis

### 6.1 Four-Stage Hybrid Retrieval (`/ask`)
1. **Dense `384-D` Retrieval:** Encodes the Arabic legal query and computes cosine similarity against all indexed articles.
2. **Arabic-Aware Lexical Reranking (`reranker.py`):** Normalizes Arabic orthography (alef variants, taa marbuta, diacritics) and boosts exact article/statute matches.
3. **Graph Neighborhood Expansion:** Traverses incoming and outgoing edges (`repeals`, `amends`, `implements`, `references`) so the synthesizer accounts for superseded or amended provisions.
4. **Grounded LLM Synthesis (`llm_client.py`):** Prompts Groq LLM with strict citation constraints to produce a grounded Arabic legal answer.

### 6.2 Deterministic Three-Tier Legal Conflict Analyzer (`conflict_analyzer.py`)
High semantic similarity does **not** imply a legal contradiction. `conflict_analyzer.py` classifies candidate provisions into three explicit tiers:

| Tier | Classification | Legal Criteria | Example Outcome |
| :--- | :--- | :--- | :--- |
| **1** | `ACTUAL_LEGAL_CONFLICT` (`HIGH`) | **Deontic Polarity Clash** (`يجوز` vs `يحظر`/`لا يجوز`), **Unit-Matched Quantitative Discrepancy** (`10 hours` vs `8 hours`), or **Explicit Abrogation** without a *Lex Specialis* exception clause. | Draft permitting hazardous juvenile labor conflicts with Labor Law Art. 75 (`يحظر تشغيل الحدث`). |
| **2** | `OVERLAPPING_PROVISION` (`LOW`/`MEDIUM`) | Shared statutory subject and legal actors with compatible obligations, executive detailing, or valid *Lex Specialis* exception clauses (`مع مراعاة أحكام...`). | Draft detailing written flexible-work schedules complements Flexible Work Regulation No. 44 of 2024 Art. 6. |
| **3** | `SEMANTIC_SIMILARITY_ONLY` (`NONE`) | Shared administrative vocabulary without regulating the same legal act or imposing conflicting obligations. | Draft establishing a digital archiving committee shares administrative terms (`لجنة`) with Safety Committee Reg. No. 33 of 2023 without conflict. |

---

## 7. AI-Assisted PDF Ingestion & Text Restoration

Implemented in `backend/ai_ingest.py`, the ingestion module allows expanding the knowledge base via `POST /ingest/file` or `POST /ingest/text`:
- **Multi-Engine PDF Extraction:** Extracts text sequentially via `PyMuPDF (fitz)`, `pdfplumber`, and `pypdf` for complex Arabic PDF layouts.
- **AI Text Restoration & Indexing:** Uses Groq to repair broken Arabic ligatures/OCR artifacts, segment raw text into individual articles (`المادة 1`, `المادة 2`, ...), infer metadata, generate `384-D` embeddings, and rebuild graph edges automatically.

---

## 8. Knowledge Base Statistics & Automated Benchmarks

### 8.1 Knowledge Graph Corpus Metrics

| Metric | Value | Description |
| :--- | :--- | :--- |
| **Total Indexed Articles (Production Corpus)** | **204** | Clean, deduplicated Jordanian statutory articles in `data/legislations.json` |
| **Connected Graph Nodes (Active Topology)** | **180** | Articles actively linked by at least one legal relation |
| **Total Deduplicated Relations** | **182** | Verified, label-deduplicated legal edges |
| **Thematic Overlaps (`overlaps_with`)** | **122** | Symmetric cross-legislation semantic intersections |
| **Regulatory References (`references`)** | **25** | Explicit statutory cross-references |
| **Executive Implementation (`implements`)** | **22** | Regulation/instruction-to-law enabling links |
| **Repeals (`repeals`)** | **11** | Explicit statutory abrogations/repeals |
| **Amendments (`amends`)** | **2** | Direct legislative modifications |
| **Vector Index Dimensionality** | **384-D** | Homogenized dense semantic embeddings |

### 8.2 Automated 250-Case IR & Reliability Benchmark (`backend/test_system.py`)

| Evaluation Category & Metric | Score | Details |
| :--- | :--- | :--- |
| **Full-Corpus Precision@1 (Hit Rate @1)** | **88.2%** | **180 / 204** Arabic queries (80 semantic paraphrased + 124 full-corpus) ranked the target article #1 |
| **Full-Corpus Recall@3 (Hit Rate @3)** | **96.1%** | **196 / 204** queries retrieved the target article within Top 3 (`100.0%` on clause coverage, `90.0%` on paraphrased queries) |
| **Full-Corpus Recall@5 (Hit Rate @5)** | **97.5%** | **199 / 204** Arabic queries retrieved the target article within Top 5 (`100.0%` on clause coverage, `93.8%` on paraphrased queries) |
| **Mean Reciprocal Rank (MRR)** | **0.918** | Measured across all 204 Arabic statutory queries (`0.991` clause coverage, `0.807` semantic paraphrased) |
| **Graph Edge & Impact Traversal (`n=26`)** | **73.1%** | **19 / 26** propagating repeal/amend/reference impact paths verified (`~6.5 ms` avg; remaining 7 are non-propagating edges) |
| **Out-of-Domain Rejection Guard (`n=20`)** | **90.0%** | **18 / 20** real Arabic non-legal queries passed strict `cosine_similarity < 0.55` & `min_score=2.0` legal-domain guard (`Avg OOD Score: 0.431`) |

### 8.3 Deontic Conflict & Verification Regression Suite (`backend/tests/test_meeiar_suite.py`)
- **Ground-Truth Conflict Benchmark (`benchmark_eval.py`):** `Precision = 1.00`, `Recall = 1.00`, `F1 = 1.00` (`0` False Positives, `0` False Negatives across 40 test cases (30 dev + 10 held-out)).
- **Deontic Negation & OCR Guard:** Verifies `لا يجوز` and OCR-corrupted `ال يجوز` map strictly to `PROHIBITION` without leaking `PERMISSION`.
- **Four-Pillar Verification & Human Sign-Off:** End-to-end verification of `source_verifier`, `effective_date_tracker`, `amendment_history`, and `POST /audit/validate`.
- **Impact Simulator & Edge Deduplication:** Verifies `POST /impact/simulate` multi-hop ripple-effect propagation and guarantees zero duplicate label-level edges across the graph and simulator.

---

## 9. Complete REST API Reference

FastAPI serves interactive Swagger UI at `/docs` and ReDoc at `/redoc`.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Root service metadata and API status |
| `GET` | `/health` | Health check verifying engine readiness and corpus counts |
| `GET` | `/graph/summary` | Aggregate counts of articles, edges, relation types, and statuses |
| `GET` | `/graph` | Full Cytoscape-compatible graph payload (`nodes` and `edges`) |
| `GET` | `/graph/changes` | Deduplicated repealing, amending, and overlapping relations across the corpus |
| `GET` | `/graph/impact/{node_id}` | Multi-hop upstream and downstream impact chain for a specific article |
| `GET` | `/timeline/evolution` | Chronological legislative timeline grouped by issuance year and statute |
| `GET` | `/articles` | Search and filter articles by keyword, legislation title, or status |
| `GET` | `/articles/{identifier}` | Retrieve full text, metadata, and direct relations for a single article |
| `POST` | `/ask` | Grounded Hybrid GraphRAG legal Q&A endpoint |
| `POST` | `/impact/simulate` | Simulate downstream & upstream legislative ripple effects (*"What Happens If?"*) |
| `POST` | `/audit` | AI conflict, overlap & four-pillar verification audit for draft legislative text |
| `POST` | `/audit/validate` | Record formal human legal reviewer sign-off on an audit report |
| `POST` | `/ingest/text` | Ingest raw Arabic legislative text, segment into articles, and update graph |
| `POST` | `/ingest/file` | Upload a PDF legislation file for extraction, AI repair, and indexing |
| `POST` | `/embeddings/rebuild` | Recompute and synchronize `384-D` embeddings across all indexed articles |

---

## 10. Project Directory Structure

```text
Meeiar-qanoon-graph/
|-- backend/                          # FastAPI server, Knowledge Graph engine & verification modules
|   |-- app.py                        # REST API endpoints, CORS middleware & request validation
|   |-- graph_engine.py               # 3-tier Knowledge Graph builder, deduplication & GraphRAG
|   |-- impact_simulator.py           # Pillar 4: "What Happens If?" legislative impact simulator
|   |-- conflict_analyzer.py          # 3-tier Deontic conflict vs. overlap vs. similarity engine
|   |-- source_verifier.py            # Official Jordanian legislative source provenance verifier
|   |-- effective_date_tracker.py     # Temporal enforceability & validity state tracker
|   |-- amendment_history.py          # Chronological amendment history reconstructor
|   |-- human_validation.py           # Human-in-the-loop legal validation & sign-off tracker
|   |-- ai_ingest.py                  # Multi-backend PDF extractor & Groq text restoration
|   |-- llm_client.py                 # Groq LLM API client & 384-D embedding generator
|   |-- reranker.py                   # Arabic-aware hybrid lexical/semantic result reranker
|   |-- benchmark_dataset.json        # 40-case ground-truth deontic conflict benchmark dataset (30 dev + 10 held-out)
|   |-- benchmark_eval.py             # Deterministic & LLM benchmark evaluator
|   |-- benchmark_report.json         # Generated precision/recall/F1 verification report
|   |-- test_system.py                # Automated 250-case IR, graph impact & OOD reliability suite
|   |-- tests/
|   |   +-- test_meeiar_suite.py      # Automated 5-test regression & verification test suite
|   +-- requirements.txt              # Pinned Python dependencies
|-- data/                             # Structured corpus & vector index
|   |-- legislations.json             # 204 structured Jordanian legal articles & metadata
|   |-- embeddings_index.json         # Homogenized 384-D vector embeddings index
|   +-- ingested_files.json           # Registry of processed source documents
+-- frontend/                         # Interactive SPA (React 19 + Vite + Cytoscape.js)
    |-- public/assets/                # Brand assets (maeyar-logo.png)
    |-- index.html                    # RTL Arabic HTML entry point & typography setup
    |-- package.json                  # Frontend dependencies & build scripts
    |-- vite.config.js                # Vite bundler & manual chunk splitting configuration
    +-- src/
        |-- App.jsx                   # Route definitions & layout shell wrapper
        |-- main.jsx                  # React root mount
        |-- components/
        |   |-- audit/                # ConflictAnalysis, SourceVerifier, EffectiveDate, AmendmentHistory, HumanValidation
        |   |-- common/               # Reusable UI primitives (UI.jsx) & legal text formatter (LegalProse.jsx)
        |   |-- layout/               # Navigation sidebar, header & responsive shell (AppShell.jsx)
        |   +-- legislation/          # Interactive article inspection modal (ArticleDetailDialog.jsx)
        |-- config/
        |   |-- auditConflict.js      # Conflict classification helpers & unit tests
        |   +-- relations.js          # Legal relation metadata, color tokens & Arabic explanations
        |-- context/
        |   |-- AppContext.jsx         # Global graph state, active selections & API cache
        |   +-- PageActionsContext.jsx # Contextual header actions per route
        |-- pages/
        |   |-- DashboardPage.jsx      # KPI overview & quick legislative insights (/)
        |   |-- AskPage.jsx            # Hybrid GraphRAG legal Q&A interface (/ask)
        |   |-- AuditPage.jsx          # Legislative draft conflict auditor (/audit)
        |   |-- GraphPage.jsx          # Interactive Cytoscape.js graph explorer (/graph)
        |   |-- TimelinePage.jsx       # Chronological legislative evolution view (/timeline)
        |   +-- ImpactPage.jsx         # "What Happens If?" legislative impact simulator (/impact)
        |-- services/
        |   +-- api.js                # Centralized HTTP client with error handling
        |-- styles/
        |   +-- design-system.css # Custom RTL theme tokens, typography & responsive rules
        +-- utils/
            |-- graphVisibility.js    # Graph filtering & isolated-node pruning utilities
            +-- legalVerification.js  # Frontend verification helpers & unit tests
```

---

## 11. Local Setup, Environment Variables & Testing

### Prerequisites
- **Python 3.12+**
- **Node.js 18+** and **npm**
- A **Groq LLM API Key** (for `/ask`, `/audit`, `/impact/simulate`, and `/ingest/*` synthesis)

### Step 1 ? Backend Setup (FastAPI)

```bash
cd backend
python -m venv .venv

# Activate virtual environment (Windows PowerShell)
.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt
```

Create a `.env` file inside `backend/` with your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Start the FastAPI backend server:

```bash
uvicorn app:app --reload --port 8000
```

### Step 2 ? Run All Automated Test & Benchmark Suites

```bash
# 1. Run the 5-test regression & verification suite (Conflict Benchmark, 4 Pillars, Impact Simulator, Deduplication)
python backend/tests/test_meeiar_suite.py

# 2. Run the 250-case full-corpus IR, Graph Traversal & OOD Guard benchmark
python backend/test_system.py
```

### Step 3 ? Frontend Setup (React + Vite)

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173` in your browser to explore **Ma'yar**.

---

## Benchmark, System Suite & Recent Updates

- **Full-Corpus System Suite (`backend/test_system.py`):** **250 test cases** evaluating Information Retrieval (`IR`), Knowledge Graph traversal, and Out-of-Distribution (`OOD`) guard behavior across the legislative corpus.
- **Expanded Conflict & Classification Benchmark (`backend/benchmark_dataset.json` & `backend/benchmark_report.json`):** **40 deterministic cases** (**30 `dev` cases** `BM-01`–`BM-30` + **10 `held_out` cases** `BM-HO-01`–`BM-HO-10`) covering actual legal conflicts (`ACTUAL_LEGAL_CONFLICT`), overlapping provisions (`OVERLAPPING_PROVISION`), and non-conflicting similarity (`SEMANTIC_SIMILARITY_ONLY`), with full legal reference, source document, and Arabic rationale metadata:

> **Note on Internal vs. External Scope:** The 100% conflict detection score on the internal benchmark reflects evaluation on curated test cases and does not guarantee general accuracy on unseen external phrasings or independent blind test sets.
  - **Expert-Reviewed Cases:** `0 / 40` (pending formal legal expert sign-off; results reflect internal deterministic evaluation rather than certified legal validation).
  - **Evaluation Mode:** `deterministic` (offline rule-based deontic, numeric, and lex-specialis evaluator; LLM mode is supported separately when API keys are configured).
  - **Metrics:** `Precision = 1.0`, `Recall = 1.0`, `F1 Score = 1.0`, `Conflict Detection Accuracy = 1.0`, `Top Classification Accuracy = 0.825` (`30/40`; `0` False Positives, `0` False Negatives — remaining `10` cases are `SEMANTIC_SIMILARITY_ONLY` baselines where `7` out-of-scope administrative clauses return empty retrieval `NONE` and `3` surface lexical overlap as `OVERLAPPING_PROVISION`), and `Legal Reference Match = 65%` (`26/40`).
- **Recent Engine & API Hardening:**
  - Expanded deontic modality detection (`conflict_analyzer.py`) to capture passive/active permission forms (`يُسمح` / `يجوز`) and threshold overruns against mandatory rules.
  - Fixed session registration parameter binding in `/audit` (`backend/app.py`) to eliminate production `HTTP 500` responses and verified end-to-end local production serving (`FastAPI` + `Vite` production preview).

## Author

**Ayham Al-Majali**
B.Sc. in Data Science & Artificial Intelligence — Mutah University
- GitHub: [@ayhamAlmajali](https://github.com/ayhamAlmajali)
- LinkedIn: [Ayham Al-Majali](https://www.linkedin.com/in/ayham-almajali/)

## Current Benchmark & Recent Updates (Meeiar-qanoon-graph)
- **Dataset & Splits:** 40 deterministic evaluation cases (**30 `dev`** + **10 `held_out`**) covering Jordanian Labor Law (Law No. 8 of 1996) and Flexible Work Regulation No. 44 of 2024 alongside general/out-of-scope clauses, without modifying ground-truth dataset labels.
- **Conflict Detection:** **100%** precision, recall, and conflict detection accuracy (`TP=14, TN=26, FP=0, FN=0`).
- **Source Reference Accuracy (`exp/ref-accuracy` refinement):** Improved from **56.67%** to **93.33%** on `dev` (30 cases) and from **90.0%** to **100.0%** on `held_out` (10 cases) by refining explicit article/regulation number extraction, non-law scope handling, and tie-breaking when precomputed semantic scores are absent.
- **Validation Status & Scope Note:** `UNVALIDATED_INTERNAL_BENCHMARK` (`0 / 40` expert-reviewed cases; `expert_validated = False`). The 10-case `held_out` split provides an initial check rather than full external generalization, and formal legal expert sign-off remains a planned next step.
- **Frontend & UI Updates:** Added `/evaluation` (`EvaluationPage.jsx`) and `BenchmarkDashboard.jsx`, simplified UI controls, added safe similarity fallback display so unranked items do not show misleading `0.0%`, and prepared mobile responsive layout refinements (`max-width: 680px`) on `/graph`.
