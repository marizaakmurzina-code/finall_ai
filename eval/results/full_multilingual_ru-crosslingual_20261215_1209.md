# Evaluation run `full_multilingual_ru-crosslingual_20261215_1209`

- Questions: 10 (6 course-specific, 4 general) from `questions_ru_crosslingual.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 4
- LLM: `qwen/qwen3.8-27b`
- Judge: `openai/gpt-oss-120b`

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 90.0% | 83.3% | 100.0% |
| hit@4 | 100.0% | 100.0% | 100.0% |
| MRR | 0.933 | | |

## Answers: RAG vs no-RAG baseline (same LLM)

| Metric | RAG | No-RAG baseline |
|---|---|---|
| Answer correctness (LLM judge), all | 100.0% | n/a |
| Answer correctness, course | 100.0% | n/a |
| Answer correctness, general | 100.0% | n/a |
| Key-fact recall (string match) | 100.0% | n/a |
| Answer cites the gold page | 100.0% | n/a |
| Citation precision (cited chunks from gold page) | 100.0% | n/a |
