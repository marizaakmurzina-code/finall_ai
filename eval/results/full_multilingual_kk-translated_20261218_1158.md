# Evaluation run `full_multilingual_kk-translated_20261218_1158`

- Questions: 19 (10 course-specific, 9 general) from `questions_kk.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `openai/gpt-oss-120b`
- Translations by: `openai/gpt-oss-20b`
- Query translation: auto (translations reused from `translations_multi_gpt-oss-20b.json` where present)
- Judge: `qwen/qwen3.8-27b`

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 47.4% | 40.0% | 55.6% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.647 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 78.9% | | |

## Answers: RAG vs no-RAG baseline (same LLM)

| Metric | RAG | No-RAG baseline |
|---|---|---|
| Answer correctness (LLM judge), all | 78.9% | n/a |
| Answer correctness, course | 80.0% | n/a |
| Answer correctness, general | 77.8% | n/a |
| Key-fact recall (string match) | 57.0% | n/a |
| Answer cites the gold page | 84.2% | n/a |
| Citation precision (cited chunks from gold page) | 96.9% | n/a |
