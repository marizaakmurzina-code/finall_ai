# Session 4 – Matching the work split to the proposal (Claude Code, 15 Dec 2026, 10:29–13:40)

Same format: prompts verbatim, actions as actually done. This session is about repository organisation, not
application code.

---

### 1. The agent assumed a team of three

In session 1 the agent wrote README, PLAN, REFLECTION and the commit guide for **three** members, although
Proposal.pdf, which it had read, says "Team: Akmurzina Mariza, Kim Ilana". It took the brief's "group of 2–3" and
the person it was talking to as a third member.

**User:** делай мне сейчас часть за Илану , только они вдвоем учавсвуют в проекте

Agent's changes:

```
README.md      Team: Akmurzina Mariza, Kim Ilana, [third name]  ->  Team: Akmurzina Mariza, Kim Ilana
PLAN.md        work-plan table rewritten for two owners
REFLECTION.md  third member's section removed
$ grep -rn "<third name>" .        -> no matches
```

The files were split into per-commit folders by a script that also checks that nothing is lost or duplicated:

```
$ bash make_parts.sh
parts cover repo exactly
parts/mariza/commit1_setup  parts/mariza/commit2_retrieval  parts/mariza/commit3_eval
parts/ilana/commit1_rag_app parts/ilana/commit2_docs
```

### 2. Tests moved to match the proposal

**User:** в proposal задачи вот так распредляли, ты так же выполнил да?

**Agent:** (yes, with one difference: the proposal gives all testing to Ilana, while the agent had put each test
file next to the module owner. Offered to move all tests to Ilana's part.)

**User:** давай

```
make_parts.sh: tests/ removed from mariza/commit2_retrieval, ilana/commit1_rag_app, mariza/commit3_eval
               + put ilana/commit3_tests tests
$ bash make_parts.sh
parts cover repo exactly
$ ls parts/ilana/commit3_tests/tests
conftest.py  test_app_smoke.py  test_evaluation.py  test_pdf_and_chunking.py  test_quiz.py  test_rag.py
```

The tests commit goes last because the tests import code from both parts. PLAN.md and REFLECTION.md updated
("Tests for all modules (pytest) – Ilana").

### 3. Review note about agent-logs

**User:** 2. Недостаточно agent-logs
Есть только одна сессия Claude Code, причём в виде краткого пересказа. Преподаватель требует 3–5 сессий. Добавьте реальные экспорты вашей работы с агентами.

The single summary file was replaced by these four transcripts (one per stage of the work) plus the raw
evaluation logs in `raw/`. The agent's session has no downloadable export file in its sandbox, so the
transcripts were written out by the agent from the session itself: prompts are verbatim, commands and outputs
are the real ones, long outputs are cut.

**What we take from this session**
- The agent did not cross-check its own assumption (team size) against a document it had already read.
- A mechanical check ("parts cover repo exactly") made it safe to re-split the files twice.
