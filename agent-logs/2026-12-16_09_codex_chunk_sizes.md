# English lecture retrieval experiment, 2026-12-16

The user asked why the multilingual default uses 400 characters with 80 overlap and how 200 and 800 compare. Codex ran eval/run_eval.py --retrieval-only --embedding multilingual with CHUNK_SIZE and CHUNK_OVERLAP set per row, TOP_K=8, threshold 0.65. Four sample lectures, 30 unchanged English questions. Dependencies installed in a temporary directory. No app changes or LLM calls.

| Size / overlap | Chunks | Hit@1 | Hit@8 | MRR | All key facts in filtered context |
|---|---:|---:|---:|---:|---:|
| [200 / 80](../eval/results/retrieval_multilingual_en_size200_o80_20261216_1937.md) |72|86.7%|100%|0.917|93.3%|
| [400 / 80](../eval/results/retrieval_multilingual_en_size400_o80_20261216_1937.md) |35|90%|100%|0.933|96.7%|
| [800 / 80](../eval/results/retrieval_multilingual_en_size800_o80_20261216_1937.md) |19|66.7%|90%|0.747|83.3%|
| [400 / 0](../eval/results/retrieval_multilingual_en_size400_o0_20261216_1937.md) |33|86.7%|96.7%|0.900|93.3%|

[Token counts](../eval/results/en_chunk_stats.csv) used the cached tokenizer with padding and truncation disabled to count chunks exceeding its configured 128-token limit. Only the 800 setting exceeded it. Removing overlap lost Q12 from the top eight. Keep the default for this corpus. The comparison cannot establish an optimal overlap or answer quality.
