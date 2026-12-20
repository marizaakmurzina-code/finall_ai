# Evaluation run `retrieval_hash_20261215_0519`

- Questions: 30 (13 course-specific, 17 general)
- Embeddings: `hash`, chunk size 800, overlap 150, top-k 4
- LLM: not used (retrieval-only run)

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 70.0% | 53.8% | 82.4% |
| hit@4 | 90.0% | 84.6% | 94.1% |
| MRR | 0.786 | | |

## Retrieval misses

- Q2: What is the difference between regression and classification? (gold lecture01_intro_ml.pdf p.2, top-1 was lecture03_model_evaluation.pdf, p. 2)
- Q6: What is the late submission policy for labs? (gold lecture01_intro_ml.pdf p.3, top-1 was lecture03_model_evaluation.pdf, p. 3)
- Q12: What learning rate and number of iterations were used in Lab 2? (gold lecture02_linear_models.pdf p.2, top-1 was lecture02_linear_models.pdf, p. 3)
