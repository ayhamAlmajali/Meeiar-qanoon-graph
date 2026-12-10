<div align="center">

<img src="frontend/public/assets/maeyar-logo.png" alt="Ma'yar Logo" width="110" />

# Ma'yar (Qanoon Graph)
### Intelligent Jordanian Legislative Knowledge Graph, Conflict Detection & Hybrid GraphRAG Platform

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React_19_+_Vite-61DAFB?style=flat-square&logo=react)](https://react.dev/)
[![Cytoscape.js](https://img.shields.io/badge/Graph-Cytoscape.js-F7B93E?style=flat-square)](https://js.cytoscape.org/)
[![Gemini AI](https://img.shields.io/badge/AI-Google_Gemini_+_Embeddings-4285F4?style=flat-square&logo=google)](https://ai.google.dev/)

</div>

---

## Overview

**Ma'yar (Qanoon Graph)** is an AI-powered legal intelligence platform engineered to structure, analyze, and visualize Jordanian legislation (laws, regulations, instructions, and judicial decisions) as an interactive **Legal Knowledge Graph**.

The platform empowers legal researchers, lawyers, and policymakers to:
- **Automatically Detect Legislative Relations & Conflicts:** Identify `Repeals`, `Amends`, `Implements`, `References`, and cross-legislation thematic `Overlaps With` across statutory articles.
- **Grounded Legal Q&A (Hybrid GraphRAG):** Answer legal inquiries strictly grounded in official legislative texts, tracing graph dependencies and flagging repealed or amended provisions in real time.
- **AI Legislative Audit:** Analyze draft laws or proposed clauses prior to enactment to uncover contradictions, redundancies, or overlaps with active legislation.
- **Legislative Evolution Timeline:** Track chronological amendments, repeals, and regulatory issuance across Jordan's legal framework.

---

## Architecture & Hybrid Graph Pipeline

Ma'yar combines rule-based Arabic legal NLP with dense semantic vector retrieval in a three-tier pipeline:

1. **Tier 1 ? Explicit Structural Links:**
   - Extracts verified hierarchical links between primary statutes and executive instruments (e.g., regulations and instructions issued pursuant to the Jordanian Labor Law).
2. **Tier 2 ? Rule-Based Arabic Legal NLP:**
   - Parses Arabic legislative phrasing using domain-specific regular expressions and context windows to detect explicit cross-references and classify them into `repeals`, `amends`, or `references` with supporting text evidence.
3. **Tier 3 ? Cross-Legislation Semantic Similarity & Reranking:**
   - Computes cosine similarity over homogenized `384-D` embeddings combined with hybrid reranking to uncover implicit thematic overlaps (`overlaps_with`) across distinct statutes.

---

## Knowledge Base & Benchmark Metrics

### 1. Knowledge Graph Statistics

| Metric | Value |
| :--- | :--- |
| **Structured Legal Articles** | **204** clean, indexed articles |
| **Verified Legal Relations** | **182** classified edges |
| **Thematic Overlaps (`overlaps_with`)** | **122** edges |
| **Regulatory References (`references`)** | **25** edges |
| **Executive Implementation (`implements`)** | **22** edges |
| **Repeals (`repeals`)** | **11** edges |
| **Amendments (`amends`)** | **2** edges |

### 2. Automated IR & System Benchmark (30 Legal Queries)
Evaluated via `backend/test_system.py` across **30 diverse legal queries** and the **top 10 highest-degree hub nodes**:

| Performance Metric | Result |
| :--- | :--- |
| **Precision@1 (Hit Rate @1)** | **80.0%** (24 / 30) |
| **Recall@3 (Hit Rate @3)** | **96.7%** (29 / 30) |
| **Recall@5 (Hit Rate @5)** | **96.7%** (29 / 30) |
| **Mean Reciprocal Rank (MRR)** | **0.872** |
| **Warm Search Retrieval Latency** | **~23.0 ms** per query |
| **Impact Chain Traversal Latency** | **7.10 ms** avg across top 10 hub nodes |

---

## Project Structure

```text
Meeiar-qanoon-graph/
|-- backend/                  # FastAPI server, Knowledge Graph engine & AI pipeline
|   |-- app.py                # REST API endpoints (/graph, /ask, /audit, /timeline, /ingest)
|   |-- graph_engine.py       # Knowledge Graph builder, relation extractor & Hybrid GraphRAG
|   |-- ai_ingest.py          # PDF text extraction & AI-assisted text restoration
|   |-- llm_client.py         # Google Gemini client & 384-D embedding generation
|   |-- reranker.py           # Hybrid semantic/lexical result reranker
|   |-- test_system.py        # Automated 30-query IR benchmark & API verification suite
|   +-- requirements.txt      # Python dependencies
|-- data/                     # Structured corpus & vector index
|   |-- legislations.json     # 204 structured Jordanian legal articles & metadata
|   |-- embeddings_index.json # Homogenized 384-D vector embeddings index
|   +-- ingested_files.json   # Registry of processed source documents
+-- frontend/                 # Interactive SPA (React 19 + Vite + Cytoscape.js)
    |-- public/assets/        # Optimized brand assets
    +-- src/
        |-- components/       # Reusable UI components, badges & article detail dialogs
        |-- config/           # Legal relation definitions, colors & Arabic descriptions
        |-- context/          # Global application & page-action contexts
        |-- pages/            # Dashboard, Interactive Graph, Ask, Audit & Timeline views
        |-- services/         # Typed API client layer
        |-- styles/           # Custom RTL design system
        +-- utils/            # Graph visibility & isolated-node filtering helpers
```

---

## Local Setup & Running

### 1. Backend Setup (FastAPI)

```bash
cd backend
python -m venv .venv

# Activate virtual environment (Windows PowerShell)
.venv\\Scripts\\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Configure environment variables in backend/.env
# GEMINI_API_KEY=your_gemini_api_key_here

# Start the API server
uvicorn app:app --reload --port 8000
```

### 2. Run Automated Test & Benchmark Suite

```bash
python backend/test_system.py
```

### 3. Frontend Setup (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Author

**Ayham Al-Majali**  
Data Science & Artificial Intelligence ? Mutah University  
- GitHub: [@ayhamAlmajali](https://github.com/ayhamAlmajali)
- LinkedIn: [Ayham Al-Majali](https://www.linkedin.com/in/ayham-almajali/)
