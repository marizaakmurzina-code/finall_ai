# Evaluation run `retrieval_onnx_20261215_0519`

- Questions: 30 (13 course-specific, 17 general)
- Embeddings: `onnx`, chunk size 800, overlap 150, top-k 4
- LLM: not used (retrieval-only run)

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 96.7% | 92.3% | 100.0% |
| hit@4 | 100.0% | 100.0% | 100.0% |
| MRR | 0.983 | | |
