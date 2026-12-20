# Agent session logs

AI coding agent sessions for the AI Study Assistant project.

Team: Akmurzina Mariza and Kim Ilana.

## Personal agent sessions

| Author | Session | Purpose and outcome |
|---|---|---|
| Akmurzina Mariza | [Codex — Chunk size experiment](2026-12-16_codex_chunking.md) | Compared chunk sizes of 200, 400 and 800 characters and tested overlap. The results supported keeping the existing 400/80 configuration. |
| Akmurzina Mariza | [Codex — Kazakh language evaluation](2026-12-16_codex_kazakh.md) | Tested PDF extraction and semantic retrieval in Kazakh using 15 questions. Identified limitations of the multilingual embedding model and relevance filtering. |
| Kim Ilana | [Personal agent session — Rate limit handling](2026-12-20_ilana_rate-limit-message.md) | Improved the application's handling of the Groq API daily rate limit and its error message. |

## Personal experiment reports — Akmurzina Mariza

| Report | Description |
|---|---|
| [Chunk size and overlap](2026-12-16_09_codex_chunk_sizes.md) | Comparison of retrieval configurations and justification of the selected parameters. |
| [Kazakh PDF processing](2026-12-16_09_codex_kk_pdf.md) | Verification of Kazakh text extraction and character preservation. |
| [Kazakh semantic search](2026-12-16_10_codex_kk_search.md) | Retrieval evaluation and analysis of search failures. |

### Experimental results

- [Chunk statistics](../eval/results/en_chunk_stats.csv)
- [200 characters, overlap 80](../eval/results/retrieval_multilingual_en_size200_o80_20261216_1937.md)
- [400 characters, overlap 80](../eval/results/retrieval_multilingual_en_size400_o80_20261216_1937.md)
- [800 characters, overlap 80](../eval/results/retrieval_multilingual_en_size800_o80_20261216_1937.md)
- [400 characters, without overlap](../eval/results/retrieval_multilingual_en_size400_o0_20261216_1937.md)
- [Kazakh PDF extraction results](../eval/results/kk_pdf_extraction_20261216.txt)
- [Kazakh retrieval evaluation](../eval/results/kk_search_15/summary.txt)
- [Detailed Kazakh retrieval results](../eval/results/kk_search_15/hits.json)

These experiments evaluated the existing implementation. The chunking experiment supported retaining the current configuration rather than introducing unnecessary changes to the application.

## Project development sessions

| File | Agent | What |
|---|---|---|
| [MVP development](2026-12-15_01_claude-code_build-mvp.md) | Claude Code | Stack checks, implementation, sample corpus, retrieval evaluation and tests (W1–W4). |
| [First LLM run and citation bug](2026-12-15_02_claude-code_first-llm-run-citation-bug.md) | Claude Code | Local model evaluation, citation formatting problem and prompt correction (W5–W6). |
| [API configuration and full evaluation](2026-12-15_03_claude-code_api-keys-full-eval.md) | Claude Code | API configuration, rate limits, RAG vs no-RAG evaluation and manual verification (W7–W8). |
| [Team responsibilities and tests](2026-12-15_04_claude-code_team-split-and-tests.md) | Claude Code | Correction of team-size assumptions and distribution of project responsibilities. |
| [Multilingual retrieval and quiz evaluation](2026-12-15_05_claude-code_russian-grounding-quiz-eval.md) | Claude Code | Multilingual embeddings, token limitations, answer checking and quiz evaluation (W9–W12). |
| [Live answers and grounding](2026-12-16_06_claude-code_live-answers-grounding.md) | Claude Code | Live questions, API rate limits, false alarms and repeated evaluation (W13). |
| [Live quiz evaluation](2026-12-16_07_claude-code_live-quiz.md) | Claude Code | Quiz language, irrelevant questions, truncated output and fixes (W14–W16). |
| [Cross-language retrieval](2026-12-16_08_claude-code_mac-run-cross-language.md) | Claude Code | Testing on another computer, biased evaluation set and query translation (W17, D18). |
| [Stretch goals and language support](2026-12-18_09_claude-code_stretch-goals-languages.md) | Claude Code | Kazakh evaluation, multilingual translation, OCR, lecture notes and quiz feedback (W18–W23). |
| [Raw evaluation logs](raw/) | — | Console logs of evaluation runs with sensitive information redacted. |

## About the logs

The Claude Code development logs contain transcripts from three working days, divided into development stages.

Sessions 6, 7 and 9 were conducted by the agent at a teammate's request rather than directly by the module owner. Session 8 begins with a report of testing on another computer.

The personal sessions are listed separately to distinguish each student's individual work from the shared development history.

Long command outputs may be shortened and marked with `[...]`. Sensitive information is redacted.

## Related documentation

- [Project plan](../PLAN.md)
- [Technical decisions and agent mistakes](../DECISIONS.md)
- [Individual and team reflection](../REFLECTION.md)
- [Project documentation and evaluation](../README.md)
