# Evaluation run `retrieval_multilingual_kk-translated_20261218_1140`

- Questions: 19 (10 course-specific, 9 general) from `questions_kk.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `openai/gpt-oss-120b`, used only to translate cross-language questions before the search
- Translations by: `openai/gpt-oss-20b`
- Query translation: auto (translations reused from `translations_multi_gpt-oss-20b.json` where present)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 47.4% | 40.0% | 55.6% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.647 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 78.9% | | |
