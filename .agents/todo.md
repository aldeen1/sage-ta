# SAGE Implementation Todo List

This document outlines the step-by-step implementation plan for SAGE. Since TypeScript is strictly enforced, all front-end and back-end logic written in TS/JS must use strict typings, explicit interfaces, and no `any` types.

---

## Phase 1: Environment & Base Setup
- [x] **1.1. Project Structure Initialization**
  - Initialize the workspace structure based on the FastAPI template.
  - Configure `.gitignore` to exclude build artifacts, environment files (`.env`), and python virtual environments.
- [ ] **1.2. Database Configuration**
  - Setup local PostgreSQL instance and enable the `pgvector` extension.
  - Setup database connection pooling and base configurations.
- [ ] **1.3. Typescript & Build Configuration**
  - Configure strict TS rules (`tsconfig.json`) to prohibit implicit `any` and enforce strict null checks.
- [ ] **1.4. Docker Orchestration**
  - Create `docker-compose.yml` defining services for Next.js, Python FastAPI, and PostgreSQL with pgvector for unified local execution.

---

## Phase 2: Database Schema & Migrations
- [ ] **2.1. Core Relational Schema**
  - Write SQL migrations for:
    - `users`, `roles` (Dosen, Mahasiswa, Asdos/TA).
    - `courses`, `enrollments`.
    - `rubrics`, `rubric_dimensions` (criteria description, max score).
    - `assignments` (deadline, rubric parameters).
    - `submissions` (essay text, status).
    - `grades` (automated score, verified score, feedback, confidence).
    - `academic_risk` (risk category, metrics).
- [ ] **2.2. Vector Chunks Schema**
  - Create the `knowledge_base_chunks` table containing:
    - `id` (UUID).
    - `course_id` (foreign key).
    - `document_name` (source file).
    - `content` (text chunk).
    - `embedding` (vector with dimension matching the sentence encoder, e.g., 768 or 1536).
- [ ] **2.3. Indexes**
  - Implement a vector search index (HNSW or IVFFlat) on the `embedding` column.

---

## Phase 3: Backend RAG & LLM Microservice (Python)
- [ ] **3.1. Document Preprocessing & Ingestion (F01)**
  - Implement PDF/DOCX text extraction library handlers.
  - Implement dynamic semantic chunking strategy.
  - Integrate a sentence embedding model to encode text chunks.
  - Create an ingestion API endpoint to store chunks and embeddings in PostgreSQL.
- [ ] **3.2. Multi-Stage Retrieval Engine (RAG)**
  - Implement vector similarity query logic using Cosine Similarity/Cosine Distance in pgvector.
  - Integrate a Cross-Encoder Reranker model (e.g., HuggingFace model) to compute query-chunk relevance and filter using threshold $T$.
- [ ] **3.3. Gemini API Client & Grading Engine (F04)**
  - Integrate official Google Gen AI SDK utilizing Gemini Flash.
  - Design a structured grading system prompt enclosing essay, rubrics, and reranked context.
  - Enforce JSON schemas on Gemini output to ensure parsable responses containing dimensional scores and qualitative feedbacks.
- [ ] **3.4. Analytics & Risk Prediction Engine (F05, F06, F07)**
  - Write calculation algorithms for class performance summaries and heatmaps.
  - Implement a weighted regression or risk prediction model to determine student academic risk levels based on historical data.
  - Implement adaptive suggestion matching to output study materials for student remediation.

---

## Phase 4: Frontend Web Application (Next.js & TypeScript)
- [ ] **4.1. Design Tokens & Vanilla CSS Baseline**
  - Define custom HSL variables for dark/light themes, sleek card glassmorphism styles, and typography mappings in `index.css`.
  - Design modular layout components.
- [ ] **4.2. Lecturer Management Dashboard (F01, F02, F05)**
  - Create rubric manager page (adding criteria, assigning weight).
  - Develop class analytics panel displaying performant heatmaps and trends per dimension.
- [ ] **4.3. Essay Review Panel / Human-in-the-Loop (F04)**
  - Create a 3-panel split view screen:
    - **Panel 1**: Student Essay response text.
    - **Panel 2**: Assignment Grading Rubric criteria.
    - **Panel 3**: AI grading results (scores, feedback, confidence level, revision/overwrite controls).
  - Implement revision audits showing original vs. modified values.
- [ ] **4.4. Student Dashboard (F08, F09)**
  - Implement assignment submission card supporting file upload and text editor.
  - Design feedback view showing interactive rubric results and adaptive study tips.

---

## Phase 5: Integration & API Synchronization
- [ ] **5.1. Moodle Web Service Connector (F10)**
  - Implement Client for Moodle API to fetch course users, role metadata, and update essay grades in Moodle gradebook via Web Services.
- [ ] **5.2. Next.js API Routes / Middleware**
  - Implement gateway route handlers to proxy requests to the python RAG microservice.
  - Enforce RBAC validation middleware on endpoints to secure lecturer, TA, and student privileges.

---

## Phase 6: Testing & Evaluation
- [ ] **6.1. RAGAS Quality Evaluation**
  - Set up validation pipeline to compute RAGAS Faithfulness and Answer Relevance on a test set.
- [ ] **6.2. Grading Agreement Evaluation (QWK)**
  - Create script calculating Quadratic Weighted Kappa to measure concordance between automated grades and TA/Lecturer overrides.
- [ ] **6.3. API and End-to-End Tests**
  - Implement endpoint testing suites for ingestion, grading, and synching functions.
