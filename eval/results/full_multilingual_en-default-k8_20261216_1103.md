# Evaluation run `full_multilingual_en-default-k8_20261216_1103`

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `qwen/qwen3.8-27b`
- Judge: `openai/gpt-oss-20b`

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 90.0% | 84.6% | 94.1% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.932 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 96.7% | | |

## Answers: RAG vs no-RAG baseline (same LLM)

| Metric | RAG | No-RAG baseline |
|---|---|---|
| Answer correctness (LLM judge), all | 96.7% | n/a |
| Answer correctness, course | 100.0% | n/a |
| Answer correctness, general | 94.1% | n/a |
| Key-fact recall (string match) | 96.7% | n/a |
| Answer cites the gold page | 96.7% | n/a |
| Citation precision (cited chunks from gold page) | 100.0% | n/a |
