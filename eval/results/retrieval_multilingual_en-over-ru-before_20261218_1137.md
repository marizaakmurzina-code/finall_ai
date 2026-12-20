# Evaluation run `retrieval_multilingual_en-over-ru-before_20261218_1137`

- Questions: 10 (5 course-specific, 5 general) from `questions_en_over_ru.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: not used (retrieval-only run)
- Query translation: off
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 100.0% | 100.0% | 100.0% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 1.000 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 100.0% | | |
