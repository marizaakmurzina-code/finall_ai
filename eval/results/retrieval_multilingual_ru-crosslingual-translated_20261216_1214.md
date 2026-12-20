# Evaluation run `retrieval_multilingual_ru-crosslingual-translated_20261216_1214`

- Questions: 10 (6 course-specific, 4 general) from `questions_ru_crosslingual.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `openai/gpt-oss-120b`, used only to translate cross-language questions before the search
- Query translation: auto (translations reused from `translations_gpt-oss-120b.json` where present)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 80.0% | 66.7% | 100.0% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.864 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 100.0% | | |
