# CLAUDE.md

Claude Code reads this file automatically. The instructions for all coding agents are in
[AGENTS.md](AGENTS.md); follow them. In short:

- run `pytest` before finishing any change (no API key needed);
- never commit `.env` or keys;
- prompts only in `study_assistant/prompts.py`, LLM calls only through `study_assistant/llm.py`;
- record important decisions and agent mistakes in `DECISIONS.md`;
- export important sessions to `agent-logs/` with `/export`.
