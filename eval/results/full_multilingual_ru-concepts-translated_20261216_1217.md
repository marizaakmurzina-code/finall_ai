# Evaluation run `full_multilingual_ru-concepts-translated_20261216_1217`

- Questions: 12 (0 course-specific, 12 general) from `questions_ru_crosslingual_concepts.jsonl`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
- LLM: `openai/gpt-oss-120b`
- Query translation: auto (translations reused from `translations_gpt-oss-120b.json` where present)
- Judge: `openai/gpt-oss-20b`

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 83.3% | n/a | 83.3% |
| hit@8 | 100.0% | n/a | 100.0% |
| MRR | 0.917 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 83.3% | | |

## Answers: RAG vs no-RAG baseline (same LLM)

| Metric | RAG | No-RAG baseline |
|---|---|---|
| Answer correctness (LLM judge), all | 83.3% | n/a |
| Answer correctness, course | n/a | n/a |
| Answer correctness, general | 83.3% | n/a |
| Key-fact recall (string match) | 9.7% | n/a |
| Answer cites the gold page | 83.3% | n/a |
| Citation precision (cited chunks from gold page) | 96.7% | n/a |
