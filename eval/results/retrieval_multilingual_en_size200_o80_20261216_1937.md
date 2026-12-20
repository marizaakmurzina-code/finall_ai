# Evaluation run `retrieval_multilingual_en_size200_o80_20261216_1937`

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Embeddings: `multilingual`, chunk size 200, overlap 80, top-k 8
- LLM: not used (retrieval-only run)
- Query translation: off
- Judge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 86.7% | 92.3% | 82.4% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.917 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 93.3% | | |
