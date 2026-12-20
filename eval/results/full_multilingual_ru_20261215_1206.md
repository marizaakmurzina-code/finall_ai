# Evaluation run `full_multilingual_ru_20261215_1206`

- Questions: 12 (7 course-specific, 5 general) from `questions_ru.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 4
- LLM: `qwen/qwen3.8-27b`
- Judge: `openai/gpt-oss-120b`

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 83.3% | 85.7% | 80.0% |
| hit@4 | 100.0% | 100.0% | 100.0% |
| MRR | 0.917 | | |

## Answers: RAG vs no-RAG baseline (same LLM)

| Metric | RAG | No-RAG baseline |
|---|---|---|
| Answer correctness (LLM judge), all | 91.7% | n/a |
| Answer correctness, course | 85.7% | n/a |
| Answer correctness, general | 100.0% | n/a |
| Key-fact recall (string match) | 100.0% | n/a |
| Answer cites the gold page | 100.0% | n/a |
| Citation precision (cited chunks from gold page) | 100.0% | n/a |
