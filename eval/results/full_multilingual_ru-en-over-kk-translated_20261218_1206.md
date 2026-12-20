# Evaluation run `full_multilingual_ru-en-over-kk-translated_20261218_1206`

- Questions: 6 (3 course-specific, 3 general) from `questions_ru_en_over_kk.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `openai/gpt-oss-120b`
- Translations by: `openai/gpt-oss-20b`
- Query translation: auto (translations reused from `translations_multi_gpt-oss-20b.json` where present)
- Judge: `qwen/qwen3.8-27b`

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 50.0% | 0.0% | 100.0% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.708 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 66.7% | | |

## Answers: RAG vs no-RAG baseline (same LLM)

| Metric | RAG | No-RAG baseline |
|---|---|---|
| Answer correctness (LLM judge), all | 50.0% | n/a |
| Answer correctness, course | 0.0% | n/a |
| Answer correctness, general | 100.0% | n/a |
| Key-fact recall (string match) | 44.4% | n/a |
| Answer cites the gold page | 66.7% | n/a |
| Citation precision (cited chunks from gold page) | 100.0% | n/a |
