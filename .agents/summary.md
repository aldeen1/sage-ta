# SAGE: Semantically-Aware Multi-Stage Retrieval-Augmented Generation Engine

**SAGE** is an automated essay scoring (AES) and adaptive tutoring system proposed as a modular service (microservice) to integrate with institutional Learning Management Systems (LMS) like Moodle. Designed as a solution for managing grading overhead and subjective biases in higher education courses (specifically the "Konsep Pengembangan Perangkat Lunak" or KPPL course at ITS), SAGE ensures academic grading matches institutional standards by dynamically retrieving relevant course rubrics and learning materials to contextualize a Gemini Flash Large Language Model.

---

## 1. System Overview & Objectives
- **Automated Essay Scoring (AES)**: Scores essays dimension-by-dimension based on specific rubrics and provides qualitative feedback.
- **Adaptive Tutoring**: Analyzes student performance to pinpoint weaknesses and recommends targeted learning material for remediation.
- **Academic Risk Prediction**: Identifies students at risk of failure using historical academic records and triggers timely instructor intervention.
- **Human-in-the-Loop Review**: Provides a verification workflow for lecturers and teaching assistants to review, override, and approve grades before sending them to the LMS.
- **Evaluation Targets**:
  - **Quadratic Weighted Kappa (QWK)**: $\ge 0.55$ (moderate-to-substantial agreement with human grading).
  - **RAGAS Metrics**: Faithfulness $> 0.80$ (to avoid hallucinations) and Answer Relevance $> 0.75$.

---

## 2. Technical Stack
- **Frontend / Client**: Next.js (App Router), TypeScript, Vanilla CSS (Premium & Dynamic Design).
- **Backend / Microservice**: Python (FastAPI/Flask) for the RAG and LLM Engine.
- **Database**: PostgreSQL with the `pgvector` extension for structured data and semantic vector embeddings.
- **Generative AI**: Google Gemini Flash via official API.
- **LMS Integration**: Moodle Web Services API (REST).

---

## 3. Architecture & Core Pipelines

```mermaid
graph TD
    A[Moodle LMS / Client] -->|Submit Essay / Sync| B(Next.js Gateway)
    B -->|API Request| C(Python FastAPI Microservice)
    C -->|Vector Chunks| D[(PostgreSQL + pgvector)]
    C -->|Zero-Shot Prompt| E(Gemini Flash API)
    
    subgraph "Multi-Stage RAG Pipeline"
        F[Student Essay/Query] --> G[BERT Sentence Embeddings]
        G --> H[Stage 1: Vector Search]
        H --> I[Stage 2: Cross-Encoder Reranking]
        I --> J[Prompt Context Injection]
    end
```

### 3.1. Ingestion & Preprocessing
*   Course rubrics and learning materials are parsed, chunked, and mapped to vector representation using a sentence encoder (BERT).
*   Vectors are stored in PostgreSQL using `pgvector` with HNSW/IVFFlat indexing.

### 3.2. Multi-Stage RAG Engine
*   **Stage 1 (Dense Retrieval)**: Similarity query using vector search to retrieve relevant chunks.
*   **Stage 2 (Reranking)**: Relevance ranking of retrieved contexts using a cross-encoder model to select the highest-scoring contexts, filtering out values below a defined threshold $T$.

### 3.3. LLM Scoring & Feedback
*   Injects student essay, rubric criteria, and retrieved contexts into a highly structured system prompt.
*   Infers scores per dimension (JSON format) and returns qualitative suggestions.
*   Triggers an audit trail if a grader overrides the automated results.

---

## 4. Functional Specifications (F01 - F10)
*   **F01: Mengelola Rubrik dan Materi Perkuliahan**: Upload and preprocess learning materials and rubrics.
*   **F02: Menetapkan Parameter Penilaian**: Define assignment passing thresholds, rubric weights, and grading criteria.
*   **F03: Memonitor Status Pengumpulan Tugas**: View student submission counts and processing queue status.
*   **F04: Meninjau Hasil Penilaian Otomatis**: Three-panel panel (essay, rubrics, AI results) to approve/verify/modify scores.
*   **F05: Menganalisis Performa Kelas**: Heatmaps and trend-lines showing class mastery of rubric dimensions.
*   **F06: Mengidentifikasi Mahasiswa Berisiko**: Academic risk analyzer marking high/medium/low-risk students.
*   **F07: Merencanakan Intervensi Pembelajaran**: Auto-generate study recommendation guides and intervention emails.
*   **F08: Mengumpulkan Tugas Esai**: Student interface to upload or write essay responses.
*   **F09: Menerima Feedback Penilaian**: Student dashboard showing grades and adaptive suggestions.
*   **F10: Menyediakan Data Mahasiswa dan Enrollmen**: Synchronize course users and enrollments from Moodle.
