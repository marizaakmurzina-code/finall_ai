# Evaluation run `retrieval_onnx_ru-5lectures_20261215_1209`

- Questions: 12 (7 course-specific, 5 general) from `questions_ru.jsonl`
- Embeddings: `onnx`, chunk size 800, overlap 150, top-k 4
- LLM: not used (retrieval-only run)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 66.7% | 57.1% | 80.0% |
| hit@4 | 100.0% | 100.0% | 100.0% |
| MRR | 0.819 | | |
