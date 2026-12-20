# AI Study Assistant

A web app for university students: upload your lecture PDFs or notes, ask questions and get answers
**grounded in your own materials with citations (file + page)**, generate **multiple-choice practice
quizzes** with a review of your mistakes, and get **study notes** of a lecture. Scanned PDFs are read with OCR;
lectures and questions can be in English, Russian or Kazakh.

Final project for the AI course at Narxoz University. Team: Akmurzina Mariza, Kim Ilana (see [Proposal.pdf](Proposal.pdf)).

## What it does

| Feature | How |
|---|---|
| Upload lectures (.pdf, .txt, .md) | Text is extracted page by page with `pypdf`, split into short overlapping chunks that never cross page boundaries |
| Scanned PDFs (OCR) | A page without a text layer is rendered to an image and read with Tesseract (Russian + Kazakh + English); the app tells you which pages were read with OCR, or that Tesseract is not installed |
| Ask questions | Retrieval-augmented generation (RAG): the question is embedded, the most similar chunks (8 by default) are retrieved from ChromaDB and given to the LLM, which must answer only from them and cite `[n]` |
| Citations | Every `[n]` in the answer is mapped back to `file.pdf, p. N`; the retrieved passages can be expanded under each answer |
| "Not in your materials" | If no chunk is close enough (cosine distance above a measured threshold) the app says so instead of letting the LLM guess |
| Answer check | After the answer is written, the app verifies it against the passages it cites: every number in the answer must occur on the cited pages (or come from the question, or be a sum/difference of two numbers there), and a second LLM call must confirm the claims are stated there. Unsupported or uncited answers get a visible warning |
| Russian / Kazakh / English | The default embedding model is multilingual. If some indexed files are in another language than the question, one LLM call translates the question into those languages and every version is searched (Kazakh is told from Russian by its own letters). Measured for all directions between the three languages, see Evaluation 7 |
| Practice quiz | Pick a file and optionally a topic; the LLM writes 4-option questions from the retrieved excerpts as JSON, questions are written in the language of the lecture, in batches of 3 per LLM call; a topic that is not in the lectures is refused instead of producing an unrelated quiz; answer options are shuffled in code; the app checks your answers and shows the source page of each question; the topic may be in another language than the lecture; quiz language: as the lecture, English, Russian or Kazakh |
| What to review after a quiz | Wrong answers are grouped by source page (most mistakes first) with the page text to re-read; **Explain my mistakes** makes one LLM call that explains, from the source page only, why each chosen option is wrong |
| Lecture notes | The **Lecture notes** tab writes 5–8 study-note points per part of a lecture, each with its page; every number in a point must be on that page, otherwise the point gets a warning; notes can be written in another language and downloaded as `.md` |
| Evaluation | 99 questions with reference answers (30 English, 12 Russian, 22 Russian-about-English-lectures, 19 Kazakh, 10 English-about-a-Russian-lecture, 6 Russian/English-about-a-Kazakh-lecture): retrieval, citation and answer correctness, RAG vs no-RAG baseline; plus separate evaluations of the answer check, quiz quality, quiz topics in another language, OCR, lecture notes and mistake explanations (see [Evaluation](#evaluation)) |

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
- **Tesseract** (separate program) with **pytesseract** + **pypdfium2** – OCR of scanned pages (optional)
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

4. Optional, for scanned PDFs: install Tesseract with the Russian and Kazakh language packs.
   macOS: `brew install tesseract tesseract-lang`; Ubuntu: `sudo apt install tesseract-ocr tesseract-ocr-rus
   tesseract-ocr-kaz`; Windows: the installer from <https://github.com/UB-Mannheim/tesseract/wiki> (tick
   Russian and Kazakh under *Additional language data*, and add its folder to PATH). Check with
   `tesseract --list-langs` (must list `eng`, `rus`, `kaz`). Without Tesseract everything else works; a scanned
   page is then skipped with a message. `OCR=off` in `.env` switches OCR off.

5. Run the app:

   ```bash
   python3 -m streamlit run app.py
   ```

   The browser opens at <http://localhost:8501>. **Use Chrome, Firefox or Edge.** In Safari 17 the page stays
   white: the current Streamlit calls a JavaScript function that old Safari does not have (seen with
   Streamlit 1.68 and Safari 17.6; a newer Safari should work, we did not test it). Click **Load sample lectures** (6 lectures: 4 English, 1 Russian, 1 Kazakh), or upload your own PDFs, and
   ask e.g. *"What learning rate was used in Lab 2?"*, open the **Practice quiz** tab or the **Lecture notes**
   tab. Scanned copies for trying OCR are in `data/sample_scans/`.

The first run downloads the embedding model (~220 MB) from Hugging Face into
`~/.cache/study_assistant/fastembed` (change with `EMBEDDING_CACHE_DIR`), so it is downloaded only once. The
index is stored in `storage/chroma` (ignored by git).

**Free Groq key: 100 requests per day per model.** One question costs 1 call, plus 1 for the answer check
(`VERIFY_ANSWERS=llm`), plus 1 if the question is translated (see below); a 10-question quiz costs 4 (plus 1
for a topic in another language), *Explain my mistakes* 1, lecture notes 1 per ~6000 characters of lecture. For a
demo on a free key set `VERIFY_ANSWERS=numbers`. When the day's quota is used up the app shows error 429:
switch `LLM_MODEL` to another model (each has its own quota, e.g. `openai/gpt-oss-120b`) or wait.

### Languages and embedding models

| `EMBEDDING_BACKEND` | Model | Use when | Chunk size / overlap / threshold / chunks retrieved |
|---|---|---|---|
| `multilingual` (default) | paraphrase-multilingual-MiniLM-L12-v2 | lectures or questions in Russian or Kazakh, or mixed | 400 / 80 / 0.65 / 8 |
| `onnx` | all-MiniLM-L6-v2 | everything is in English (slightly better retrieval there) | 800 / 150 / 0.8 / 4 |

The settings in the last column are applied automatically (measured, see DECISIONS D7, D12). After changing
the backend click **Clear all** and index again: vectors from different models are not compatible.
Russian and Kazakh were evaluated on one lecture each (Evaluation 6 and 7); the model is clearly weaker in
Kazakh than in Russian.

**Question in another language than the lectures** (a Russian question about English slides, a Kazakh
question when Russian and English lectures are indexed, ...): if any file in scope is in another language
than the question, the app asks the LLM to translate the question into those languages (one call, JSON with
all of them) and searches with every version (`QUERY_TRANSLATION=auto`; `off` disables it). Each passage is
ranked by its distance to the question in the passage's own language. The embedding model alone is not
enough for this, see Evaluation sections 6 and 7. If all your lectures are in the language you ask in, no
extra call is made.

### Answer check

`VERIFY_ANSWERS=llm` (default) costs one extra LLM call per question. Use `numbers` for the free numeric
check only, or `off`. The check lowers the risk of a hallucinated answer but does not remove it (see results).

## Tests

```bash
python3 -m pytest
```

102 tests cover PDF loading (English and Russian), OCR of scanned pages (a real Tesseract run is skipped if
Tesseract is not installed), language detection (English / Russian / Kazakh) and translation into several
languages, lecture notes, quiz feedback, chunking, retrieval, citation mapping, the "not found"
path, the answer-grounding check, the LLM client (max tokens, retry on rate limits), quiz JSON parsing,
batching, off-topic refusal and option shuffling, translation of cross-language questions, configuration defaults, evaluation metrics and two Streamlit
tests (start-up, and quiz → check → what to review → explain mistakes → lecture notes with a fake LLM). They use a fake LLM and an offline hashing embedder, so they need
no API key and no internet.

## Evaluation

All numbers below were produced on 15–18 Dec 2026 with free Groq models; every run has a CSV (per item) and a
Markdown summary in [`eval/results/`](eval/results). Corpus: 4 English lectures
([`data/sample_lectures/`](data/sample_lectures), 12 pages) and 1 Russian lecture
([`data/sample_lectures_ru/`](data/sample_lectures_ru), 3 pages), and since 18 Dec 1 Kazakh lecture
([`data/sample_lectures_kk/`](data/sample_lectures_kk), 2 pages), written by the team and generated by
[`scripts/make_sample_corpus.py`](scripts/make_sample_corpus.py).

| Question set | File | n | What it tests |
|---|---|---|---|
| English | [`eval/questions.jsonl`](eval/questions.jsonl) | 30 | 13 course-specific (grading, lab settings, results) + 17 general ML |
| Russian | [`eval/questions_ru.jsonl`](eval/questions_ru.jsonl) | 12 | Russian questions about the Russian lecture |
| Cross-language | [`eval/questions_ru_crosslingual.jsonl`](eval/questions_ru_crosslingual.jsonl) | 10 | Russian questions about the English lectures |
| Cross-language, conceptual | [`eval/questions_ru_crosslingual_concepts.jsonl`](eval/questions_ru_crosslingual_concepts.jsonl) | 12 | Russian questions with no words shared with the English lectures (added 16 Dec, section 6) |
| Kazakh | [`eval/questions_kk.jsonl`](eval/questions_kk.jsonl) | 19 | Kazakh questions: 7 about the Kazakh lecture, 5 about the Russian one, 7 about English ones (18 Dec, section 7) |
| English → Russian lecture | [`eval/questions_en_over_ru.jsonl`](eval/questions_en_over_ru.jsonl) | 10 | English questions about the Russian lecture (section 7) |
| Russian/English → Kazakh lecture | [`eval/questions_ru_en_over_kk.jsonl`](eval/questions_ru_en_over_kk.jsonl) | 6 | Russian and English questions about the Kazakh lecture (section 7) |

Each question has a reference answer, key facts and the gold source (file + page).

Metrics:

- **Retrieval hit@1 / hit@4, MRR** – is the gold page among the retrieved chunks?
- **Answer correctness** – an LLM judge (a different model from the answerer) compares the answer to the
  reference; **key-fact recall** is a deterministic string-match check reported next to it.
- **Citation correctness** – does the answer cite the gold page, and what share of its citations come from it?
- **Baseline** – the same LLM answering with no retrieved context (no-RAG).
- **Grounding check** and **quiz quality** – separate evaluations, sections 4 and 5; quiz topics in another
  language, OCR, lecture notes and mistake explanations – sections 8 to 11.

```bash
python eval/run_eval.py --retrieval-only                                   # no API key needed
python eval/run_eval.py --embedding onnx --judge-model openai/gpt-oss-20b --sleep 8      # section 1
python eval/run_eval.py --corpus data/sample_lectures data/sample_lectures_ru \
       --questions eval/questions_ru.jsonl --tag ru --no-baseline --judge-model openai/gpt-oss-120b --sleep 8
python eval/run_grounding_eval.py --answers eval/results/full_onnx_20261215_0619.csv --embedding onnx
python eval/run_quiz_eval.py --solver-model openai/gpt-oss-20b --per-lecture 4
# 18 Dec (sections 7-11); all 6 lectures:
python eval/run_eval.py --corpus data/sample_lectures data/sample_lectures_ru data/sample_lectures_kk \
       --questions eval/questions_kk.jsonl --tag kk-translated --no-baseline --judge-model qwen/qwen3.8-27b \
       --translator-model openai/gpt-oss-20b --translation-cache eval/results/translations_multi_gpt-oss-20b.json --sleep 12
python eval/run_quiz_topic_eval.py --translator-model openai/gpt-oss-20b --solver-model qwen/qwen3.8-27b --generate 4
python eval/run_ocr_eval.py                      # no API key needed; needs Tesseract
python eval/run_summary_eval.py --checker-model qwen/qwen3.8-27b
python eval/run_feedback_eval.py --quiz-csv eval/results/quiz_20261216_1126.csv --checker-model qwen/qwen3.8-27b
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

### 7. Kazakh, and every direction between the three languages (18 Dec)

Until 18 Dec Kazakh was not tested at all, nor an English question about the Russian lecture. We added a
2-page Kazakh lecture (time series, with course-specific numbers for a "Lab 8") and 35 questions, and ran
them **before changing any code**, with all 6 lectures indexed. That showed that the 16 Dec translation never
fired for Kazakh (DECISIONS W18), which led to D19. Answers by `openai/gpt-oss-120b`, judge
`qwen/qwen3.8-27b`, translations by `openai/gpt-oss-20b` (another model, to save the answer model's quota).

| Question set | Gold page in top 8, before → after | Key facts in the text shown to the LLM, before → after | Answers correct (judge), after |
|---|---|---|---|
| 19 Kazakh questions (7 about the Kazakh lecture, 12 about Russian/English ones) | 94.7% → **100%** | 68.4% → **78.9%** | **15/19** |
| 10 English questions about the Russian lecture | 100% → 100% | 100% → 100% | **10/10** |
| 6 Russian/English questions about the Kazakh lecture | 83.3% → **100%** | 33.3% → **66.7%** | **3/6** (our reading: 4/6) |

Runs: `retrieval_multilingual_*-before_20261218_11*`, `full_multilingual_kk-translated_20261218_1158`,
`full_multilingual_en-over-ru-translated_20261218_1203`, `full_multilingual_ru-en-over-kk-translated_20261218_1206`.

- English questions about the Russian lecture already worked with the embedding model alone.
- The weak spot is Kazakh text: 5 of the 7 wrong answers (both tables together) are refusals ("not found"):
  the right page was among the 8 retrieved chunks, but not the 400-character chunk with the fact (4 of them
  are details of the Kazakh lab). One wrong answer comes from a wrong translation: «Аңғал болжам» (naive forecast) was
  translated as "fuzzy prediction". One answer ("730 − 60 = 670 days for training, 60 for the test") was
  marked wrong by the judge; we think it is right.
- Price: if your files are in several languages, every question costs one extra LLM call. On the English set
  with the Russian lecture also indexed the gold page is first for 25/30 instead of 27/30 (still 30/30 in
  the top 8, key facts in the shown text 29/30 as before; `retrieval_multilingual_5lectures-translated18dec_20261218_1200`).
  Russian questions: 12/12 first (was 11/12); conceptual Russian→English questions unchanged (10/12).
- The judge reads Kazakh answers; we read all 7 failures by hand, not the 28 passes.

### 8. Quiz topic in another language than the lecture (18 Dec)

14 topics with a known lecture, 11 of them in another language ("градиентный спуск" for an English lecture,
"кездейсоқ орман" for the Russian one, ...). Before: plain search over all files. After: the topic is
translated like a question and the quiz uses only the file of the best match (D21). Run `quiz-topic_20261218_1223`.

| 14 topics, 4 excerpts each | Excerpts from the right lecture | Topics with only the right lecture | Topics with nothing found |
|---|---|---|---|
| Before | 35/47 (74%) | 5 | 1 |
| After | **46/48 (96%)** | **13** | **0** |

Quizzes generated after the change for 4 Russian topics over the English lectures (3 questions each): 3 of 4
quizzes entirely from the right lecture and in its language, 12/12 keys confirmed by the independent solver.
The miss: "обратное распространение ошибки" (backpropagation) gives a quiz from another lecture; the right
passage is at the relevance threshold even for the English translation (same weakness as in section 6).

### 9. Scanned PDFs: OCR (18 Dec)

[`scripts/make_scanned_samples.py`](scripts/make_scanned_samples.py) turns the English, Russian and Kazakh
sample lectures into image-only PDFs in two qualities: **scan** (150 dpi, slight tilt and noise, like a
flatbed scan) and **rough** (100 dpi, 2° tilt, blur, strong JPEG: a bad phone photo). The true text is known,
so OCR can be measured exactly. Run `ocr_20261218_1148` (Tesseract 5.3, `rus+kaz+eng`, no LLM).

| Lecture | Quality | Character error rate | Numbers kept |
|---|---|---|---|
| English (3 pages) | scan | 0.5% | 18/18 |
| Russian (3 pages) | scan | 0.5% | 18/18 |
| Kazakh (2 pages) | scan | 1.1% | 10/10 |
| English | rough | 37.9% | 9/18 |
| Russian | rough | 33.1% | 14/18 |
| Kazakh | rough | 74.1% | 8/10 |

Retrieval with the scans indexed instead of the original PDFs (36 questions about these lectures): gold page
in the top 8 35/36 with the originals, 35/36 with the "scan" copies, **32/36** with the "rough" copies; key
facts in the shown text 31/36, 31/36 and **17/36**. So: a normal scan works as well as a text PDF; a bad photo
loses about half of the facts. Our first test used only the clean scans (DECISIONS W19).

### 10. Lecture notes (18 Dec)

Run `summary_20261218_1232` (notes by `openai/gpt-oss-120b`, checked by `qwen/qwen3.8-27b`), 6 lectures in
their own language plus Russian notes of lecture 1 and Kazakh notes of lecture 2:

| Check | Result |
|---|---|
| Notes produced | 8 of 9 (one empty reply twice, see below) |
| Points citing a page that exists | 41/41 |
| Numbers found on the cited page (code check) | 39/41 (2 false alarms: "teams of 2 or 3", the page says "two or three") |
| Independent checker: point supported by the cited pages | 39/41 (the 2 others were cut off mid-sentence) |
| Control: a statement with a wrong number planted in each checker call | caught 7/7 |
| Facts our evaluation questions ask about that appear in the notes | 63/78 (81%) |

The first version answered in JSON, and 4 of 9 notes failed with broken JSON (W22); the format is now plain
lines. The empty reply and the two cut-off points came from the output-token limit (W23): notes now get
2500 tokens. After the change the two affected lectures were run again: 6 complete points each, every page and number confirmed by the code check (`summary-recheck_20261218_1250`; the independent checker's daily quota was used up, so it did not see these).

### 11. "What to review" and "Explain my mistakes" (18 Dec)

The 17 quiz questions whose key the solver had confirmed (`quiz_20261216_1126`), answered wrongly on purpose.
Run `feedback_20261218_1227`, explanations by `openai/gpt-oss-120b`, checked by `qwen/qwen3.8-27b`.

| Check | Result |
|---|---|
| "What to review" points to the question's source page and shows its text | 17/17 |
| Explanation returned | 17/17 (first run without the repeat on broken JSON: 13/17) |
| Checker: explanation correct and supported by the page | 17/17 |
| Explanation in the language of the question (English or Russian) | 17/17 |

No wrong explanations were planted here, so the checker may be lenient; 17 questions is a small sample.

## Project structure

```
app.py                      Streamlit UI (Ask + Practice quiz tabs)
study_assistant/
  config.py                 settings from environment / .env
  pdf_loader.py             PDF/text -> pages (OCR for pages without text)
  chunking.py               pages -> overlapping chunks (page-aware)
  embeddings.py             ONNX MiniLM / sentence-transformers / hashing embedders
  vector_store.py           ChromaDB wrapper (add, search, filter by file)
  llm.py                    OpenAI-compatible chat client
  prompts.py                all prompts (RAG, baseline, quiz, judge)
  rag.py                    StudyAssistant: ingest, retrieve (translating cross-language questions), answer with citations
  quiz.py                   quiz generation + robust JSON parsing
  feedback.py               after a quiz: what to review + explanations of mistakes
  summary.py                lecture notes with page numbers + numeric check
  grounding.py              is the answer supported by the passages it cites?
  evaluation.py             evaluation metrics
eval/                       question sets, run_eval.py, run_grounding_eval.py, run_quiz_eval.py,
                            run_quiz_topic_eval.py, run_ocr_eval.py, run_summary_eval.py, run_feedback_eval.py, results/
data/sample_lectures/       sample corpus, English (4 PDFs)
data/sample_lectures_ru/    sample corpus, Russian (1 PDF)
data/sample_lectures_kk/    sample corpus, Kazakh (1 PDF)
data/sample_scans/          image-only copies of 3 lectures for the OCR test ("scan" and "rough" quality)
scripts/make_sample_corpus.py, scripts/make_scanned_samples.py
tests/                      pytest suite
PLAN.md  AGENTS.md  CLAUDE.md  DECISIONS.md  REFLECTION.md  agent-logs/
```

## Limitations

- **A question in another language than the lectures is the weakest case**: 10/12 in our Russian→English
  test, and it costs an extra LLM call; with lectures in several languages indexed, *every* question costs
  that call. Without an LLM key (or with `QUERY_TRANSLATION=off`) only 7/12 found the right text.
- **Kazakh is the weakest language** of the three: 15/19 Kazakh questions answered correctly, and only 3/6
  Russian/English questions about the Kazakh lecture (Evaluation 7). The Kazakh lecture and questions were written
  with the help of the agent and should be proof-read by a Kazakh speaker; the "not found" message is
  always in English.
- **OCR**: clean scans are read almost perfectly, a bad phone photo is not (33–74% character errors in our
  test). Only pages with (almost) no text layer go to OCR, so a slide with a typed title and the content as a
  picture is not read. Handwriting and formulas were not tested. OCR needs the Tesseract program.
- **Lecture notes and mistake explanations** are checked for numbers in code; anything else they say is
  checked only in our evaluation, not in the app. The numeric check can raise a false alarm when the page
  writes a number as a word ("two or three").
- **A topic quiz uses one lecture**: with no file chosen, the quiz comes from the file that matches the topic
  best. A topic that spans two lectures gets questions from one of them; to mix lectures, leave the topic
  empty.
- **Answers can still be wrong.** The answer check caught all 14 wrong answers in our test, but those were
  written by us and are fairly obvious; a subtle distortion, or an error where the answerer and the checker
  model make the same mistake, can pass. The warning is advice to read the passage, not a guarantee.
- **Evaluation is small and on our own lectures** (17 clean pages, 99 questions; the newer features were
  measured on 7 to 41 items each, see sections 7–11). Long real courses, slides
  with little text, formulas and tables will score lower.
- Russian and Kazakh were each tested on one short lecture written by us.
- The multilingual model reads only the first 128 tokens of a chunk, which is why chunks are 400 characters.
  On English-only material it is slightly weaker than the English model: 29/30 vs 30/30 in our test (the miss
  is a refusal of a very short question, not a wrong answer). For English-only courses `EMBEDDING_BACKEND=onnx`
  is an option.
- Very short questions ("What is X?") can fall under the relevance threshold and get "not found".
- Quiz questions are mostly recall of a single sentence. Malformed questions or batches are skipped, so a
  quiz can have fewer questions than requested (17 of 20 in our last run). Quizzes were evaluated on 37
  questions only.
- The numeric part of the answer check accepts any number that is a sum or difference of two numbers on the
  cited pages, so a wrong number can pass it by coincidence; then only the LLM check can catch it.
- Free LLM tiers are rate-limited (Groq: 100 requests per day per model and 1000 output tokens per minute
  for some models; our 18 Dec evaluation used up the day's quota of all three models). The answer check doubles the number of calls, and a 10-question quiz takes 4 calls. The
  client retries rate-limit errors twice; when the daily quota is used up the app shows the error.
