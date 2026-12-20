# Evaluation run `retrieval_multilingual_en_size800_o80_20261216_1937`

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Embeddings: `multilingual`, chunk size 800, overlap 80, top-k 8
- LLM: not used (retrieval-only run)
- Query translation: off
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 66.7% | 61.5% | 70.6% |
| hit@8 | 90.0% | 76.9% | 100.0% |
| MRR | 0.747 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 83.3% | | |

## Retrieval misses

- Q13: What was the final training MSE in Lab 2? (gold lecture02_linear_models.pdf p.2, top-1 was lecture01_intro_ml.pdf, p. 3)
- Q16: What accuracy did the Student Pass Predictor reach and how many records did it use? (gold lecture02_linear_models.pdf p.3, top-1 was lecture03_model_evaluation.pdf, p. 2)
- Q17: Which feature had the largest positive coefficient in the Student Pass Predictor? (gold lecture02_linear_models.pdf p.3, top-1 was lecture03_model_evaluation.pdf, p. 2)
