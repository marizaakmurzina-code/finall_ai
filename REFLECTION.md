# REFLECTION

> Template. Each team member writes their own section **in their own words** (about 300–500 words each).
> Delete these instructions before submission.

## Team summary (write together)
**What we built.** AI Study Assistant is a local Streamlit app. A student uploads lectures as PDF (or
txt/md), asks a question and gets an answer with `[n]` citations, which our code turns into "file, p. N".
The student can also generate a multiple-choice quiz where every question shows its source page. Text is
extracted page by page, split into chunks that never cross a page boundary, embedded locally
(multilingual MiniLM through fastembed) and stored in ChromaDB. The LLM is any OpenAI-compatible API; we
used Groq's free tier (Gemini would not work without billing).

Beyond the MVP in `PLAN.md` we added an answer check after generation, translation of the question into
the language of the lectures, a Russian and a Kazakh lecture, quiz generation in batches of 3 questions
with options shuffled in code, and on the last day all three stretch goals: lecture notes with page
numbers, "what to review" and "explain my mistakes" after a quiz, and OCR for scans (Tesseract). 102
pytest tests run without an API key.

**What is weak.** The stretch goals were done late and checked on small sets. Our corpus is 6 short
lectures we wrote ourselves, not a real course. Kazakh is the weakest language (15/19, and Russian and
English questions about the Kazakh lecture only 3/6). OCR loses about half of the facts on a poor phone
photo. Safari 17 shows a white page, so the README says to use Chrome or Firefox.

- Final evaluation numbers
  | What | Result |
|---|---|
| RAG vs no RAG (English, ONNX model) | 100% vs 56.7%; course-specific questions 100% vs 7.7% |
| English, multilingual default, top-k 8 | 29/30 (the miss: a refusal on "What is one epoch?") |
| Russian questions about the Russian lecture | judge 11/12, by hand 12/12 |
| Russian conceptual questions about English lectures | answers 10/12 with translation (before: gold page first 7/12) |
| Answer check | 30/30 real answers passed, 15/15 wrong ones caught |
| Quizzes | 17 of 20 questions returned, all 17 keys correct |

**Which numbers we trust least.** RAG 100%: we wrote both the lectures and the questions, the whole corpus
is about 15 pages, and with top-k 8 the model sees almost half a lecture. Answer check 15/15: we made up the
wrong answers ourselves and they are easy to catch; on live questions the same check immediately gave two
false alarms (W13). The old "cross-language 10/10" was simply not true (W17). To make the tests harder we
would need a real 100–200 page course with tables and scans, questions written by someone who did not write
the code, paraphrased questions with no words shared with the text, and questions whose answer needs two
pages at once.



## Akmurzina Mariza – PDF processing, embeddings, ChromaDB, retrieval, sample corpus, evaluation
My responsibility in this project was the processing of lecture materials, text chunking, embeddings, semantic search, and evaluation of retrieval quality.

The system extracts text from PDF documents page by page and divides it into smaller overlapping fragments called chunks. Each chunk contains information about its source file and page number. The embedding model converts these fragments into numerical vectors, which are stored in ChromaDB. When a student asks a question, the system converts the question into a vector and retrieves relevant fragments using cosine distance.

One technical decision I investigated was the choice of chunk size and overlap. I used Codex in Visual Studio Code to compare chunk sizes of 200, 400, and 800 characters using the existing English evaluation dataset.

The Hit@1 results were 86.7%, 90%, and 66.7%, respectively. We also compared the current overlap of 80 characters with a configuration without overlap. The results supported keeping the existing 400/80 configuration. I learned that larger chunks do not necessarily improve retrieval because the embedding model has an input length limitation.

Another important experiment was investigating Kazakh language support. I asked Codex to analyse the existing implementation, prepare three Kazakh PDF documents, and evaluate semantic search using 15 questions.

All nine PDF pages were successfully processed, and the specific letters of the Kazakh alphabet were preserved. However, retrieval quality was weaker than expected. Hit@1 was only 20%, while Hit@8 reached 93.33%. The MRR score was 0.4195.

These results taught me that finding the correct page somewhere in the retrieved results does not necessarily mean that the most relevant information was selected. I also learned that successful text extraction does not guarantee effective semantic search.

During this experiment, Codex discovered that the regular expression used by HashEmbedder does not correctly process specific Kazakh letters. It also identified limitations in the mechanism used to distinguish languages.

One effective prompt asked Codex to compare chunk sizes without changing the main application. A less effective approach was expanding the Kazakh experiment with too many additional scenarios. I stopped the task and reduced its scope to the original 15 questions.

I found Codex useful for understanding the code, preparing experimental materials, installing dependencies, and running evaluations. However, I learned that its results and conclusions should not be accepted automatically.

In future work, I would compare alternative multilingual embedding models, use real university lectures, and prepare more challenging evaluation questions.

