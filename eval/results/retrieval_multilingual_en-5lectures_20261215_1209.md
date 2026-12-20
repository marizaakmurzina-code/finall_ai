# Evaluation run `retrieval_multilingual_en-5lectures_20261215_1209`

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 4
- LLM: not used (retrieval-only run)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 90.0% | 84.6% | 94.1% |
| hit@4 | 96.7% | 92.3% | 100.0% |
| MRR | 0.928 | | |

## Retrieval misses

- Q12: What learning rate and number of iterations were used in Lab 2? (gold lecture02_linear_models.pdf p.2, top-1 was lecture04_neural_networks.pdf, p. 2)
