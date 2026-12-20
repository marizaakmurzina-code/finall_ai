# Evaluation run `full_multilingual_en-over-ru-translated_20261218_1203`

- Questions: 10 (5 course-specific, 5 general) from `questions_en_over_ru.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `openai/gpt-oss-120b`
- Translations by: `openai/gpt-oss-20b`
- Query translation: auto (translations reused from `translations_multi_gpt-oss-20b.json` where present)
- Judge: `qwen/qwen3.8-27b`

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 90.0% | 100.0% | 80.0% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.950 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 100.0% | | |

## Answers: RAG vs no-RAG baseline (same LLM)

| Metric | RAG | No-RAG baseline |
|---|---|---|
| Answer correctness (LLM judge), all | 100.0% | n/a |
| Answer correctness, course | 100.0% | n/a |
| Answer correctness, general | 100.0% | n/a |
| Key-fact recall (string match) | 80.0% | n/a |
| Answer cites the gold page | 100.0% | n/a |
| Citation precision (cited chunks from gold page) | 90.0% | n/a |
