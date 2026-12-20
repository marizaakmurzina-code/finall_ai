# PLAN

Written before implementation (15 Dec 2026), based on [Proposal.pdf](Proposal.pdf). Deadline: 19 Dec 2026.

## Goal

A local web app where a student uploads lecture PDFs, asks questions answered from those PDFs with citations
(file + page), and generates practice quizzes. Plus a small, honest evaluation of the AI feature.

## Scope

**MVP (must have)**
1. Upload PDF / txt / md lectures, extract text per page.
2. Chunk, embed locally, store in ChromaDB (persistent between runs).
3. Question answering with RAG; answer cites sources `[n]` mapped to `file, p. N`; refuses when nothing relevant.
4. Quiz generation (multiple choice, 4 options) from a file or topic, with answer checking and source page.
5. Streamlit UI.
6. Evaluation: 30 Q&A with reference answers over a sample corpus; retrieval, answer and citation correctness;
   RAG vs no-RAG baseline.
7. Tests (pytest), README with setup from a clean machine, no secrets in the repo.

**Stretch (only if time is left)**: lecture summaries, study recommendations based on wrong quiz answers,
OCR for scanned PDFs.
*Update 18 Dec: all three were done on the last day, together with a Kazakh lecture and tests of every
direction between English, Russian and Kazakh; results in README, Evaluation 7–11, decisions D19–D23.*

**Out of scope**: user accounts, cloud deployment, fine-tuning.

## Architecture

```
PDF -> pypdf (per page) -> chunker (800 chars, 150 overlap, page-aware)
    -> embeddings (local ONNX MiniLM) -> ChromaDB (cosine)
question -> embed -> top-4 chunks (distance <= threshold) -> prompt with numbered sources -> LLM
         -> answer with [n] -> map [n] to (file, page)
quiz: topic search or random chunks of a file -> LLM returns JSON -> validate -> UI form
```

Key choices (details in DECISIONS.md):
- **Streamlit** instead of FastAPI + frontend: one Python file for the UI, fastest to build and demo.
- **ChromaDB**: named in the proposal, persistent, metadata filters (by file).
- **Local embeddings**: no API quota spent on indexing; works offline.
- **OpenAI-compatible LLM via env vars**: team members can use OpenRouter free models, OpenAI or Ollama
  without code changes.

## Evaluation plan

- Write our own sample lecture corpus (4 lectures x 3 pages) so we know exactly where each answer is and the
  material has no copyright issues. Include course-specific facts (grading, lab settings, results) that a model
  cannot know without the documents, so RAG vs no-RAG shows a real difference.
- 30 questions: ~13 course-specific, ~17 general; each with reference answer, key facts, gold file + page.
- Metrics: retrieval hit@1/hit@k/MRR; answer correctness via LLM judge + key-fact string match; citation of the
  gold page and citation precision; same metrics for a no-RAG baseline.
- Target (from proposal): ≥ 80% answer correctness with RAG.

## Work plan

| Step | Output | Owner |
|---|---|---|
| 1 | Repo skeleton, config, .env.example, .gitignore, PLAN | Mariza |
| 2 | PDF loading, chunking, embeddings, ChromaDB store, retrieval | Mariza |
| 3 | LLM client, prompts, RAG answers with citations, quiz generation | Ilana |
| 4 | Streamlit UI | Ilana |
| 5 | Sample corpus + 30 eval questions + eval script, run evaluation | Mariza |
| 6 | Tests for all modules (pytest) | Ilana |
| 7 | README, AGENTS/CLAUDE, agent-logs | Ilana |
| 8 | DECISIONS, REFLECTION, presentation | both |
| 9 (18 Dec) | OCR, Kazakh lecture and question sets, new evaluation scripts | Mariza |
| 10 (18 Dec) | Lecture notes, quiz feedback, search across languages, UI, tests | Ilana |

## Definition of done

- `pip install -r requirements.txt && streamlit run app.py` works on a clean machine following README.
- `pytest` passes without an API key.
- `eval/results/` contains a full run, and README shows RAG vs baseline numbers.
- Every team member has commits and can explain their module.
