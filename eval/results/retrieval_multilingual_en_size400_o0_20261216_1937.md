# Evaluation run `retrieval_multilingual_en_size400_o0_20261216_1937`

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 0, top-k 8
- LLM: not used (retrieval-only run)
- Query translation: off
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 86.7% | 76.9% | 94.1% |
| hit@8 | 96.7% | 92.3% | 100.0% |
| MRR | 0.900 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 93.3% | | |

## Retrieval misses

- Q12: What learning rate and number of iterations were used in Lab 2? (gold lecture02_linear_models.pdf p.2, top-1 was lecture04_neural_networks.pdf, p. 2)
