# Session 1 – Building the MVP (Claude Code, 15 Dec 2026, 10:12–10:25 Almaty time)

Agent: Claude Code, cloud session. **Format:** transcript written out by the agent from its own session at the
end of the day. Prompts are verbatim (Russian, as typed); commands and outputs are the ones actually run, with
long outputs shortened where marked `[...]`. No API keys appear in this stage.

---

**Task given to the agent (English brief, verbatim extract):**

> Topic: AI Study Assistant — web app where students upload lecture PDFs/notes, ask questions answered via a RAG
> pipeline with citations (file + page), and auto-generate practice quizzes. [...] Course hard requirements
> (graded): substantive AI feature with a small evaluation (test set of ~25–30 Q&A with reference answers over a
> sample lecture corpus; measure answer correctness and citation correctness; compare RAG vs no-RAG baseline;
> include results). Repo must contain: README.md, PLAN.md, AGENTS.md or CLAUDE.md, agent-logs/, DECISIONS.md
> (incl. where the agent was wrong), REFLECTION.md template, tests (pytest), no secrets. [...]
> Tech: Python, FastAPI or Streamlit (pick simplest robust), Chroma or FAISS, LLM via any OpenAI-compatible API
> configured by env vars, embeddings preferably local.

**User:** у меня сейчас нет доступа к почте , я могу через тебя сейчас скачать гитхаб и сразу же подсоединить

**Agent:** (answered that GitHub can be connected without e-mail, and started building in the meantime.)

### 1. Read the proposal, check the environment

```
$ curl -sL -o Proposal.pdf https://raw.githubusercontent.com/marizaakmurzina-code/finall_ai/main/Proposal.pdf
$ pdftotext Proposal.pdf - | head
Final Project Proposal — AI Study Assistant
Team: Akmurzina Mariza, Kim Ilana
[...]
5. Data, APIs, and Access
Python, Streamlit, ChromaDB, and an LLM API. [...]
$ python3 --version
Python 3.13.18
$ pip install chromadb streamlit openai python-dotenv pypdf pytest reportlab
chromadb 1.5.9 · onnxruntime 1.32.0 · openai 3.69.1 · pypdf 7.4.0 · reportlab 5.1.3 · streamlit 1.68.0
```

Agent's reasoning: sentence-transformers needs PyTorch (~1 GB). Check whether Chroma's bundled ONNX MiniLM works:

```
$ python -c "from chromadb.utils.embedding_functions import DefaultEmbeddingFunction; ef=DefaultEmbeddingFunction(); v=ef(['hello world','gradient descent']); print(len(v),len(v[0]))"
/root/.cache/chroma/onnx_models/all-MiniLM-L6-v2/onnx.tar.gz: 100%|██████████| 79.3M/79.3M
2 384
```

→ Decision D3: local ONNX all-MiniLM-L6-v2, no PyTorch.

### 2. Code written (in this order)

`study_assistant/config.py`, `pdf_loader.py`, `chunking.py`, `embeddings.py`, `vector_store.py`, `llm.py`,
`prompts.py`, `rag.py`, `quiz.py`, `__init__.py`, `app.py`, then `scripts/make_sample_corpus.py`
(4 lectures × 3 pages, text written by the agent, rendered with reportlab).

```
$ python scripts/make_sample_corpus.py && python -c "<load each PDF, chunk it, print pages and chunk sizes>"
wrote data/sample_lectures/lecture01_intro_ml.pdf [...]
data/sample_lectures/lecture01_intro_ml.pdf [1, 2, 3] 5 [756, 452, 791, 256, 668]
data/sample_lectures/lecture02_linear_models.pdf [1, 2, 3] 5 [706, 221, 768, 252, 772]
data/sample_lectures/lecture03_model_evaluation.pdf [1, 2, 3] 4 [683, 243, 772, 770]
data/sample_lectures/lecture04_neural_networks.pdf [1, 2, 3] 5 [708, 92, 683, 550, 431]
```

Then `eval/questions.jsonl` (30 questions with gold file + page), `study_assistant/evaluation.py`,
`eval/run_eval.py`.

### 3. Retrieval-only evaluation (no LLM key available at this point)

