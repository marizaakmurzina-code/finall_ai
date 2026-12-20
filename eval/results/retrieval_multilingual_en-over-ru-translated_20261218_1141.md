# Evaluation run `retrieval_multilingual_en-over-ru-translated_20261218_1141`

- Questions: 10 (5 course-specific, 5 general) from `questions_en_over_ru.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `openai/gpt-oss-120b`, used only to translate cross-language questions before the search
- Translations by: `openai/gpt-oss-20b`
- Query translation: auto (translations reused from `translations_multi_gpt-oss-20b.json` where present)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 90.0% | 100.0% | 80.0% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.950 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 100.0% | | |