The two Codex experiments described above were conducted on December 16 as additional investigations after the official code freeze.

**Supporting agent sessions:**

- [Kazakh language support experiment](agent-logs/2026-12-16_codex_kazakh.md)
- [Chunk size and overlap experiment](agent-logs/2026-12-16_codex_chunking.md)
- [Technical decisions and experiments](DECISIONS.md)

## Kim Ilana – Streamlit UI, LLM integration, RAG answers, quiz generation, testing, README/agent docs
**1. What I built and how it works.** My part is everything that happens after retrieval. `rag.py` numbers
the retrieved chunks `[1]…[n]` in the prompt and, after the answer, maps each number back to a file and
page from the metadata. The model only writes the number, so it cannot invent a page, and citations to
non-existent numbers are dropped (D6). `grounding.py` checks the finished answer: first the numbers in the
answer are compared with the cited page, then one LLM call sees only that page and says whether the answer
is supported (D13, D16). `quiz.py` asks the model for JSON, strips markdown fences, skips broken questions,
shuffles the options itself and generates in batches of 3 questions (D8, D15, D17). `llm.py` works with any
OpenAI-compatible API and retries on HTTP 429. There is also `summary.py` for lecture notes, `feedback.py`
for reviewing quiz mistakes, and `app.py` with the interface. All 102 tests use a fake LLM and need no key.

**2. A decision and the alternative I rejected.** Shuffle the answer options in code instead of asking the
model to do it. When we read 20 quiz questions, the correct answer was second in 14 of 20. The automatic
solver did not notice, because it answered correctly anyway. Asking in the prompt "put the correct answer
in a random position" does not help: a model cannot be random. Five lines with `random.shuffle` solve it
reliably and can be tested (D15).

**3. How I used the AI agent.** It worked well when I gave the agent a concrete example: after the prompt
"cite it as [n]" produced a literal letter n in the answer, we wrote "the number of that source in square
brackets, for example [1] or [2][3]", and the same question immediately gave `[1]` →
`lecture02_linear_models.pdf, p. 2` (W6). "Fix the 429 crash" worked badly: the agent fixed the crash and
broke something else (point 4). I learned that after every change I should ask it to run not only the tests
but also a real scenario.

**4. When the agent was wrong.** To stop the crash on the API limit, the agent added `max_tokens=900` (W13).
The tests passed. An hour later a 10-question quiz was cut off in the middle of the JSON with "LLM did not
return JSON" (W14). Unit tests could not catch this, because the fake LLM always returns a short answer. We
found it only when we generated a real quiz. We fixed it with batches of 3 questions and one retry per
broken batch.

**5. What I learned about prompting for citations and JSON quizzes.** The model reads the prompt literally,
so one example is better than an explanation. Whatever is not specified, the model decides by itself: the
quiz language was not specified, and for a Russian lecture one model wrote questions in English and another
in Russian (W15). JSON is a good format for a quiz, where structure matters, but a bad one for lecture
notes: there it broke in 4 of 9 cases, and we switched to `[p. N] point` lines (W22). And everything that
code can check (citation numbers, answer index, shuffling) should be done in code, not requested from the
model.

**6. What I would do differently.** I would test on a real model earlier: the answer check passed 30/30 on
its own evaluation and gave two false alarms on the first eight live questions (W13). I would measure the
retry of a broken quiz batch on a real model, which we never had time for. And I would add "application"
questions to the quiz, not only questions about remembering one sentence from the lecture.



## Questions to think about (pick a few)
**Did the LLM judge agree with our own judgement?** Mostly yes. We checked five answers by hand: Q3, Q13,
Q21, Q29 are correct and cite the right page, as the judge said; the no-RAG answer to Q30 was reasonable but
the judge marked it INCORRECT, so it is strict. In Russian it was wrong once: "0,62" against the reference
"0,62 при k = 4" (W11). That is why we report both numbers and grade with a different model from the one
that answered.

**Where can the app still hallucinate?** If retrieval brings the wrong page, the model will confidently
answer from it with a correctly formatted citation: a citation shows where the model looked, not that the
answer is right. Claims without numbers are checked by another LLM, which can also be wrong. Questions in
another language depend on the translation. If the checking API is unavailable, the answer is still shown.

**Was the agent faster?** Yes, a working MVP with tests and a retrieval evaluation was ready in one day,
which we could not have done ourselves. But time was lost where the agent did not check its own work to the
end: a 120-call run died at question 19 and saved nothing (W7), a script wiped a README section (W12), the
429 fix broke quizzes (W14), and the model switch was checked only on retrieval (W10).

**What did we check ourselves?** 20 quiz questions against the lectures (that is how we found the bias to
option 2), five answers by hand, the "0,62" case, and a run on a second computer, which found the
cross-language failure and three setup problems: Safari, `pip` installing into another Python, and the
model cache in a temp folder.
