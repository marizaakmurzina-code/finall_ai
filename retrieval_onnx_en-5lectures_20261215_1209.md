# Evaluation run `retrieval_onnx_en-5lectures_20261215_1209`

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Embeddings: `onnx`, chunk size 800, overlap 150, top-k 4
- LLM: not used (retrieval-only run)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 93.3% | 84.6% | 100.0% |
| hit@4 | 100.0% | 100.0% | 100.0% |
| MRR | 0.967 | | |
