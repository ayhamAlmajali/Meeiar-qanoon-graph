<div align="center">

<img src="frontend/public/assets/maeyar-logo.png" alt="Ma'yar Logo" width="120" />

# Ma'yar (Qanoon Graph)
### Intelligent Jordanian Legislative Knowledge Graph, Conflict Detection & Hybrid GraphRAG Platform

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React_19_+_Vite-61DAFB?style=flat-square&logo=react)](https://react.dev/)
[![Cytoscape.js](https://img.shields.io/badge/Graph-Cytoscape.js-F7B93E?style=flat-square)](https://js.cytoscape.org/)
[![Groq AI](https://img.shields.io/badge/AI-Groq_LLM_+_384D_Embeddings-F55036?style=flat-square)](https://groq.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python)](https://www.python.org/)

</div>

---

## Table of Contents
1. [Problem Statement & Vision](#1-problem-statement--vision)
2. [Core Platform Modules (Frontend Pages)](#2-core-platform-modules-frontend-pages)
3. [System Architecture & Data Flow](#3-system-architecture--data-flow)
4. [Three-Tier Knowledge Graph Construction Pipeline](#4-three-tier-knowledge-graph-construction-pipeline)
5. [Hybrid GraphRAG & Reranking Engine](#5-hybrid-graphrag--reranking-engine)
6. [AI-Assisted PDF Ingestion & Text Restoration](#6-ai-assisted-pdf-ingestion--text-restoration)
7. [Knowledge Base Statistics & IR Benchmark Results](#7-knowledge-base-statistics--ir-benchmark-results)
8. [Complete REST API Reference](#8-complete-rest-api-reference)
9. [Project Directory Structure](#9-project-directory-structure)
10. [Local Setup, Environment Variables & Testing](#10-local-setup-environment-variables--testing)

---

## 1. Problem Statement & Vision

Jordanian legislation spans primary laws, executive regulations, ministerial instructions, and judicial decisions published across scattered PDFs and static archives. Legal practitioners and legislative drafters face three persistent challenges:
- **Hidden Cross-Statute Dependencies:** An amendment or repeal in one regulation can silently invalidate or alter provisions in related statutes without clear cross-visibility.
- **Drafting Conflicts:** New legislative drafts risk contradicting or duplicating active statutory provisions.
- **Keyword-Only Search Limitations:** Traditional text search fails to connect conceptually overlapping articles phrased with different Arabic legal terminology.

**Ma'yar (Qanoon Graph)** solves these challenges by transforming static Jordanian legal texts into a structured, queryable **Legal Knowledge Graph** backed by **Hybrid GraphRAG** (combining rule-based Arabic legal NLP, dense `384-D` semantic embeddings, lexical-semantic reranking, and Groq LLM synthesis).

---


## Four-Pillar Legal Vision & Verification Architecture

Ma'yar is structured around **four core legal intelligence pillars**:
1. **Legal Intelligence:** Grounded Arabic legal search & Q&A via Hybrid GraphRAG (`/ask`).
2. **Legislative Graph:** Interactive multi-hop dependency & hierarchy explorer (`/graph`).
3. **Conflict Detection:** Deterministic deontic conflict & overlap auditor with 100% precision/recall across a 24-case ground-truth benchmark (`/audit` & `/audit/validate`).
4. **Legislative Impact Analysis ("What Happens If?"):** Downstream and upstream statutory ripple-effect simulation when a specific article is proposed for amendment.

Every audit response enforces four verification pillars (`source_verifier.py`, `effective_date_tracker.py`, `amendment_history.py`, and `human_validation.py`), guarded by automated regression tests in `backend/tests/test_meeiar_suite.py`.

---

## 2. Core Platform Modules (Frontend Pages)

The React 19 + Vite single-page application provides six specialized workspaces:

1. **Executive Dashboard (`/`)**
   - Displays real-time knowledge graph KPIs (total indexed articles, active/amended/repealed counts, total legal relations, and relation type distribution).
   - Provides quick-access cards to recent legislative changes and high-impact hub articles.
2. **Interactive Legislative Graph (`/graph`)**
   - Powered by **Cytoscape.js** with color-coded nodes (by legal status: `active`, `amended`, `repealed`, `draft`) and directed edges (by relation type: `repeals`, `amends`, `implements`, `references`, `overlaps_with`).
   - Supports dynamic filtering by relation type, legislation title, node search, fullscreen inspection, isolated-node visibility toggles (`graphVisibility.js`), and multi-hop **Impact Chain Tracing** when clicking any node.
3. **Grounded Legal Q&A ? Hybrid GraphRAG (`/ask`)**
   - Enables natural-language Arabic legal queries answered strictly from indexed statutory provisions.
   - Displays cited articles with exact article numbers, legislative titles, legal status badges, confidence/relevance scores, and connected graph dependencies affecting the answer.
4. **AI Legislative Conflict Audit (`/audit`)**
   - Allows lawmakers and legal analysts to paste proposed statutory text or upload draft documents.
   - Automatically detects potential conflicts (`repeals`/`contradicts`), redundancies (`overlaps_with`), and missing references against existing Jordanian legislation, generating a structured legal audit report with actionable recommendations.
5. **Legislative Evolution Timeline (`/timeline`)**
   - Visualizes the chronological progression of Jordanian laws, regulations, and instructions, linking parent laws to their subsequent amendments and implementing instruments.
6. **Legislative Impact Analysis — What Happens If? (`/impact`)**
   - Simulates the downstream and upstream effect of amending a selected legislative provision through `POST /impact/simulate`.
   - Accepts an article number, legislation title, optional proposed amendment text, and propagation depth from 1 to 3 levels.
   - Classifies affected provisions as `CRITICAL_REVIEW`, `HIGH_REVIEW`, or `ADVISORY_REVIEW`, and presents executive metrics, filtered provision cards, and directional propagation paths.
   - Uses optional proposed-amendment analysis to detect `ACTUAL_LEGAL_CONFLICT` findings separately from general legislative relationships.

---

## 3. System Architecture & Data Flow

```text
+-----------------------------------------------------------------------------------+
|                        FRONTEND (React 19 + Vite + Cytoscape.js)                  |
|  [Dashboard]   [Interactive Graph]   [Hybrid GraphRAG Ask]   [Audit]   [Timeline] |
+-----------------------------------------+-----------------------------------------+
                                          | REST / JSON (HTTP)
                                          v
+-----------------------------------------------------------------------------------+
|                           BACKEND API LAYER (FastAPI)                             |
|   /graph/*        /ask        /audit        /timeline/evolution        /ingest/*  |
+---------+-----------------------+-----------------------+-------------------------+
          |                       |                       |
          v                       v                       v
+-------------------+   +-------------------+   +-----------------------------------+
|  QanoonGraphEngine|   |  Hybrid Retriever |   |      AI Ingestion Pipeline        |
|  (graph_engine.py)|   |   & Reranker      |   |         (ai_ingest.py)            |
|                   |   |   (reranker.py)   |   |                                   |
| - 3-Tier Relation |   | - 384-D Dense Emb |   | - PyMuPDF / pdfplumber / pypdf    |
|   Extractor       |   | - Arabic Lexical  |   | - Groq OCR/Encoding Repair      |
| - BFS Impact      |   |   Token Overlap   |   | - Article Segmentation & Metadata |
|   Chain Traversal |   | - Graph Neighbor  |   +-----------------------------------+
+---------+---------+   |   Expansion       |                     |
          |             +---------+---------+                     |
          |                       |                               |
          v                       v                               v
+-----------------------------------------------------------------------------------+
|                         STRUCTURED DATA & VECTOR STORE (/data)                    |
|     legislations.json (204 Articles)          embeddings_index.json (384-D)       |
+-----------------------------------------------------------------------------------+
```

---

## 4. Three-Tier Knowledge Graph Construction Pipeline

Implemented in `backend/graph_engine.py`, the graph builder constructs nodes and directed edges in three deterministic and semantic stages:

1. **Tier 1 ? Explicit Structural & Hierarchical Links (`implements`)**
   - Maps executive instruments (regulations and instructions) to the specific articles of the primary statute under which they were issued (e.g., linking Flexible Work Regulation No. 44 of 2024 and Occupational Safety regulations to their enabling articles in the Jordanian Labor Law No. 8 of 1996).
2. **Tier 2 ? Rule-Based Arabic Legal NLP (`repeals`, `amends`, `references`)**
   - Applies curated Arabic legislative regex patterns across article text with configurable context windows.
   - Identifies explicit statutory citations (e.g., *"????? ????? ??????..."*, *"?????? ??????..."*, *"????? ?????? ??????..."*), resolves target article IDs, and extracts verbatim evidence snippets stored on each edge.
3. **Tier 3 ? Cross-Legislation Semantic Similarity (`overlaps_with`)**
   - Computes pairwise cosine similarity across homogenized `384-D` embeddings (`data/embeddings_index.json`) between articles belonging to *different* legislations.
   - Pairs exceeding the high-confidence semantic threshold without an existing explicit link are connected via `overlaps_with` edges to surface cross-statute thematic intersections.

---

## 5. Hybrid GraphRAG & Reranking Engine

When a user submits a query to `/ask` or `/audit`, `graph_engine.py`, `llm_client.py`, and `reranker.py` execute a four-step retrieval and synthesis workflow:

1. **Query Embedding & Dense Retrieval:** Encodes the Arabic query into a `384-D` dense vector and computes cosine similarity against all indexed articles.
2. **Lexical & Legal Terminology Scoring (`reranker.py`):** Normalizes Arabic orthography (alef variants, taa marbuta, diacritics) and boosts candidates sharing exact statutory terms, article numbers, or legislative titles.
3. **Graph Neighborhood Expansion:** Traverses 1-hop incoming and outgoing edges (`repeals`, `amends`, `implements`, `references`) from top candidate nodes so the LLM knows whether a retrieved article has been repealed, amended, or supplemented by another regulation.
4. **Grounded LLM Synthesis (`llm_client.py`):** Prompts Groq LLM with strict grounding rules to synthesize an authoritative Arabic legal response citing exact article numbers and legislative statuses without hallucination.

---

---

## Legal Conflict Detection vs. Semantic Similarity (`conflict_analyzer.py`)

High vector similarity between two statutory articles does **not** imply a legal contradiction. **Ma'yar** implements a deterministic **Deontic & Quantitative Legal Conflict Analyzer** (`backend/conflict_analyzer.py`) integrated into `POST /audit` that explicitly separates retrieved provisions into three distinct legal tiers with side-by-side clause evidence:

| Tier | Classification | Legal Criteria | Example Outcome |
| :--- | :--- | :--- | :--- |
| **1** | `ACTUAL_LEGAL_CONFLICT` (`HIGH`) | **Deontic Polarity Clash** (`????` vs `????`/`?? ????`), **Unit-Matched Quantitative Discrepancy** (e.g., `10 hours` vs `8 hours`), or **Explicit Abrogation** without a *Lex Specialis* exception clause. | Draft permitting hazardous juvenile labor conflicts with Labor Law Art. 75 (`???? ????? ?????`). |
| **2** | `OVERLAPPING_PROVISION` (`LOW`/`MEDIUM`) | Shared statutory subject and legal actors with compatible obligations, executive detailing, or valid *Lex Specialis* exception clauses (`?? ?????? ?????...`). | Draft detailing written flexible-work schedules complements Flexible Work Regulation No. 44 of 2024 Art. 6. |
| **3** | `SEMANTIC_SIMILARITY_ONLY` (`NONE`) | General administrative/terminological proximity without regulating the same legal act or imposing conflicting obligations. | Draft establishing a digital archiving committee shares administrative vocabulary (`????`) with Safety Committee Reg. No. 33 of 2023 without legal overlap. |

---

## 6. AI-Assisted PDF Ingestion & Text Restoration

Implemented in `backend/ai_ingest.py`, the ingestion module allows expanding the knowledge base with new Jordanian laws or regulations via `/ingest/file` or `/ingest/text`:
- **Multi-Engine PDF Extraction:** Attempts extraction sequentially via `PyMuPDF (fitz)`, `pdfplumber`, and `pypdf` to handle complex Arabic PDF encodings and multi-column layouts.
- **AI Text Restoration & Structuring:** Uses Groq to repair broken Arabic ligatures/OCR artifacts, segment raw legal text into individual articles (`?????? 1`, `?????? 2`, ...), infer metadata (legislation title, type, year, number, status), generate `384-D` embeddings, and rebuild graph edges automatically.

---

## 7. Knowledge Base Statistics & IR Benchmark Results

### 7.1 Knowledge Graph Corpus Metrics

| Metric | Value | Description |
| :--- | :--- | :--- |
| **Total Indexed Articles (Production Corpus)** | **204** | Clean, deduplicated Jordanian statutory articles in `data/legislations.json` |
| **Connected Graph Nodes (Active Topology)** | **180** | Articles actively linked by at least one legal relation (`24` standalone clauses pruned from visual clutter) |
| **Total Directed Relations** | **182** | Verified & classified legal edges |
| **Thematic Overlaps (`overlaps_with`)** | **122** | Cross-legislation semantic intersections |
| **Regulatory References (`references`)** | **25** | Explicit statutory cross-references |
| **Executive Implementation (`implements`)** | **22** | Regulation/instruction-to-law enabling links |
| **Repeals (`repeals`)** | **11** | Explicit statutory abrogations/repeals |
| **Amendments (`amends`)** | **2** | Direct legislative modifications |
| **Vector Index Dimensionality** | **384-D** | Homogenized dense semantic embeddings |

### 7.2 Automated 250-Case Statistical Reliability & IR Benchmark
Validated via `backend/test_system.py` across **250 automated test cases** spanning **100% of the 204 statutory articles**, **26 graph conflict/impact chains**, and **20 out-of-domain negative rejection guards**:

| Evaluation Category & Metric | Score | Details |
| :--- | :--- | :--- |
| **Full-Corpus Precision@1 (Hit Rate @1)** | **86.8%** | **177 / 204** queries ranked the exact target article #1 |
| **Full-Corpus Recall@3 (Hit Rate @3)** | **98.0%** | **200 / 204** queries retrieved the target article within Top 3 |
| **Full-Corpus Recall@5 (Hit Rate @5)** | **99.5%** | **203 / 204** queries retrieved the target article within Top 5 |
| **Mean Reciprocal Rank (MRR)** | **0.921** | Measured across all 204 statutory test queries |
| **Graph Edge & Impact Traversal (`n=26`)** | **100.0%** | **26 / 26** repeal/amend/reference chains verified (`7.69 ms` avg) |
| **Out-of-Domain Rejection Guard (`n=20`)** | **100.0%** | **20 / 20** non-labor/unrelated queries properly bounded |
| **Steady-State Search Retrieval Latency** | **26.9 ms** | Average per-query latency across 204 benchmark queries |
| **Graph Engine Cold Boot Time** | **~152 ms** | Full loading and edge construction for 204 articles & 182 edges |
---

## 8. Complete REST API Reference

FastAPI automatically serves interactive Swagger UI at `/docs` and ReDoc at `/redoc`.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Root service metadata and API status |
| `GET` | `/health` | Health check verifying engine readiness and corpus counts |
| `GET` | `/graph/summary` | Aggregate counts of articles, edges, relation types, and statuses |
| `GET` | `/graph` | Full Cytoscape-compatible graph payload (`nodes` and `edges`) |
| `GET` | `/graph/changes` | Filtered list of repealing and amending relations across the corpus |
| `GET` | `/graph/impact/{node_id}` | Multi-hop upstream and downstream impact chain for a specific article |
| `GET` | `/timeline/evolution` | Chronological legislative timeline grouped by issuance year and statute |
| `GET` | `/articles` | Search and filter articles by keyword, legislation title, or status |
| `GET` | `/articles/{identifier}` | Retrieve full text, metadata, and direct relations for a single article |
| `POST` | `/ask` | Grounded Hybrid GraphRAG legal Q&A endpoint |
| `POST` | `/impact/simulate` | Simulate downstream & upstream legislative ripple effects (*"What Happens If?"*) |
| `POST` | `/audit` | AI conflict & overlap audit for proposed legislative draft text |
| `POST` | `/ingest/text` | Ingest raw Arabic legislative text, segment into articles, and update graph |
| `POST` | `/ingest/file` | Upload a PDF legislation file for extraction, AI repair, and indexing |
| `POST` | `/embeddings/rebuild` | Recompute and synchronize `384-D` embeddings across all indexed articles |

---

## 9. Project Directory Structure

```text
Meeiar-qanoon-graph/
|-- backend/                  # FastAPI server, Knowledge Graph engine & AI pipeline
|   |-- app.py                # REST API endpoints, CORS middleware & request validation
|   |-- impact_simulator.py   # "What Happens If?" legislative amendment ripple-effect simulator
|   |-- conflict_analyzer.py  # 3-tier Deontic conflict vs. overlap vs. similarity engine
|   |-- graph_engine.py       # 3-tier Knowledge Graph builder, BFS impact tracer & GraphRAG
|   |-- ai_ingest.py          # Multi-backend PDF extractor & Groq text restoration
|   |-- llm_client.py         # Groq LLM API client & 384-D embedding generator
|   |-- reranker.py           # Arabic-aware hybrid lexical/semantic result reranker
|   |-- test_system.py        # Automated 250-case IR, graph impact & OOD reliability benchmark suite
|   +-- requirements.txt      # Pinned Python dependencies
|-- data/                     # Structured corpus & vector index
|   |-- legislations.json     # 204 structured Jordanian legal articles & metadata
|   |-- embeddings_index.json # Homogenized 384-D vector embeddings index
|   +-- ingested_files.json   # Registry of processed source documents
+-- frontend/                 # Interactive SPA (React 19 + Vite + Cytoscape.js)
    |-- public/assets/        # Optimized brand assets (maeyar-logo.png)
    |-- index.html            # RTL Arabic HTML entry point & typography setup
    |-- package.json          # Frontend dependencies & build scripts
    |-- vite.config.js        # Vite bundler & manual chunk splitting configuration
    +-- src/
        |-- App.jsx           # Route definitions & layout shell wrapper
        |-- main.jsx          # React root mount
        |-- components/
        |   |-- common/       # Reusable UI primitives (UI.jsx) & legal text formatter (LegalProse.jsx)
        |   |-- layout/       # Navigation sidebar, header & responsive shell (AppShell.jsx)
        |   +-- legislation/  # Interactive article inspection modal (ArticleDetailDialog.jsx)
        |-- config/
        |   +-- relations.js  # Legal relation metadata, color tokens & Arabic explanations
        |-- context/
        |   |-- AppContext.jsx         # Global graph state, active selections & API cache
        |   +-- PageActionsContext.jsx # Contextual header actions per route
        |-- pages/
        |   |-- DashboardPage.jsx      # KPI overview & quick legislative insights
        |   |-- GraphPage.jsx          # Interactive Cytoscape.js graph explorer
        |   |-- AskPage.jsx            # Hybrid GraphRAG legal Q&A interface
        |   |-- AuditPage.jsx          # Legislative draft conflict auditor
        |   |-- TimelinePage.jsx       # Chronological legislative evolution view
        |   +-- ImpactPage.jsx         # Legislative impact simulation and propagation workspace
        |-- services/
        |   +-- api.js        # Centralized HTTP client with error handling
        |-- styles/
        |   +-- design-system.css # Custom RTL theme tokens, typography & responsive rules
        +-- utils/
            +-- graphVisibility.js # Graph filtering & isolated-node pruning utilities
```

---

## 10. Local Setup, Environment Variables & Testing

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** and **npm**
- A **Groq LLM API Key** (for `/ask`, `/audit`, and `/ingest/*` LLM synthesis)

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

### Step 2 ? Run the Automated 250-Case Benchmark & Test Suite

```bash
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

## Author

**Ayham Al-Majali**  
B.Sc. in Data Science & Artificial Intelligence ? Mutah University  
- GitHub: [@ayhamAlmajali](https://github.com/ayhamAlmajali)
- LinkedIn: [Ayham Al-Majali](https://www.linkedin.com/in/ayham-almajali/)
