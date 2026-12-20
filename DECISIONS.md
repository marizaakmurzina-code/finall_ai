# DECISIONS

Format: decision · alternatives · why · evidence. Section 2 lists the places where the coding agent was wrong.

## 1. Design decisions

**D1. Streamlit, not FastAPI + JS frontend.** One Python file gives upload, chat, and quiz forms; nobody on the
team has to write frontend code. Trade-off: no public API and limited UI control, which the MVP does not need.

**D2. ChromaDB as the vector store** (alternative: FAISS). Named in the proposal; persists to disk with no extra
code; supports metadata filters, which we use for "search only in this file". FAISS would need our own
metadata and persistence layer.

**D3. Local embeddings: all-MiniLM-L6-v2 through ONNX Runtime** (alternatives: OpenAI embeddings,
sentence-transformers). Indexing costs no API quota and works offline. Chroma already ships this model as ONNX,
so we avoid installing PyTorch (~1 GB). sentence-transformers is kept as an optional backend for
multilingual models (see W4).

**D4. Any OpenAI-compatible LLM configured by env vars** (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`). Each
team member can use OpenRouter free models, OpenAI or Ollama without changing code. No LangChain: the RAG loop
is ~40 lines and easier to explain at the defence.

**D5. Chunks never cross page boundaries; 800 characters with 150 overlap, sentence-aware.** Citations are
`(file, page)`, so a chunk must belong to exactly one page. 800 characters is 2–3 chunks per page on our
lectures, small enough to be specific and large enough to hold a full worked example.

**D6. Numbered sources `[n]` in the prompt, mapped back in code.** The LLM only writes `[1]`, `[2]`; the file
and page come from our metadata, so the model cannot invent a page number. Citations to non-existent numbers
are dropped.

**D7. Refuse when nothing is relevant (cosine distance > 0.8).** Measured on the sample corpus with the ONNX
model: the best chunk for each of the 30 test questions had distance 0.31–0.67; off-topic questions
("capital of France", "how to cook pasta") had ≥ 0.85. 0.8 sits between the two groups. Configurable via
`MAX_DISTANCE`.

**D8. Quiz as JSON with validation.** The LLM returns `{"questions": [...]}`; we strip markdown fences, find
the JSON object if the model added prose, and skip malformed questions (wrong number of options, answer
index out of range) instead of failing the whole quiz.

**D9. Own sample corpus for the evaluation.** We wrote 4 short lectures (12 pages) so we know the gold page of
every answer and there are no copyright issues. 13 of 30 questions are course-specific (grading weights, lab
hyper-parameters, results) to test whether RAG adds value over the model's own knowledge.

**D10. Two answer metrics.** An LLM judge (CORRECT/INCORRECT against the reference) handles paraphrases;
key-fact string matching is deterministic and cheap, so we report both. The judge is a different model
from the answerer (`--judge-model`): answers by qwen3.8-27b, grading by gpt-oss-20b, so a model never grades
its own answers. We hand-checked a sample: RAG answers for Q3, Q13, Q21, Q29 were correct and cited the right
page; the baseline answer to Q30 was reasonable but graded INCORRECT, so the judge is somewhat strict.

**D12. Multilingual embeddings by default** (alternative: keep the English model and document a switch). Our
users study in Russian and Kazakh as well as English. Measured (README, Evaluation 2): the English model finds
the right page for 1 of 10 Russian questions about English lectures; multilingual MiniLM with 400-character
chunks finds 10 of 10 and keeps 96.7% hit@4 on English. Trade-off we accept: on English-only material the
answer-level result is 29/30 instead of 30/30 (27/30 before top-k was raised to 8, see W10). Per-backend defaults live in
`BACKEND_DEFAULTS`; the threshold 0.65 separates relevant questions (best distance ≤ 0.55 for 51 of 52) from
off-topic ones (≥ 0.71). We chose `fastembed` (ONNX) over `sentence-transformers` to avoid PyTorch.

**D13. Answer check after generation** (alternative: trust the citation numbers). A citation only shows which
passage the model pointed at. We add a free numeric check and one extra LLM call that sees only the cited
passages. If the numeric check already fails we skip the LLM call. If the checker API fails the answer is still
shown. Result: 0 false alarms on 30 real answers, 14 of 14 hand-written wrong answers caught; we state in the
README that this set is easy and the check is not a guarantee. Cost: twice as many LLM calls per question,
so it can be reduced with `VERIFY_ANSWERS=numbers`.

**D14. Quiz evaluation with an independent solver plus manual reading.** A different model answers each
generated question from the cited page without seeing the key; agreement with the key means the key is
supported by the page. We also read all 20 questions ourselves, which found a position bias (D15) that the
solver could not see.

**D15. Shuffle quiz options in code.** The writer model put the correct answer second in 14 of 20 questions.
Asking the model to randomise is unreliable, so `generate_quiz` shuffles and moves the key.

**D16. Check the answer against the whole cited page, not the cited chunk.** The student sees a citation as
(file, page), so "supported by the cited page" is the claim we actually make. It also removes false alarms
caused by a fact and its context falling into neighbouring 400-character chunks.

**D17. Quizzes in batches of 3 questions per call** (alternative: raise `max_tokens`). Free tiers limit output
tokens per minute, so a bigger limit is refused outright; small batches stay under it, and a broken batch
costs 3 questions instead of the whole quiz. Price: a 10-question quiz takes 4 calls.

**D18. Translate the question when its language differs from the lectures (16 Dec).** Options considered after
W17: (a) a larger multilingual embedding model (1 GB or more, slow on a student laptop, and it would not be
measured before the deadline); (b) lower the relevance threshold (does not help: the wrong passages were
ranked first); (c) ask the LLM to translate the question into the language of the lectures and search with
both. Chosen (c): one extra LLM call, only for cross-language questions. First version merged both result
lists by smallest distance: gold page first in 9/12, still one miss, because a wrong cross-language match
at 0.53 beat the right same-language match at 0.56. Final version ranks same-language matches (of either
query) before cross-language ones: gold page first 10/12, in top 8 12/12 (before: 7/12 and 11/12). The
same-language sets did not get worse (English gold page first 27/30 as before, Russian 11/12, was 10/12);
on the older cross-language set it is 8/10 instead of 9/10, with the gold page still in the top 8 for all. `QUERY_TRANSLATION=off` switches it off.

**D11. Offline hashing embedder for tests.** Tests must run without internet and API keys. It is much weaker
(hit@1 70% vs 96.7% for MiniLM), which also gave us a second row for the retrieval comparison.

## 2. Where the agent was wrong (and how we found out)

**W1. Invalid Chroma collection name.** The agent used a one-letter collection name (`"t"`) in a quick
check. Chroma 1.x requires 3–512 characters, so it crashed with `InvalidArgumentError`. Fixed by using
longer names (`test-<uuid>`, `eval`).

**W2. Wrong relative path in the Streamlit smoke test.** The agent assumed `AppTest.from_file("app.py")` is
resolved from the working directory; Streamlit resolves it relative to the test file, so the test failed with
`FileNotFoundError`. Fixed to `"../app.py"`.

**W3. Evaluation results overwrote each other.** The run name only contained the time to the minute, so the
hashing-embedder run silently replaced the MiniLM run started in the same minute, and the summary we were about
to report was the wrong model's. Found by checking the file list; fixed by adding the embedding backend to the
file name.

**W4. English-only default embedding model.** The agent first picked all-MiniLM-L6-v2 as the only embedder.
Testing Russian questions ("Что такое градиентный спуск?") against the lectures gave cosine distances 0.93–0.98,
so nothing passed the relevance threshold and the app would answer "not found" to every Russian question.
Added the `sentence-transformers` backend with `paraphrase-multilingual-MiniLM-L12-v2` and documented it in
the README.

**W5. The agent first had no API key.** It ran the retrieval evaluation only and checked the full pipeline
against a local mock server (plumbing only; those numbers were deleted). It then started an evaluation with a
locally downloaded open model; we stopped it because the course evaluation should use the same kind of API
setup the app uses, and gave it a free API key instead (see W7, W8).

**W6. The RAG prompt was taken literally.** The first prompt said "cite it as [n]". In the first end-to-end
check the model answered "...500 iterations were used in Lab 2 [n]." – the letter n instead of a number, so no
citation could be mapped to a page. Fixed by asking for "the number of that source in square brackets, for
example [1] or [2][3]"; the same question then produced "[1]" → `lecture02_linear_models.pdf, p. 2`.

**W7. The first full evaluation run crashed on the free-tier limit.** Groq's free tier allows 100 requests per
day per model; one run needs 120 (30 × RAG, baseline and two judge calls). The run with gpt-oss-120b died at
question 19 with HTTP 429 and, because results were only written at the end, nothing was saved. Fixed by
splitting the load: answers with qwen3.8-27b (60 calls) and judging with gpt-oss-20b (60 calls), with
`--sleep 8` for the tokens-per-minute limit. Possible improvement: write each row to the CSV as soon as it is
ready.

**W8. Google Gemini free tier was not available.** The first key was a Gemini key, but the API answered that
the free tier is not available for the project (billing required), so we switched to Groq.

**W9. The agent's first multilingual setup made English worse and it did not know why.** It switched the model
and kept 800-character chunks: English hit@1 fell from 93% to 67%. Only after listing the model's properties
did it notice "128 input tokens truncation": two thirds of every chunk were being ignored. With 400-character
chunks hit@1 went back to 90%. Lesson: chunk size is a property of the embedding model, not a free constant.

**W10. The agent switched the default without checking answers end to end.** After changing the default to
multilingual it reported retrieval numbers only. The answer-level run then showed 27/30 on English (three "not
found"), because 4 short chunks carry half the context. Top-k was raised to 8 for this backend. The answer-level run could not be repeated
the same day (API quota), so the README carried 27/30 with an explicit note until the re-run on 16 Dec: 29/30
(96.7% by the judge), the remaining miss being a refusal of the very short question "What is one epoch?".

**W11. The LLM judge was wrong once.** It marked the Russian answer "0,62" incorrect against the reference
"0,62 при k = 4". We report both the judge's number (11/12) and the hand-checked one (12/12).

**W12. A script silently wrote an empty README section.** While rewriting the Evaluation section the agent's
edit script read the new text from standard input, which was already consumed, and replaced the section with
nothing. Caught by listing the headings afterwards; the section was rewritten from a file.

**W13. The answer check passed its own evaluation and failed on the first live questions (16 Dec).** Unit tests
used a fake LLM and the evaluation used answers from the easy English set. Eight live questions through the
real pipeline showed: (1) the app crashed with HTTP 429 "output tokens per minute" because the client sent no
`max_tokens` and did not retry; (2) "Lab 6", repeated from the question, was reported as an unsupported number;
(3) a correct "difference of 5 percentage points" was reported as unsupported; (4) after fixing 2 and 3 the LLM
checker still said UNSUPPORTED, because it saw only the cited 400-character chunk while the context was in the
neighbouring chunk. Fixes: `max_tokens` + retry in `llm.py`; numbers from the question and sums/differences
allowed; the check uses the whole cited page and gets the question. Re-measured: 30/30 and 15/15.

**W14. The agent's own fix broke quiz generation.** The new `max_tokens=900` (W13) cut a 10-question quiz in the
middle of the JSON: "LLM did not return JSON". Found an hour later in the live quiz session. Quizzes are now
generated in batches of 3 questions per call, and a failed batch no longer loses the others.

**W15. Two quiz problems nobody had tested for.** With a Russian lecture the quiz came back in English (the
prompt never said which language to use; the first writer model happened to answer in Russian, another one
did not). A topic that is not in the lectures ("French revolution") silently produced a quiz about neural
networks, because topic search had no relevance threshold. Both fixed and covered by tests.

**W16. Quota planning again.** The repeated quiz evaluation returned 17 of 20 questions, and the reason for
the missing batch could not be examined because the writer model's daily quota ended during the session.
A retry for invalid batches was added but is not measured; README says so.

**W17. "Cross-language works, 100%" was wrong (16 Dec).** The agent wrote the 10 Russian questions about the
English lectures itself, and most of them contain a token that is identical in both languages (numbers,
"Lab 2", "Student Pass Predictor", "recall", "dropout"). The embedding model matched those tokens, not the
meaning. The first run of the app on another computer (a Mac) showed it: «Что такое переобучение и как с ним
бороться?» got "could not find", while the English question was answered. A new set of 12 conceptual
questions without shared tokens gave 7/12 for the same code. Lesson: a test set written by the author of the
feature tests what the author already expects; one real user question found more than 10 of our own. The
same Mac run also found three setup problems that no test could show: a white page in Safari 17, `pip`
installing into another Python, and the embedding model stored in a temp folder (README now covers all three).

**Note on the result.** RAG reached 100% on our 30 questions. We treat this as a sign that the test set is
easy (short, clean corpus), not as proof that the app is perfect; a harder test set with longer real lectures
and unanswerable questions is the next step.

_Team: add your own entries here as you work (e.g. a prompt that produced bad quizzes, a wrong citation you
noticed in the demo)._
