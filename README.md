<div align="center">

<img src="frontend/public/assets/maeyar-logo.png" alt="Ma'yar Logo" width="120" />

# Ma'yar (Qanoon Graph)
### Intelligent Jordanian Legislative Knowledge Graph, Deontic Conflict Detection & Hybrid GraphRAG Platform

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
5. [Hybrid GraphRAG, Deontic Conflict Engine & Four-Pillar Verification](#5-hybrid-graphrag-deontic-conflict-engine--four-pillar-verification)
6. [AI-Assisted PDF Ingestion & Text Restoration](#6-ai-assisted-pdf-ingestion--text-restoration)
7. [Knowledge Base Statistics, IR & Conflict Benchmark Results](#7-knowledge-base-statistics-ir--conflict-benchmark-results)
8. [Complete REST API Reference](#8-complete-rest-api-reference)
9. [Project Directory Structure](#9-project-directory-structure)
10. [Local Setup, Environment Variables & Automated Testing](#10-local-setup-environment-variables--automated-testing)

---

## 1. Problem Statement & Vision

Jordanian legislation spans primary laws, executive regulations, ministerial instructions, and judicial decisions published across scattered PDFs and static archives. Legal practitioners and legislative drafters face three persistent challenges:
- **Hidden Cross-Statute Dependencies:** An amendment or repeal in one regulation can silently invalidate or alter provisions in related statutes without clear cross-visibility.
- **Drafting Conflicts:** New legislative drafts risk contradicting or duplicating active statutory provisions.
- **Keyword-Only Search Limitations:** Traditional text search fails to connect conceptually overlapping articles phrased with different Arabic legal terminology.

**Ma'yar (Qanoon Graph)** solves these challenges by transforming static Jordanian legal texts into a structured, queryable **Legal Knowledge Graph** backed by **Hybrid GraphRAG** (combining rule-based Arabic legal NLP, dense `384-D` semantic embeddings, lexical-semantic reranking, deterministic deontic conflict verification, and Groq LLM synthesis).

---

## 2. Core Platform Modules (Frontend Pages)

The React 19 + Vite single-page application provides five specialized workspaces:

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
   - Automatically detects actual deontic conflicts (`ACTUAL_LEGAL_CONFLICT`), compatible overlaps (`OVERLAPPING_PROVISION`), and semantic-only matches (`SEMANTIC_SIMILARITY_ONLY`), accompanied by official source provenance, effective-date enforceability, amendment history, and a human legal sign-off workflow (`POST /audit/validate`).
5. **Legislative Evolution Timeline (`/timeline`)**
   - Visualizes the chronological progression of Jordanian laws, regulations, and instructions, linking parent laws to their subsequent amendments and implementing instruments.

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
|  /graph/*      /ask      /audit      /audit/validate      /timeline      /ingest  |
+---------+-----------------------+-----------------------+-------------------------+
          |                       |                       |
          v                       v                       v
+-------------------+   +-------------------+   +-----------------------------------+
|  QanoonGraphEngine|   | Conflict & 4-Pillar|   |      AI Ingestion Pipeline        |
|  (graph_engine.py)|   | Verification Layer|   |         (ai_ingest.py)            |
|                   |   |                   |   |                                   |
| - 3-Tier Relation |   | - Deontic Analyzer|   | - PyMuPDF / pdfplumber / pypdf    |
|   Extractor       |   | - Source Verifier |   | - Groq OCR/Encoding Repair        |
| - BFS Impact      |   | - Effective Dates |   | - Article Segmentation & Metadata |
|   Chain Traversal |   | - Amendment Hist. |   +-----------------------------------+
| - Hybrid Reranker |   | - Human Sign-Off  |                     |
+---------+---------+   +---------+---------+                     |
          |                       |                               |
          v                       v                               v
+-----------------------------------------------------------------------------------+
|                         STRUCTURED DATA & VECTOR STORE (/data)                    |
|     legislations.json (204 Articles)          embeddings_index.json (384-D)       |
+-----------------------------------------------------------------------------------+
4. Three-Tier Knowledge Graph Construction Pipeline
Implemented in backend/graph_engine.py, the graph builder constructs nodes and directed edges in three deterministic and semantic stages:

Tier 1 ? Explicit Structural & Hierarchical Links (implements)

Maps executive instruments (regulations and instructions) to the specific articles of the primary statute under which they were issued (e.g., linking Flexible Work Regulation No. 44 of 2024 and Occupational Safety regulations to their enabling articles in the Jordanian Labor Law No. 8 of 1996).

Tier 2 ? Rule-Based Arabic Legal NLP (repeals, amends, references)

Applies curated Arabic legislative regex patterns across article text with configurable context windows.

Identifies explicit statutory citations (e.g., "???? ????? ??????...", "???? ??????...", "???? ?????? ??????..."), resolves target article IDs, and extracts verbatim evidence snippets stored on each edge.

Tier 3 ? Cross-Legislation Semantic Similarity (overlaps_with)

Computes pairwise cosine similarity across homogenized 384-D embeddings (data/embeddings_index.json) between articles belonging to different legislations.

Pairs exceeding the high-confidence semantic threshold without an existing explicit link are connected via overlaps_with edges to surface cross-statute thematic intersections.

5. Hybrid GraphRAG, Deontic Conflict Engine & Four-Pillar Verification
5.1 Hybrid Retrieval & Grounded Synthesis (graph_engine.py, reranker.py, llm_client.py)
Query Embedding & Dense Retrieval: Encodes the Arabic query into a 384-D dense vector and computes cosine similarity against all indexed articles.

Lexical & Legal Terminology Scoring (reranker.py): Normalizes Arabic orthography (alef variants, taa marbuta, diacritics) and boosts candidates sharing exact statutory terms, article numbers, or legislative titles.

Graph Neighborhood Expansion: Traverses 1-hop incoming and outgoing edges (repeals, amends, implements, references) from top candidate nodes so the LLM knows whether a retrieved article has been repealed, amended, or supplemented by another regulation.

Grounded LLM Synthesis (llm_client.py): Prompts Groq with strict grounding rules to synthesize an authoritative Arabic legal response citing exact article numbers and legislative statuses without hallucination.

5.2 Legal Conflict Detection vs. Semantic Similarity (conflict_analyzer.py)
High vector similarity between two statutory articles does not imply a legal contradiction. Ma'yar implements a deterministic Deontic & Quantitative Legal Conflict Analyzer (backend/conflict_analyzer.py) integrated into POST /audit with negation-aware deontic guards (???? vs. ?? ???? / ???? / ???) that separates retrieved provisions into three tiers:
Tier,Classification,Legal Criteria,Example Outcome
1,ACTUAL_LEGAL_CONFLICT (HIGH),"Deontic Polarity Clash (???? vs. ????/?? ????), Unit-Matched Quantitative Discrepancy (e.g., 10 hours vs. 8 hours), or Explicit Abrogation without a Lex Specialis exception clause.",Draft permitting hazardous juvenile labor conflicts with Labor Law Art. 75 (???? ????? ???????).
2,OVERLAPPING_PROVISION (LOW/MEDIUM),"Shared statutory subject and legal actors with compatible obligations, executive detailing, or valid Lex Specialis exception clauses (?? ?????? ?????...).",Draft detailing written flexible-work schedules complements Flexible Work Regulation No. 44 of 2024 Art. 6.
3,SEMANTIC_SIMILARITY_ONLY (NONE),General administrative/terminological proximity without regulating the same legal act or imposing conflicting obligations.,Draft establishing a digital archiving committee shares administrative vocabulary (????) with Safety Committee Reg. No. 33 of 2023 without legal overlap.
5.3 Four-Pillar Legal Verification & Human Governance
Every audit response in POST /audit and POST /audit/validate enforces four verification pillars:

Official Source Verification (source_verifier.py): Validates every cited article against official Jordanian legislative metadata (VERIFIED_OFFICIAL) with provenance trace.

Effective Date & Enforceability Tracking (effective_date_tracker.py): Evaluates statutory validity states (IN_FORCE, NOT_YET_IN_FORCE, REPEALED_OR_EXPIRED) and flags non-enforceable provisions.

Amendment History Reconstruction (amendment_history.py): Builds version timelines and amendment event logs across linked statutory articles.

Human Legal Sign-Off (human_validation.py & POST /audit/validate): Tracks reviewer decisions (PENDING_LEGAL_REVIEW, REQUIRES_MANDATORY_REVIEW, APPROVED_BY_LEGAL, REJECTED_BY_LEGAL) with timestamped Arabic audit trails.

6. AI-Assisted PDF Ingestion & Text Restoration
Implemented in backend/ai_ingest.py, the ingestion module allows expanding the knowledge base with new Jordanian laws or regulations via /ingest/file or /ingest/text:

Multi-Engine PDF Extraction: Attempts extraction sequentially via PyMuPDF (fitz), pdfplumber, and pypdf to handle complex Arabic PDF encodings and multi-column layouts.

AI Text Restoration & Structuring: Uses Groq to repair broken Arabic ligatures/OCR artifacts, segment raw legal text into individual articles (?????? 1, ?????? 2, ...), infer metadata (legislation title, type, year, number, status), generate 384-D embeddings, and rebuild graph edges automatically.

7. Knowledge Base Statistics, IR & Conflict Benchmark Results
7.1 Knowledge Graph Corpus Metrics
Metric,Value,Description
Total Indexed Articles (Production Corpus),204,"Clean, deduplicated Jordanian statutory articles in data/legislations.json"
Connected Graph Nodes (Active Topology),180,Articles actively linked by at least one legal relation (24 standalone clauses pruned from visual clutter)
Total Directed Relations,182,Verified & classified legal edges
Thematic Overlaps (overlaps_with),122,Cross-legislation semantic intersections
Regulatory References (references),25,Explicit statutory cross-references
Executive Implementation (implements),22,Regulation/instruction-to-law enabling links
Repeals (repeals),11,Explicit statutory abrogations/repeals
Amendments (amends),2,Direct legislative modifications
Vector Index Dimensionality,384-D,Homogenized dense semantic embeddings
7.2 Automated 250-Case Statistical Reliability & IR Benchmark
Validated via backend/test_system.py across 250 automated test cases spanning 100% of the 204 statutory articles, 26 graph conflict/impact chains, and 20 out-of-domain negative rejection guards:
Evaluation Category & Metric,Score,Details
Full-Corpus Precision@1 (Hit Rate @1),86.8%,177 / 204 queries ranked the exact target article #1
Full-Corpus Recall@3 (Hit Rate @3),98.0%,200 / 204 queries retrieved the target article within Top 3
Full-Corpus Recall@5 (Hit Rate @5),99.5%,203 / 204 queries retrieved the target article within Top 5
Mean Reciprocal Rank (MRR),0.921,Measured across all 204 statutory test queries
Graph Edge & Impact Traversal (n=26),100.0%,26 / 26 repeal/amend/reference chains verified (7.69 ms avg)
Out-of-Domain Rejection Guard (n=20),100.0%,20 / 20 non-labor/unrelated queries properly bounded
Steady-State Search Retrieval Latency,26.9 ms,Average per-query latency across 204 benchmark queries
Graph Engine Cold Boot Time,~152 ms,Full loading and edge construction for 204 articles & 182 edges
7.3 Deontic Conflict Classification Benchmark (n=24 Ground-Truth Cases)
Validated via backend/benchmark_eval.py and guarded against regression in backend/tests/test_meeiar_suite.py across 24 balanced legislative drafting scenarios (8 ACTUAL_LEGAL_CONFLICT, 8 OVERLAPPING_PROVISION, 8 SEMANTIC_SIMILARITY_ONLY):
Metric,Score,Confusion Matrix Breakdown
Precision (ACTUAL_LEGAL_CONFLICT),100.0%,"TP = 8, FP = 0 (zero false conflict alarms)"
Recall (ACTUAL_LEGAL_CONFLICT),100.0%,"TP = 8, FN = 0 (zero missed contradictions)"
F1-Score,100.0%,Balanced precision & recall across all 24 benchmark cases
Deontic Negation Guard,100.0%,Distinguishes ???? (permissive) from ?? ???? / ???? (prohibitive)
8. Complete REST API Reference
FastAPI automatically serves interactive Swagger UI at /docs and ReDoc at /redoc.
Method,Endpoint,Description
GET,/,Root service metadata and API status
GET,/health,Health check verifying engine readiness and corpus counts
GET,/graph/summary,"Aggregate counts of articles, edges, relation types, and statuses"
GET,/graph,Full Cytoscape-compatible graph payload (nodes and edges)
GET,/graph/changes,Filtered list of repealing and amending relations across the corpus
GET,/graph/impact/{node_id},Multi-hop upstream and downstream impact chain for a specific article
GET,/timeline/evolution,Chronological legislative timeline grouped by issuance year and statute
GET,/articles,"Search and filter articles by keyword, legislation title, or status"
GET,/articles/{identifier},"Retrieve full text, metadata, and direct relations for a single article"
POST,/ask,Grounded Hybrid GraphRAG legal Q&A endpoint
POST,/audit,"AI conflict, overlap, and four-pillar verification audit for legislative drafts"
POST,/audit/validate,Record human legal reviewer sign-off (APPROVED_BY_LEGAL / REJECTED_BY_LEGAL)
POST,/ingest/text,"Ingest raw Arabic legislative text, segment into articles, and update graph"
POST,/ingest/file,"Upload a PDF legislation file for extraction, AI repair, and indexing"
POST,/embeddings/rebuild,Recompute and synchronize 384-D embeddings across all indexed articles
9. Project Directory Structure
Meeiar-qanoon-graph/
|-- backend/                      # FastAPI server, Knowledge Graph engine & AI pipeline
|   |-- app.py                    # REST API endpoints, CORS middleware & request validation
|   |-- conflict_analyzer.py      # 3-tier Deontic conflict vs. overlap vs. similarity engine
|   |-- source_verifier.py        # Official legislative provenance & source verification
|   |-- effective_date_tracker.py # Statutory enforceability & effective date state tracker
|   |-- amendment_history.py      # Article version timeline & amendment history builder
|   |-- human_validation.py       # Legal reviewer workflow & audit trail manager
|   |-- graph_engine.py           # 3-tier Knowledge Graph builder, BFS impact tracer & GraphRAG
|   |-- ai_ingest.py              # Multi-backend PDF extractor & Groq text restoration
|   |-- llm_client.py             # Groq API client & 384-D embedding generator
|   |-- reranker.py               # Arabic-aware hybrid lexical/semantic result reranker
|   |-- benchmark_dataset.json    # 24-case ground-truth deontic conflict benchmark dataset
|   |-- benchmark_eval.py         # Precision/Recall/F1 evaluator for conflict detection
|   |-- test_system.py            # Automated 250-case IR, graph impact & OOD benchmark suite
|   |-- tests/
|   |   +-- test_meeiar_suite.py  # Automated regression suite (24-case, negation & 4 pillars)
|   +-- requirements.txt          # Pinned Python dependencies
|-- data/                         # Structured corpus & vector index
|   |-- legislations.json         # 204 structured Jordanian legal articles & metadata
|   |-- embeddings_index.json     # Homogenized 384-D vector embeddings index
|   +-- ingested_files.json       # Registry of processed source documents
+-- frontend/                     # Interactive SPA (React 19 + Vite + Cytoscape.js)
    |-- public/assets/            # Optimized brand assets (maeyar-logo.png)
    |-- index.html                # RTL Arabic HTML entry point & typography setup
    |-- package.json              # Frontend dependencies & build scripts
    |-- vite.config.js            # Vite bundler & manual chunk splitting configuration
    +-- src/
        |-- App.jsx               # Route definitions & layout shell wrapper
        |-- main.jsx              # React root mount
        |-- components/
        |   |-- common/           # Reusable UI primitives (UI.jsx) & legal prose formatter
        |   |-- layout/           # Navigation sidebar, header & responsive shell (AppShell.jsx)
        |   +-- legislation/      # Interactive article inspection modal (ArticleDetailDialog.jsx)
        |-- config/
        |   +-- relations.js      # Legal relation metadata, color tokens & Arabic explanations
        |-- context/
        |   |-- AppContext.jsx         # Global graph state, active selections & API cache
        |   +-- PageActionsContext.jsx # Contextual header actions per route
        |-- pages/
        |   |-- DashboardPage.jsx      # KPI overview & quick legislative insights
        |   |-- GraphPage.jsx          # Interactive Cytoscape.js graph explorer
        |   |-- AskPage.jsx            # Hybrid GraphRAG legal Q&A interface
        |   |-- AuditPage.jsx          # Legislative draft conflict & 4-pillar auditor
        |   +-- TimelinePage.jsx       # Chronological legislative evolution view
        |-- services/
        |   +-- api.js            # Centralized HTTP client with error handling
        |-- styles/
        |   +-- design-system.css # Custom RTL theme tokens, typography & responsive rules
        +-- utils/
            +-- graphVisibility.js # Graph filtering & isolated-node pruning utilities
10. Local Setup, Environment Variables & Automated Testing
Prerequisites
Python 3.11+

Node.js 18+ and npm

A Groq API Key (for /ask, /audit, and /ingest/* LLM synthesis)
Step 1 ? Backend Setup (FastAPI)
cd backend
python -m venv .venv

# Activate virtual environment (Windows PowerShell)
.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt
Create a .env file inside backend/ with your Groq API key:
GROQ_API_KEY=your_groq_api_key_here
Start the FastAPI backend server:

Bash
uvicorn app:app --reload --port 8000
Step 2 ? Run Automated Regression & Benchmark Suites
Bash
# Run the Meeiar conflict, negation guard & four-pillar regression suite
python backend/tests/test_meeiar_suite.py

# Run the 24-case deontic conflict benchmark report
python backend/benchmark_eval.py --mode deterministic

# Run the 250-case IR, graph impact & OOD reliability benchmark
python backend/test_system.py
Step 3 ? Frontend Setup (React + Vite)
Bash
cd frontend
cp .env.example .env
npm install
npm run dev
Open http://localhost:5173 in your browser to explore Ma'yar.

Author
Ayham Al-Majali
B.Sc. in Data Science & Artificial Intelligence ? Mutah University

GitHub: @ayhamAlmajali

LinkedIn: Ayham Al-Majali
