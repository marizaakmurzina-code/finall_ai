# Evaluation run `retrieval_multilingual_ru-en-over-kk-before_20261218_1137`

- Questions: 6 (3 course-specific, 3 general) from `questions_ru_en_over_kk.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: not used (retrieval-only run)
- Query translation: off
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 50.0% | 66.7% | 33.3% |
| hit@8 | 83.3% | 100.0% | 66.7% |
| MRR | 0.542 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 33.3% | | |

## Retrieval misses

- Q602: Why can a time series not be split into training and test sets at random? (gold lecture06_time_series_kk.pdf p.1, top-1 was lecture01_intro_ml.pdf, p. 2)
