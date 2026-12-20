# REFLECTION

> Template. Each team member writes their own section **in their own words** (about 300–500 words each).
> Delete these instructions before submission.

## Team summary (write together)
- What we built in one paragraph, and what we did not finish from PLAN.md.
- Final evaluation numbers (RAG 100% vs no-RAG 56.7% with the English model; 29/30 on English with the multilingual default; Russian 12/12; answer check 15/15 but with false alarms in live use; quizzes 37/37 correct keys but 17 of 20 returned). Which of these do we trust least, and why? What would make the tests harder?

## Akmurzina Mariza – PDF processing, embeddings, ChromaDB, retrieval, sample corpus, evaluation
1. What I built and how it works (explain chunking and retrieval as at the defence).
2. One decision I made and the alternative I rejected.
3. How I used AI coding agents: a prompt that worked well, one that did not.
4. A moment the agent was wrong or misleading, and how I noticed (link to DECISIONS.md / agent-logs).
5. What the evaluation taught me (e.g. which questions failed and why).
6. What I would do differently / next.

## Kim Ilana – Streamlit UI, LLM integration, RAG answers, quiz generation, testing, README/agent docs
1. What I built and how it works.
2. One decision I made and the alternative I rejected.
3. How I used AI coding agents: a prompt that worked well, one that did not.
4. A moment the agent was wrong or misleading, and how I noticed.
5. What I learned about prompting for citations and JSON quizzes.
6. What I would do differently / next.


## Questions to think about (pick a few)
- Did the LLM judge agree with your own judgement? Check 5 answers by hand.
- Is our corpus representative of real lectures? What would change with a 200-page course?
- Where can the app still hallucinate, even with RAG?
- Was the agent faster than writing the code yourself? Where did it cost time?
- What did you check yourself instead of trusting the agent?
