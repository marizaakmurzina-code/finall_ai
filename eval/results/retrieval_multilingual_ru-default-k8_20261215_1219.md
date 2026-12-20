# Evaluation run `retrieval_multilingual_ru-default-k8_20261215_1219`

- Questions: 12 (7 course-specific, 5 general) from `questions_ru.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: not used (retrieval-only run)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 83.3% | 85.7% | 80.0% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.917 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 100.0% | | |
