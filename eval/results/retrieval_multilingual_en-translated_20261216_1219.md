# Evaluation run `retrieval_multilingual_en-translated_20261216_1219`

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `openai/gpt-oss-120b`, used only to translate cross-language questions before the search
- Query translation: auto (translations reused from `translations_gpt-oss-120b.json` where present)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 90.0% | 84.6% | 94.1% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.933 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 96.7% | | |
