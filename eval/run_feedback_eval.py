"""Evaluate the quiz feedback ("what to review" + "Explain my mistakes", study_assistant/feedback.py).

Input: the questions of an earlier quiz evaluation whose answer key the independent solver confirmed
(eval/results/quiz_*.csv). A simulated student picks a wrong option for every question. Then:
* review plan (code): does it point to the question's source page? (it must, by construction);
* explanations: one LLM call per lecture, as in the app; an independent checker model sees the source
  page, the question, both options and the explanation and answers GOOD / BAD (one call per lecture);
* language: is the explanation in the language of the question?

Usage:  python eval/run_feedback_eval.py --quiz-csv eval/results/quiz_20261216_1126.csv --checker-model qwen/qwen3.8-27b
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
from study_assistant.feedback import Mistake, explain_mistakes, page_text, review_plan  # noqa: E402
from study_assistant.llm import OpenAICompatibleLLM  # noqa: E402
from study_assistant.quiz import QuizQuestion  # noqa: E402
from study_assistant.rag import StudyAssistant, detect_language  # noqa: E402
from study_assistant.vector_store import VectorStore  # noqa: E402
from run_eval import with_retry  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiz-csv", required=True)
    ap.add_argument("--checker-model", default=None)
    ap.add_argument("--sleep", type=float, default=12.0)
    args = ap.parse_args()

    settings = get_settings()
    store = VectorStore(get_embedder(settings.embedding_backend, settings.embedding_model), None, "feedback-eval")
    store.reset()
    llm = OpenAICompatibleLLM(settings)
    checker = OpenAICompatibleLLM(settings)
    checker.model = args.checker_model or settings.llm_model
    checker.temperature = 0.0
    assistant = StudyAssistant(store, llm, settings)
    for folder in ("sample_lectures", "sample_lectures_ru"):
        for pdf in sorted((ROOT / "data" / folder).glob("*.pdf")):
            assistant.ingest_file(pdf)

    by_lecture: dict[str, list[Mistake]] = {}
    with open(args.quiz_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("key_confirmed") != "True":
                continue
            options = json.loads(r["options"])
            key = int(r["key"]) - 1
            q = QuizQuestion(r["question"], options, key, r["explanation"], r["source"])
            wrong = options[(key + 1) % 4]  # the simulated student picks the next option
            mistakes = by_lecture.setdefault(r["lecture"], [])
            mistakes.append(Mistake(len(mistakes) + 1, q, wrong))

    rows = []
    for lecture, mistakes in by_lecture.items():
        plan = review_plan(mistakes, store)
        plan_ok = {n: it.citation == m.question.source and bool(it.passage)
                   for it in plan for n in it.questions for m in mistakes if m.number == n}
        explanations = with_retry(explain_mistakes, llm, mistakes, store)
        time.sleep(args.sleep)
        # one checker call per lecture for all its explanations (saves the free daily quota)
        items = [f"Item {m.number}\nSource page:\n{page_text(store, m.question.source)}\nQuestion: {m.question.question}\n"
                 f"Student's (wrong) option: {m.chosen}\nCorrect option: {m.correct}\n"
                 f"Explanation: {explanations[m.number]['why']}\nWhat to re-read: {explanations[m.number]['review']}"
                 for m in mistakes if m.number in explanations]
        verdicts: dict[int, bool] = {}
        if items:
            raw = with_retry(checker.chat, prompts.FEEDBACK_CHECK_SYSTEM,
                             prompts.FEEDBACK_CHECK_USER.format(items="\n\n".join(items)))
            time.sleep(args.sleep)
            for m_ in re.finditer(r"(\d+)\D{0,10}?(GOOD|BAD)", raw.upper()):
                verdicts.setdefault(int(m_.group(1)), m_.group(2) == "GOOD")
        for m in mistakes:
            e = explanations.get(m.number)
            verdict = verdicts.get(m.number) if e else None
            rows.append({"lecture": lecture, "question": m.question.question, "chosen": m.chosen, "correct": m.correct,
                         "source": m.question.source, "review_plan_ok": plan_ok.get(m.number, False),
                         "why": e["why"] if e else "", "review": e["review"] if e else "",
                         "returned": bool(e), "checker_good": verdict,
                         "same_language": bool(e) and detect_language(e["why"]) == detect_language(m.question.question)})
            print(lecture, rows[-1]["returned"], verdict, (e or {}).get("why", "")[:80])

    out = ROOT / "eval" / "results"
    run = "feedback_" + datetime.now().strftime("%Y%m%d_%H%M")
    with open(out / f"{run}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    n = len(rows)
    ret = [r for r in rows if r["returned"]]
    lines = [f"# Quiz feedback evaluation `{run}`", "",
             f"- Quiz questions: {n} with a confirmed key from `{Path(args.quiz_csv).name}`, a wrong option chosen for each",
             f"- Explanations by `{settings.llm_model}` (one call per lecture, asked once more on broken JSON); "
             f"checked by `{checker.model}` (one call per lecture)",
             "", "| Check | Result |", "|---|---|",
             f"| \"What to review\" points to the question's source page and shows its text | {sum(r['review_plan_ok'] for r in rows)}/{n} |",
             f"| Explanation returned | {len(ret)}/{n} |",
             f"| Checker: explanation is correct and supported by the page (GOOD) | {sum(r['checker_good'] is True for r in ret)}/{len(ret)} |",
             f"| Explanation in the language of the question | {sum(r['same_language'] for r in ret)}/{len(ret)} |"]
    bad = [r for r in ret if r["checker_good"] is not True]
    if bad:
        lines += ["", "## Explanations marked BAD", ""] + [
            f"- {r['lecture']}: {r['question']} (chose \"{r['chosen']}\", correct \"{r['correct']}\"): {r['why']}" for r in bad]
    (out / f"{run}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
