# agent-logs

Key sessions with AI coding agents (3–5 sessions). Each file is either a full export or a summary with the
important prompts, what the agent did, and what we changed or rejected.

| File | Agent | What |
|---|---|---|
| [2026-12-15_01_claude-code_build-mvp.md](2026-12-15_01_claude-code_build-mvp.md) | Claude Code | Building the MVP: stack checks, code, sample corpus, retrieval evaluation, tests; three agent mistakes (W1–W4) |
| [2026-12-15_02_claude-code_first-llm-run-citation-bug.md](2026-12-15_02_claude-code_first-llm-run-citation-bug.md) | Claude Code | First real LLM run on a local model, the literal "[n]" citation bug and the prompt fix; we stop the local-model evaluation (W5, W6) |
| [2026-12-15_03_claude-code_api-keys-full-eval.md](2026-12-15_03_claude-code_api-keys-full-eval.md) | Claude Code | Gemini key rejected, Groq key, run crashed on the daily limit, `--judge-model`, final RAG vs no-RAG numbers, hand check (W7, W8) |
| [2026-12-15_04_claude-code_team-split-and-tests.md](2026-12-15_04_claude-code_team-split-and-tests.md) | Claude Code | Wrong team-size assumption, split of files by proposal roles, tests moved to Ilana |
| [2026-12-15_05_claude-code_russian-grounding-quiz-eval.md](2026-12-15_05_claude-code_russian-grounding-quiz-eval.md) | Claude Code | Review notes: multilingual embeddings (and the 128-token mistake), answer-grounding check, quiz evaluation (W9–W12) |
| [2026-12-16_06_claude-code_live-answers-grounding.md](2026-12-16_06_claude-code_live-answers-grounding.md) | Claude Code | LLM client, answers, answer check: eight live questions, a 429 crash, two false alarms of the check, two rounds of fixes, re-measurement (W13) |
| [2026-12-16_07_claude-code_live-quiz.md](2026-12-16_07_claude-code_live-quiz.md) | Claude Code | Quiz generation live: wrong language, off-topic quiz, truncated 10-question quiz, fixes, repeated quiz evaluation (W14–W16) |
| [2026-12-16_08_claude-code_mac-run-cross-language.md](2026-12-16_08_claude-code_mac-run-cross-language.md) | Claude Code | First run on another computer: Safari, pip, model cache; Russian questions about English lectures fail, our 100% was a biased test set; question translation, three versions, measurements (W17, D18) |
| [2026-12-18_09_claude-code_stretch-goals-languages.md](2026-12-18_09_claude-code_stretch-goals-languages.md) | Claude Code | Stretch goals and untested languages: Kazakh lecture and 35 questions measured before coding, translation into every language in scope, quiz topics, OCR, lecture notes, quiz feedback; JSON and token-limit failures found by the evaluations (W18–W23) |
| [raw/](raw) | – | Unedited console logs of the three evaluation runs (keys and organisation id redacted) |
| _add yours_ | | |

**About the format.** The files above are transcripts of three working days with Claude Code, cut into stages. Sessions 6, 7 and 9
are about the LLM / answers / quiz modules (9 also about PDF loading and evaluation); they were run by the agent at a teammate's request, not by the
module owner, and say so at the top. Session 8 has no prompt from a person: it starts from a report of running the app on another computer. The cloud session had no export file, so the agent wrote the transcripts out itself: our prompts are
verbatim, commands and outputs are the real ones, long outputs are shortened and marked `[...]`. API keys are
replaced by `[REDACTED]`.

**Still to do (Mariza, Ilana):** add your own sessions with a terminal or IDE agent working in the repository
(Codex, Copilot agent mode, Gemini CLI, Claude Code), exported as described below, e.g. a small change in your
module with the tests run by the agent, or an evaluation run. Logs of your own work are what the
course asks for; these only cover the agent's own work on the project.

## How to add a session

**Claude Code** – in the session type `/export`, choose *Save to file*, and move the `.txt` here, e.g.
`agent-logs/2026-12-17_claude-code_quiz-prompt.txt`. In claude.ai / the desktop app you can also copy the
conversation, or share it and paste the link in the table above.

**OpenAI Codex CLI** – sessions are saved as JSONL in `~/.codex/sessions/YYYY/MM/DD/`. Copy the file here or
paste the relevant part into a `.md` file.

**GitHub Copilot agent mode (VS Code)** – Command Palette → *Chat: Export Chat...* (JSON), or right-click the
chat → *Copy All* and paste into a `.md` file.

**Web chats (chatgpt.com, claude.ai)** – only as an addition. The course asks for a tool that plans, writes,
runs and fixes code in the repository (a terminal or IDE agent); copying answers from a web chat does not
count as the main tool.

Naming: `YYYY-MM-DD_<agent>_<topic>.<ext>`. Before committing, **remove API keys, tokens, e-mails and
personal paths** from the log. Add one line to the table above for each new file.

Good sessions to keep: building a module, debugging a failing test, changing a prompt after a bad evaluation
result, any session where the agent was wrong (link it from DECISIONS.md).
