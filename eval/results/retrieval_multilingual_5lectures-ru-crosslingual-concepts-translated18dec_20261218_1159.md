# Evaluation run `retrieval_multilingual_5lectures-ru-crosslingual-concepts-translated18dec_20261218_1159`

- Questions: 12 (0 course-specific, 12 general) from `questions_ru_crosslingual_concepts.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `openai/gpt-oss-120b`, used only to translate cross-language questions before the search
- Translations by: `openai/gpt-oss-20b`
- Query translation: auto (translations reused from `translations_18dec_old-sets.json` where present)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 83.3% | n/a | 83.3% |
| hit@8 | 100.0% | n/a | 100.0% |
| MRR | 0.917 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 83.3% | | |
