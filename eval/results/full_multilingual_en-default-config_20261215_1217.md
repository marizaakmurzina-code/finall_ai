# Evaluation run `full_multilingual_en-default-config_20261215_1217`

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 4
- LLM: `qwen/qwen3.8-27b`
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 90.0% | 84.6% | 94.1% |
| hit@4 | 96.7% | 92.3% | 100.0% |
| MRR | 0.928 | | |

## Answers: RAG vs no-RAG baseline (same LLM)

| Metric | RAG | No-RAG baseline |
|---|---|---|
| Key-fact recall (string match) | 90.0% | n/a |
| Answer cites the gold page | 90.0% | n/a |
| Citation precision (cited chunks from gold page) | 100.0% | n/a |

## Retrieval misses

- Q12: What learning rate and number of iterations were used in Lab 2? (gold lecture02_linear_models.pdf p.2, top-1 was lecture04_neural_networks.pdf, p. 2)
