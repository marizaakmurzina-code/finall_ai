# Evaluation run `retrieval_multilingual_5lectures-translated18dec_20261218_1200`

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `openai/gpt-oss-120b`, used only to translate cross-language questions before the search
- Translations by: `openai/gpt-oss-20b`
- Query translation: auto (translations reused from `translations_18dec_old-sets.json` where present)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 83.3% | 69.2% | 94.1% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.900 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 96.7% | | |
