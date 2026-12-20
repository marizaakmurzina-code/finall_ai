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

- Final evaluation numbers (RAG 100% vs no-RAG 56.7% with the English model; 29/30 on English with the multilingual default; Russian 12/12; answer check 15/15 but with false alarms in live use; quizzes 37/37 correct keys but 17 of 20 returned). Which of these do we trust least, and why? What would make the tests harder?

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
1. What I built and how it works.
2. One decision I made and the alternative I rejected.
3. How I used AI coding agents: a prompt that worked well, one that did not.
4. A moment the agent was wrong or misleading, and how I noticed.
5. What I learned about prompting for citations and JSON quizzes.
6. What I would do differently / next.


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
