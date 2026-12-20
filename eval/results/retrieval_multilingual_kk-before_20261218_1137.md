# Evaluation run `retrieval_multilingual_kk-before_20261218_1137`

- Questions: 19 (10 course-specific, 9 general) from `questions_kk.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: not used (retrieval-only run)
- Query translation: off
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 42.1% | 40.0% | 44.4% |
| hit@8 | 94.7% | 100.0% | 88.9% |
| MRR | 0.592 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 68.4% | | |

## Retrieval misses

- Q422: Шамадан тыс оқыту дегеніміз не және онымен қалай күреседі? (gold lecture03_model_evaluation.pdf p.1, top-1 was lecture06_time_series_kk.pdf, p. 1)