```
$ python eval/run_eval.py --retrieval-only
- Embeddings: `onnx`, chunk size 800, overlap 150, top-k 4
| Metric | All | Course-specific | General |
| hit@1 | 96.7% | 92.3% | 100.0% |
| hit@4 | 100.0% | 100.0% | 100.0% |
| MRR | 0.983 | | |
$ python eval/run_eval.py --retrieval-only --embedding hash
| hit@1 | 70.0% | 53.8% | 82.4% |
| hit@4 | 90.0% | 84.6% | 94.1% |
| MRR | 0.786 | | |
```

### 4. Agent mistake: collection name too short (DECISIONS W1)

Quick script to measure distances used `VectorStore(get_embedder('onnx'), None, 't')`:

```
chromadb.errors.InvalidArgumentError: Validation error: name: Expected a name containing 3-512 characters
from [a-zA-Z0-9._-], starting and ending with a character in [a-zA-Z0-9]. Got: t
```

Fixed by using a longer name. Re-run:

```
best-chunk distance for the 30 test questions (sorted):
[0.31, 0.32, 0.34, 0.35, 0.38, 0.39, 0.39, 0.39, 0.41, 0.41, 0.42, 0.45, 0.46, 0.47, 0.49, 0.5, 0.51, 0.51,
 0.51, 0.52, 0.53, 0.53, 0.53, 0.55, 0.55, 0.58, 0.6, 0.6, 0.66, 0.67]
What is the capital of France? [0.92, 0.93, 0.95, 0.95]
Как приготовить борщ? [0.96, 0.96, 0.97, 0.98]
Что такое градиентный спуск? [0.93, 0.96, 0.97, 0.98] lecture01_intro_ml.pdf, p. 1
Какой процент за финальный проект? [0.93, 0.94, 0.95, 0.95] lecture01_intro_ml.pdf, p. 1
How do I cook pasta? [0.85, 0.87, 0.92, 0.93]
```

Two findings:
- relevant ≤ 0.67, off-topic ≥ 0.85 → `MAX_DISTANCE=0.8` (was 0.75) – Decision D7;
- **Russian questions about topics that are in the lectures look as "off-topic" as borscht** → the default model
  is English-only (DECISIONS W4). Added a `sentence-transformers` backend with a multilingual model.

### 5. Tests, and a second agent mistake (W2)

```
$ python -m pytest -q
.................................                                        [100%]
33 passed in 0.74s
```

Added a Streamlit smoke test with `AppTest.from_file("app.py")`:

```
E   FileNotFoundError: AppTest script not found at /home/user/finall_ai/tests/app.py. Relative paths are
    resolved against the file that calls AppTest.from_file().
1 failed, 33 passed in 1.37s
```

Fixed to `"../app.py"`:

```
34 passed in 1.38s
```

### 6. Plumbing check with a mock server, and a third mistake (W3)

A 20-line fake OpenAI-compatible HTTP server was started on localhost to exercise `llm.py` and the full
`run_eval.py` path without a key (numbers meaningless, files deleted afterwards). `streamlit run app.py`
answered HTTP 200.

```
$ ls eval/results
retrieval_20261215_0517.csv
retrieval_20261215_0517.md
```

Only one pair of files although two runs (onnx, hash) had been made: the second run, started in the same minute,
overwrote the first. Fixed: the run name now contains the embedding backend
(`retrieval_onnx_...`, `retrieval_hash_...`); both runs repeated.

### 7. Documents

README, PLAN, AGENTS, CLAUDE, DECISIONS, REFLECTION template, `.env.example`, `.gitignore`, `requirements.txt`.
Final check before delivery:

```
$ python -m pytest -q
34 passed in 1.94s
$ grep -rniE "sk-[a-z0-9]{10}|api_key\s*=\s*['\"][a-z0-9]" .
tests/conftest.py:32:    return Settings(llm_api_key="test", embedding_backend="hash", chroma_dir="", max_distance=1.5)
```

(the only hit is the dummy key `"test"` in the test fixture.)

**State at the end of this session:** app, tests and retrieval evaluation done; the RAG vs no-RAG evaluation
not run because there was no LLM API key.
