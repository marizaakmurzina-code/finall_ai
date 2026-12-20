# AI Study Assistant

A web app for university students: upload your lecture PDFs or notes, ask questions and get answers
**grounded in your own materials with citations (file + page)**, and generate **multiple-choice practice
quizzes** from the lectures.

Final project for the AI course at Narxoz University. Team: Akmurzina Mariza, Kim Ilana (see [Proposal.pdf](Proposal.pdf)).

## What it does

| Feature | How |
|---|---|
| Upload lectures (.pdf, .txt, .md) | Text is extracted page by page with `pypdf`, split into short overlapping chunks that never cross page boundaries |
| Ask questions | Retrieval-augmented generation (RAG): the question is embedded, the most similar chunks (8 by default) are retrieved from ChromaDB and given to the LLM, which must answer only from them and cite `[n]` |
| Citations | Every `[n]` in the answer is mapped back to `file.pdf, p. N`; the retrieved passages can be expanded under each answer |
| "Not in your materials" | If no chunk is close enough (cosine distance above a measured threshold) the app says so instead of letting the LLM guess |
| Answer check | After the answer is written, the app verifies it against the passages it cites: every number in the answer must occur on the cited pages (or come from the question, or be a sum/difference of two numbers there), and a second LLM call must confirm the claims are stated there. Unsupported or uncited answers get a visible warning |
| Russian / Kazakh / English | The default embedding model is multilingual: Russian lectures work, and you can ask in Russian about English lectures |
| Practice quiz | Pick a file and optionally a topic; the LLM writes 4-option questions from the retrieved excerpts as JSON, questions are written in the language of the lecture, in batches of 3 per LLM call; a topic that is not in the lectures is refused instead of producing an unrelated quiz; answer options are shuffled in code; the app checks your answers and shows the source page of each question |
| Evaluation | 64 questions with reference answers (30 English, 12 Russian, 22 Russian-about-English-lectures): retrieval, citation and answer correctness, RAG vs no-RAG baseline; plus separate evaluations of the answer check and of quiz quality (see [Evaluation](#evaluation)) |

## Tech stack / libraries

- **Python 3.10–3.13**
- **Streamlit** – web UI
- **ChromaDB** – persistent vector database
- **Embeddings** – run locally through ONNX Runtime, no PyTorch, no API quota. Default:
  `paraphrase-multilingual-MiniLM-L12-v2` via **fastembed** (Russian, Kazakh, English). Alternative:
  `all-MiniLM-L6-v2` bundled with ChromaDB (English only)
- **openai** Python SDK – talks to *any* OpenAI-compatible API: Google Gemini, OpenRouter (free models), OpenAI, Groq,
  or Ollama on your own machine
- **pypdf** – PDF text extraction; **reportlab** – generates the sample lecture PDFs
- **pytest** – tests; **python-dotenv** – config from `.env`

## Setup from a clean machine

1. Install **Python 3.10+** (<https://www.python.org/downloads/>, on Windows tick *Add python.exe to PATH*)
   and **Git**.
2. Get the code and create a virtual environment:

   ```bash
   git clone https://github.com/marizaakmurzina-code/finall_ai.git
   cd finall_ai
   python3 -m venv .venv          # Windows: python -m venv .venv
   # Windows:   .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   python3 -m pip install -r requirements.txt
   ```

   Always call pip, Streamlit and pytest as `python3 -m ...` (on Windows `python -m ...`). On a Mac with
   several Python versions a plain `pip install` can put the packages into another Python, and the app then
   fails with `ImportError` (this happened on our first run on a Mac).

3. Configure the LLM:

   ```bash
   cp .env.example .env        # Windows: copy .env.example .env
   ```

   Open `.env` and set `LLM_API_KEY` (and `LLM_BASE_URL` / `LLM_MODEL` if you do not use OpenRouter).
   Options:
   - **OpenRouter (free)**: create a key at <https://openrouter.ai/keys>, pick any model whose name ends in
     `:free` at <https://openrouter.ai/models?max_price=0>.
   - **Google Gemini (free)**: create a key at <https://aistudio.google.com/apikey>, then
     `LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/`, `LLM_MODEL=gemini-2.5-flash`.
   - **Groq (free, used for our evaluation)**: key at <https://console.groq.com/keys>,
     `LLM_BASE_URL=https://api.groq.com/openai/v1`, `LLM_MODEL=qwen/qwen3.8-27b` (free tier: 100 requests/day per model).
   - **OpenAI**: `LLM_BASE_URL=https://api.openai.com/v1`, `LLM_MODEL=gpt-4o-mini`.
   - **Ollama (offline)**: install <https://ollama.com>, run `ollama pull llama3.1`, then
     `LLM_BASE_URL=http://localhost:11434/v1`, `LLM_API_KEY=ollama`, `LLM_MODEL=llama3.1`.

4. Run the app:

   ```bash
   python3 -m streamlit run app.py
   ```

   The browser opens at <http://localhost:8501>. **Use Chrome, Firefox or Edge.** In Safari 17 the page stays
   white: the current Streamlit calls a JavaScript function that old Safari does not have (seen with
   Streamlit 1.68 and Safari 17.6; a newer Safari should work, we did not test it). Click **Load sample lectures** (or upload your own PDFs) and
   ask e.g. *"What learning rate was used in Lab 2?"* or open the **Practice quiz** tab.

The first run downloads the embedding model (~220 MB) from Hugging Face into
`~/.cache/study_assistant/fastembed` (change with `EMBEDDING_CACHE_DIR`), so it is downloaded only once. The
index is stored in `storage/chroma` (ignored by git).

**Free Groq key: 100 requests per day per model.** One question costs 1 call, plus 1 for the answer check
(`VERIFY_ANSWERS=llm`), plus 1 if the question is translated (see below); a 10-question quiz costs 4. For a
demo on a free key set `VERIFY_ANSWERS=numbers`. When the day's quota is used up the app shows error 429:
switch `LLM_MODEL` to another model (each has its own quota, e.g. `openai/gpt-oss-120b`) or wait.

### Languages and embedding models

| `EMBEDDING_BACKEND` | Model | Use when | Chunk size / overlap / threshold / chunks retrieved |
|---|---|---|---|
| `multilingual` (default) | paraphrase-multilingual-MiniLM-L12-v2 | lectures or questions in Russian or Kazakh, or mixed | 400 / 80 / 0.65 / 8 |
| `onnx` | all-MiniLM-L6-v2 | everything is in English (slightly better retrieval there) | 800 / 150 / 0.8 / 4 |

The settings in the last column are applied automatically (measured, see DECISIONS D7, D12). After changing
the backend click **Clear all** and index again: vectors from different models are not compatible.
Kazakh is supported by the model but **was not evaluated**; Russian was (see below).

**Question in another language than the lectures** (a Russian question about English slides, or the other
way round): the app first asks the LLM to translate the question into the language of the lectures and
searches with both versions (`QUERY_TRANSLATION=auto`, one extra LLM call per such question; `off` disables
it). The embedding model alone is not enough for this, see Evaluation section 6.

### Answer check

`VERIFY_ANSWERS=llm` (default) costs one extra LLM call per question. Use `numbers` for the free numeric
check only, or `off`. The check lowers the risk of a hallucinated answer but does not remove it (see results).

## Tests

```bash
python3 -m pytest
```

73 tests cover PDF loading (English and Russian), chunking, retrieval, citation mapping, the "not found"
path, the answer-grounding check, the LLM client (max tokens, retry on rate limits), quiz JSON parsing,
batching, off-topic refusal and option shuffling, translation of cross-language questions, configuration defaults, evaluation metrics and a Streamlit
smoke test. They use a fake LLM and an offline hashing embedder, so they need
no API key and no internet.

## Evaluation

All numbers below were produced on 15 Dec 2026 with free Groq models; every run has a CSV (per item) and a
Markdown summary in [`eval/results/`](eval/results). Corpus: 4 English lectures
([`data/sample_lectures/`](data/sample_lectures), 12 pages) and 1 Russian lecture
([`data/sample_lectures_ru/`](data/sample_lectures_ru), 3 pages), written by the team and generated by
[`scripts/make_sample_corpus.py`](scripts/make_sample_corpus.py).

| Question set | File | n | What it tests |
|---|---|---|---|
| English | [`eval/questions.jsonl`](eval/questions.jsonl) | 30 | 13 course-specific (grading, lab settings, results) + 17 general ML |
| Russian | [`eval/questions_ru.jsonl`](eval/questions_ru.jsonl) | 12 | Russian questions about the Russian lecture |
| Cross-language | [`eval/questions_ru_crosslingual.jsonl`](eval/questions_ru_crosslingual.jsonl) | 10 | Russian questions about the English lectures |
| Cross-language, conceptual | [`eval/questions_ru_crosslingual_concepts.jsonl`](eval/questions_ru_crosslingual_concepts.jsonl) | 12 | Russian questions with no words shared with the English lectures (added 16 Dec, section 6) |

Each question has a reference answer, key facts and the gold source (file + page).

Metrics:

- **Retrieval hit@1 / hit@4, MRR** – is the gold page among the retrieved chunks?
- **Answer correctness** – an LLM judge (a different model from the answerer) compares the answer to the
  reference; **key-fact recall** is a deterministic string-match check reported next to it.
- **Citation correctness** – does the answer cite the gold page, and what share of its citations come from it?
- **Baseline** – the same LLM answering with no retrieved context (no-RAG).
- **Grounding check** and **quiz quality** – separate evaluations, sections 4 and 5.

```bash
python eval/run_eval.py --retrieval-only                                   # no API key needed
python eval/run_eval.py --embedding onnx --judge-model openai/gpt-oss-20b --sleep 8      # section 1
python eval/run_eval.py --corpus data/sample_lectures data/sample_lectures_ru \
       --questions eval/questions_ru.jsonl --tag ru --no-baseline --judge-model openai/gpt-oss-120b --sleep 8
python eval/run_grounding_eval.py --answers eval/results/full_onnx_20261215_0619.csv --embedding onnx
python eval/run_quiz_eval.py --solver-model openai/gpt-oss-20b --per-lecture 4
```

### 1. RAG vs no-RAG baseline (English, 30 questions)

Answers by `qwen/qwen3.8-27b`, judge `openai/gpt-oss-20b`. Embeddings: `onnx` (English model), corpus: the
4 English lectures. Run: `full_onnx_20261215_0619`.

| Metric | RAG | No-RAG baseline |
|---|---|---|
| Answer correctness (LLM judge), all 30 | **100%** | 56.7% |
| Answer correctness, course-specific (13) | **100%** | 7.7% |
| Answer correctness, general (17) | **100%** | 94.1% |
| Key-fact recall (string match) | **100%** | 70.0% |
| Answer cites the gold page | **100%** | n/a |
| Citation precision (cited chunks from the gold page) | **100%** | n/a |

- RAG matters for **course-specific** questions: without the lectures the model refuses or guesses
  (1 of 13 correct, and that one was a calculation it could do itself). On general ML questions the model
  already knows the answers (94%), so RAG mainly adds citations there.
- The proposal target (≥ 80% correctness) is met, but **100% means this test set is easy**: short clean
  pages, one clear answer per question, gold page always retrieved.
- This run used the English embedding model, which was the default at the time. With today's default
  (multilingual) configuration the English result is 29/30, see section 3.

### 2. Retrieval: which embedding model? (all 5 lectures indexed, top-k 4)

| Embeddings | English (30) hit@1 / hit@4 | Russian (12) hit@1 / hit@4 | Russian→English (10) hit@1 / hit@4 |
|---|---|---|---|
| `onnx` all-MiniLM-L6-v2, chunks 800 | **93.3% / 100%** | 66.7% / 100% | **0% / 10%** |
| `multilingual` MiniLM, chunks 800 (first try) | 66.7% / 90.0% | 91.7% / 100% | 50.0% / 70.0% |
| `multilingual` MiniLM, chunks 400 (**default**) | 90.0% / 96.7% | **83.3% / 100%** | **90.0% / 100%** |
| hashing bag-of-words (offline test embedder, English lectures only) | 70.0% / 90.0% | – | – |

- The English model cannot connect a Russian question to an English lecture at all (10% hit@4). It only
  "works" on the Russian lecture because that is the only Russian document in the index.
- The multilingual model was first *worse* on English, because it reads only the first 128 tokens of a
  chunk and our chunks were 800 characters. With 400-character chunks it is close to the English model on
  English and good in both Russian settings, so it became the default (DECISIONS D12).
- Cost of that choice: one English question (Q12) is no longer retrieved.

### 3. Answers with the default configuration (multilingual, chunks 400, 5 lectures)

Answers by `qwen/qwen3.8-27b`. Judges: `openai/gpt-oss-20b` (English), `openai/gpt-oss-120b` (Russian sets).
No baseline in these runs (API quota); the RAG vs no-RAG comparison is section 1.

| Set | Retrieved chunks | Answer correctness (judge) | Key-fact recall | Cites the gold page |
|---|---|---|---|---|
| English (30), first try, 15 Dec | 4 | not judged | 90.0% (27/30) | 90.0% |
| **English (30), current default, 16 Dec** | **8** | **96.7% (29/30)** | 96.7% | 96.7% |
| Russian (12), 15 Dec | 4 | 91.7% (11/12) | 100% | 100% |
| Russian→English (10), 15 Dec | 4 | 100% (biased set, see section 6) | 100% | 100% |

- English, first try: for 3 questions (Q1, Q12, Q28) the app answered "I could not find this in your
  materials". Cause: 4 chunks of 400 characters are half the context that 4 chunks of 800 were. The default
  was raised to **8 retrieved chunks** for the multilingual model and the run repeated the next day
  (`full_multilingual_en-default-k8_20261216_1103`): 29/30. No wrong answers in either run, only refusals.
- The remaining miss, Q28 "What is one epoch?", is refused by the relevance threshold: the question is so
  short that its best chunk has distance 0.77 (threshold 0.65). Raising the threshold to 0.8 would fix it but
  lets 2 of 8 off-topic questions through, so we kept 0.65. A user would get the answer by asking a slightly
  longer question.
- Net cost of the multilingual default on English: 29/30 instead of 30/30 with the English model.
- Russian: the one "incorrect" verdict (Q107, silhouette coefficient) is a **judge error**: the answer
  "0,62" matches the reference "0,62 при k = 4"; checked by hand, 12/12 are correct.
- The Russian sets were run with 4 chunks and not repeated with 8; retrieval for them is 100% in both settings.

### 4. Does the answer check catch unsupported answers?

The check (`study_assistant/grounding.py`): (a) every number in the answer must occur on the cited pages, be
repeated from the question, or be a sum/difference of two numbers there; (b) a second LLM call sees only the
cited pages, the question and the answer and replies SUPPORTED / UNSUPPORTED.

| Run | Checker model | Real correct answers marked supported (should be 30/30) | Hand-written wrong answers caught |
|---|---|---|---|
| `grounding_20261215_1206`, first version | `openai/gpt-oss-20b` | 30 / 30 | 14 / 14 |
| `grounding_20261216_1121`, **current version** | `qwen/qwen3.8-27b` (the answer model, as in the app) | 30 / 30 | 15 / 15 |

Current version by kind of wrong answer:

| Kind | n | Caught by numeric check | Caught by LLM check | Missed |
|---|---|---|---|---|
| wrong number | 6 | 5 | 1 | 0 |
| number swapped with another number from the page | 2 | 0 | 2 | 0 |
| wrong arithmetic | 1 | 1 | 0 | 0 |
| wrong non-numeric fact | 6 | 0 | 6 | 0 |

- Why there are two versions: the first one passed this test but **failed in live use** on 16 Dec. It raised
  false alarms on two correct answers: one repeated "Lab 6" from the question, the other computed "5
  percentage points" from 89% and 84%. It also checked the answer against single 400-character chunks, where
  a fact and its context are often split. The check now uses the whole cited page, allows numbers from the
  question and simple sums/differences, and passes the question to the checker. Both live cases now pass.
- The looser numeric rule has a price: one wrong number that the first version caught numerically now gets
  through the numeric check and is caught only by the LLM call. With `VERIFY_ANSWERS=numbers` it would be missed.
- **Caveat:** the wrong answers ([`eval/grounding_negatives.jsonl`](eval/grounding_negatives.jsonl)) were
  written by us and are clear-cut, and the 30 real answers come from the easy English set. This test did
  not reveal the false alarms that live use did, so it is weaker evidence than the numbers suggest.

### 5. Are generated quizzes correct?

For each of the 5 lectures a 4-question quiz was generated as in the app (`qwen/qwen3.8-27b`). A different
model (`openai/gpt-oss-20b`) then solved each question seeing only the cited lecture page, without the key;
it could also answer "not answerable from this page / ambiguous".

| Check | `quiz_20261215_1212` (first version) | `quiz_20261216_1126` (current: batches, language rule, shuffling) |
|---|---|---|
| Valid questions returned / requested | 20 / 20 | 17 / 20 |
| Structure OK (4 distinct options, source page resolved) | 20 / 20 | 17 / 17 |
| Answer key confirmed by the independent solver | 20 / 20 | 17 / 17 |
| Solver: not answerable / ambiguous | 0 | 0 |
| Manual review: key correct, exactly one correct option | 20 / 20 | 17 / 17 |
| Correct answer in the same position | option 2 in 14 of 20 | spread: 5 / 5 / 0 / 7 |
| Language of questions for the Russian lecture | Russian | Russian |

- Every question that was produced had a correct key in both runs.
- In the second run one batch of 3 questions for lecture 4 came back as invalid JSON and was skipped, so 17
  of 20 were returned. The cause was not examined (the writer model's daily quota ran out). The code now asks
  once more when a batch is invalid; this retry has unit tests but **has not been measured on a real model**.
- Found in live use, not by this evaluation (details in `agent-logs/`, session 7): with another writer model
  (`gpt-oss-120b`) a Russian lecture got English questions; a topic that is not in the lectures produced an
  unrelated quiz; 10 questions in one call were cut off by the output-token limit. All three are fixed and
  were re-checked live with that model.
- Most questions test recall of one sentence. 37 questions is a small sample.

## Project structure

```
app.py                      Streamlit UI (Ask + Practice quiz tabs)
study_assistant/
  config.py                 settings from environment / .env
  pdf_loader.py             PDF/text -> pages
  chunking.py               pages -> overlapping chunks (page-aware)
  embeddings.py             ONNX MiniLM / sentence-transformers / hashing embedders
  vector_store.py           ChromaDB wrapper (add, search, filter by file)
  llm.py                    OpenAI-compatible chat client
  prompts.py                all prompts (RAG, baseline, quiz, judge)
  rag.py                    StudyAssistant: ingest, retrieve (translating cross-language questions), answer with citations
  quiz.py                   quiz generation + robust JSON parsing
  grounding.py              is the answer supported by the passages it cites?
  evaluation.py             evaluation metrics
eval/                       question sets, run_eval.py, run_grounding_eval.py, run_quiz_eval.py, results/
data/sample_lectures/       sample corpus, English (4 PDFs)
data/sample_lectures_ru/    sample corpus, Russian (1 PDF)
scripts/make_sample_corpus.py
tests/                      pytest suite
PLAN.md  AGENTS.md  CLAUDE.md  DECISIONS.md  REFLECTION.md  agent-logs/
```

### 6. Russian questions about English lectures: our first result was too optimistic

The "Russian→English 100%" line in section 3 is true for those 10 questions, but the set was biased. We
wrote it ourselves, and most questions contain a word that is the same in both languages (a number, "Lab 2",
"Student Pass Predictor", "recall", "dropout"). On 16 Dec the app was run on another computer and the plain
question *«Что такое переобучение и как с ним бороться?»* got "I could not find this in your materials",
while the same question in English was answered correctly. We then wrote 12 conceptual Russian questions
with no shared words ([`eval/questions_ru_crosslingual_concepts.jsonl`](eval/questions_ru_crosslingual_concepts.jsonl))
and measured, with all 5 lectures indexed and 8 retrieved chunks:

| 12 conceptual Russian questions, English lectures | Gold page is first | Gold page in top 8 | Retrieved text has all key facts |
|---|---|---|---|
| Embedding model alone (before) | 58.3% (7/12) | 91.7% | 58.3% (7/12) |
| With question translation (now, default) | **83.3% (10/12)** | **100%** | **83.3% (10/12)** |

Answers with translation (`openai/gpt-oss-120b`, judge `openai/gpt-oss-20b`): **10/12 correct**, and
10/12 cite the gold page. Runs: `retrieval_multilingual_ru-concepts-before_20261216_1201`,
`full_multilingual_ru-concepts-translated_20261216_1217`.

- The fix: the LLM translates the question into the language of the lectures; same-language matches are
  ranked before cross-language ones (DECISIONS D18).
- The 2 misses: "Как работает обратное распространение ошибки?" is refused, and the answer about
  regularisation names only L1. In both the right passage has distance 0.64 to 0.68 **even for the English
  translation**, at the 0.65 threshold. Short definition questions are a weakness of this embedding model
  in any language (same cause as Q28 in section 3).
- Not measured: answers on this set *before* the fix (only retrieval was), and the opposite direction
  (English question, Russian lecture).
- The same-language sets did not get worse (retrieval only, both lecture languages indexed): English gold
  page first 90.0% as before, Russian 91.7% (was 83.3%); runs `retrieval_multilingual_en-translated_20261216_1219`
  and `..._ru-translated_20261216_1219`.
- Side effect on the older 10-question set, retrieval only: gold page first 80% (was 90%), in top 8 100%,
  key facts in the retrieved text 100% (`retrieval_multilingual_ru-crosslingual-translated_20261216_1214`).
- The translations made in these runs are saved in `eval/results/translations_gpt-oss-120b.json` and were
  reused between runs (`--translation-cache`) to stay inside the free daily quota.

## Limitations

- **A question in another language than the lectures is the weakest case**: 10/12 in our test, and it costs
  an extra LLM call. Without an LLM key (or with `QUERY_TRANSLATION=off`) only 7/12 found the right text.
  If the index contains lectures in both languages, translation is used only when most of the best matches
  are in the other language. Quiz topics are not translated: write the topic in the language of the lecture.

- **Answers can still be wrong.** The answer check caught all 14 wrong answers in our test, but those were
  written by us and are fairly obvious; a subtle distortion, or an error where the answerer and the checker
  model make the same mistake, can pass. The warning is advice to read the passage, not a guarantee.
- **Evaluation is small and on our own lectures** (15 clean pages, 64 questions). Long real courses, slides
  with little text, formulas and tables will score lower.
- **Kazakh was not tested.** Russian was tested on one lecture (12 questions) and 22 cross-language questions.
- The multilingual model reads only the first 128 tokens of a chunk, which is why chunks are 400 characters.
  On English-only material it is slightly weaker than the English model: 29/30 vs 30/30 in our test (the miss
  is a refusal of a very short question, not a wrong answer). For English-only courses `EMBEDDING_BACKEND=onnx`
  is an option.
- Very short questions ("What is X?") can fall under the relevance threshold and get "not found".
- Scanned PDFs (images without a text layer) are not supported; there is no OCR.
- Quiz questions are mostly recall of a single sentence. Malformed questions or batches are skipped, so a
  quiz can have fewer questions than requested (17 of 20 in our last run). Quizzes were evaluated on 37
  questions only.
- The numeric part of the answer check accepts any number that is a sum or difference of two numbers on the
  cited pages, so a wrong number can pass it by coincidence; then only the LLM check can catch it.
- Free LLM tiers are rate-limited (Groq: 100 requests per day per model and 1000 output tokens per minute
  for some models). The answer check doubles the number of calls, and a 10-question quiz takes 4 calls. The
  client retries rate-limit errors twice; when the daily quota is used up the app shows the error.
