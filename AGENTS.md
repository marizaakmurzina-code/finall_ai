# AGENTS.md – instructions for coding agents (Claude Code, Codex, etc.)

## Project
AI Study Assistant: Streamlit app, RAG over uploaded lecture PDFs with (file, page) citations, plus
multiple-choice quiz generation with mistake review, lecture notes, OCR for scanned pages, English /
Russian / Kazakh. Python package in `study_assistant/`, UI in `app.py`.

## Commands
- Install: `pip install -r requirements.txt`
- Run app: `streamlit run app.py`
- Tests: `pytest` (must pass with no API key and no internet; use `FakeLLM` and the `hash` embedder)
- Retrieval eval (no key): `python eval/run_eval.py --retrieval-only`
- Full eval (needs key): `python eval/run_eval.py --judge-model <other model> --sleep 8`
- Answer-check eval: `python eval/run_grounding_eval.py --answers eval/results/<full run>.csv --embedding onnx`
- Quiz eval: `python eval/run_quiz_eval.py --solver-model <other model>`
- Newer evals: `eval/run_quiz_topic_eval.py`, `run_ocr_eval.py` (no key, needs Tesseract), `run_summary_eval.py`,
  `run_feedback_eval.py`
- Regenerate scanned samples: `python scripts/make_scanned_samples.py`
- All eval commands with the exact options we used are in README → Evaluation
- Regenerate sample PDFs: `python scripts/make_sample_corpus.py` (then update `eval/questions.jsonl` if page content moved)

## Rules
- Never commit secrets. Config only through environment variables / `.env` (see `.env.example`).
- Keep the LLM provider-agnostic: only use the OpenAI-compatible chat-completions API via `study_assistant/llm.py`.
- All prompts live in `study_assistant/prompts.py`. If you change a prompt, re-run the evaluation and record
  the effect in `DECISIONS.md`.
- Chunk size, overlap, relevance threshold and top-k are per embedding backend (`BACKEND_DEFAULTS` in
  `config.py`) and were measured; do not change them without re-running the retrieval evaluation.
- Never report a number that was not produced by a run saved in `eval/results/`. If a run could not be
  repeated (quota), say so in README.
- Chunks must never cross page boundaries: citations depend on `(source, page)` metadata.
- Do not change `eval/questions.jsonl` to make the numbers look better. Add new questions instead and say so.
- After changing `rag.py`, `grounding.py`, `quiz.py`, `llm.py` or a prompt, run a few real questions and one real
  quiz through the pipeline with a real LLM before reporting it as done: unit tests use a fake LLM and missed
  several bugs (DECISIONS W6, W13–W15).
- Add or update a pytest test for every behaviour change. Tests must not call real APIs.
- Free Groq quota is 100 requests per day per model: plan evaluation runs (count the calls first), reuse
  translation caches (`--translation-cache`), and use a different model for judging/checking.
- Keep functions small and typed; no new heavy dependencies (e.g. PyTorch, LangChain) without a note in
  `DECISIONS.md`.
- After an important agent session, export it into `agent-logs/` (see `agent-logs/README.md`).

## Layout
`config.py` settings · `pdf_loader.py` PDF→pages · `chunking.py` pages→chunks · `embeddings.py` ·
`vector_store.py` Chroma wrapper · `llm.py` · `prompts.py` · `rag.py` QA with citations and translation across
languages · `grounding.py` answer check · `quiz.py` · `feedback.py` quiz mistakes · `summary.py` lecture notes ·
`evaluation.py` metrics · `eval/run_eval.py` CLI.
