# Evaluation run `retrieval_multilingual_ru-concepts-before_20261216_1201`

- Questions: 12 (0 course-specific, 12 general) from `questions_ru_crosslingual_concepts.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: not used (retrieval-only run)
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 58.3% | n/a | 58.3% |
| hit@8 | 91.7% | n/a | 91.7% |
| MRR | 0.697 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 58.3% | | |

## Retrieval misses

- Q302: Как работает обратное распространение ошибки? (gold lecture04_neural_networks.pdf p.2, top-1 was lecture03_model_evaluation.pdf, p. 1)
