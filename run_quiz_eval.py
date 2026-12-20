"""Evaluate generated quizzes: are the questions well-formed, and is the answer key right?

For every sample lecture a quiz is generated exactly as the app does it. Each question is then checked:
* structure: 4 different options, key index valid, source resolved to a real page (code checks);
* key correctness: an independent "solver" model sees ONLY the cited lecture page and the question,
  without the key, and picks an option (or 0 = not answerable from the page / ambiguous). If the solver
  picks the keyed option, the key is supported by the source page.

Usage:  python eval/run_quiz_eval.py --solver-model openai/gpt-oss-20b --per-lecture 4
        (LLM_MODEL writes the quizzes; calls = lectures + questions)
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from study_assistant import prompts  # noqa: E402
from study_assistant.config import get_settings  # noqa: E402
from study_assistant.embeddings import get_embedder  # noqa: E402
from study_assistant.llm import OpenAICompatibleLLM  # noqa: E402
from study_assistant.quiz import QuizParseError, generate_quiz  # noqa: E402
from study_assistant.rag import StudyAssistant  # noqa: E402
from study_assistant.vector_store import VectorStore  # noqa: E402
from run_eval import with_retry  # noqa: E402


def parse_choice(text: str) -> int | None:
    m = re.search(r"[0-4]", text)
    return int(m.group(0)) if m else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--solver-model", default=None, help="independent model that solves the quiz from the source page")
    ap.add_argument("--per-lecture", type=int, default=4)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--sleep", type=float, default=6.0)
    args = ap.parse_args()

    settings = get_settings()
    store = VectorStore(get_embedder(settings.embedding_backend, settings.embedding_model), None, "quiz-eval")
    store.reset()
    llm = OpenAICompatibleLLM(settings)
    solver = OpenAICompatibleLLM(settings)
    solver.model = args.solver_model or settings.llm_model
    solver.temperature = 0.0
    assistant = StudyAssistant(store, llm, settings)
    for folder in ("sample_lectures", "sample_lectures_ru"):
        for pdf in sorted((ROOT / "data" / folder).glob("*.pdf")):
            assistant.ingest_file(pdf)

    rows = []
    for source in store.sources():
        try:
            quiz = with_retry(generate_quiz, store, llm, args.per_lecture, source, None, args.seed)
        except QuizParseError as exc:
            print(f"{source}: generation failed: {exc}")
            rows.append({"lecture": source, "question": f"GENERATION FAILED: {exc}", "structure_ok": False})
            continue
        time.sleep(args.sleep)
        for q in quiz:
            structure_ok = len(set(o.strip().lower() for o in q.options)) == 4 and bool(q.source)
            page_text, choice = "", None
            m = re.match(r"(.+), p\. (\d+)$", q.source)
            if m:
                page_text = "\n".join(c.text for c in store.get_source_chunks(m.group(1)) if c.page == int(m.group(2)))
                raw = with_retry(solver.chat, prompts.QUIZ_SOLVER_SYSTEM, prompts.QUIZ_SOLVER_USER.format(
                    context=page_text, question=q.question,
                    options="\n".join(f"{i}. {o}" for i, o in enumerate(q.options, start=1))))
                choice = parse_choice(raw)
                time.sleep(args.sleep)
            rows.append({"lecture": source, "question": q.question, "options": json.dumps(q.options, ensure_ascii=False),
                         "key": q.answer + 1, "source": q.source, "explanation": q.explanation,
                         "structure_ok": structure_ok, "solver_choice": choice,
                         "key_confirmed": choice == q.answer + 1, "solver_says_unanswerable": choice == 0})
            print(f"{source} | key={q.answer + 1} solver={choice} | {q.question[:70]}")

    out = ROOT / "eval" / "results"
    run = "quiz_" + datetime.now().strftime("%Y%m%d_%H%M")
    fields = ["lecture", "question", "options", "key", "source", "explanation", "structure_ok", "solver_choice",
              "key_confirmed", "solver_says_unanswerable", "manual_review"]
    with open(out / f"{run}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    qs = [r for r in rows if "key" in r]
    n = len(qs) or 1
    asked = args.per_lecture * len(store.sources())
    lines = [f"# Quiz evaluation `{run}`", "", f"- Quiz writer: `{settings.llm_model}`; solver: `{solver.model}`",
             f"- Embeddings: `{settings.embedding_backend}`; {args.per_lecture} questions requested per lecture, seed {args.seed}",
             "", "| Check | Result |", "|---|---|",
             f"| Valid questions returned / requested | {len(qs)} / {asked} |",
             f"| Structure OK (4 distinct options, source page resolved) | {sum(r['structure_ok'] for r in qs)} / {len(qs)} |",
             f"| Answer key confirmed by independent solver from the source page | {sum(r['key_confirmed'] for r in qs)} / {len(qs)} "
             f"({100 * sum(r['key_confirmed'] for r in qs) / n:.0f}%) |",
             f"| Solver chose a different option | {sum((not r['key_confirmed']) and not r['solver_says_unanswerable'] for r in qs)} |",
             f"| Solver: not answerable from the cited page / ambiguous | {sum(r['solver_says_unanswerable'] for r in qs)} |"]
    bad = [r for r in qs if not r["key_confirmed"]]
    if bad:
        lines += ["", "## Questions where the key was not confirmed", ""] + [
            f"- {r['lecture']}: {r['question']} (key {r['key']}, solver {r['solver_choice']}, source {r['source']})" for r in bad]
    (out / f"{run}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
