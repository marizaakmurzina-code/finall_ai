"""Evaluate lecture notes (study_assistant/summary.py).

For every sample lecture notes are made exactly as in the app, then checked:
* citations: every point names a page that exists in the file (code check);
* numbers: every number in a point is on its cited page (code check, as for answers);
* faithfulness: an independent model sees the cited pages and all points and marks each point
  SUPPORTED / UNSUPPORTED (one call per lecture);
* coverage: share of the facts our evaluation questions ask about (their key facts) that appear in the
  notes; for notes in another language than the lecture only numeric key facts are counted.

Usage:  python eval/run_summary_eval.py --checker-model qwen/qwen3.8-27b
"""
from __future__ import annotations

import argparse
import csv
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
from study_assistant.evaluation import load_questions  # noqa: E402
from study_assistant.llm import OpenAICompatibleLLM  # noqa: E402
from study_assistant.rag import StudyAssistant  # noqa: E402
from study_assistant.summary import SummaryError, page_texts, summarize  # noqa: E402
from study_assistant.vector_store import VectorStore  # noqa: E402
from run_eval import with_retry  # noqa: E402

FOLDERS = ("sample_lectures", "sample_lectures_ru", "sample_lectures_kk")
# questions whose key facts are written in the language of the lecture they are about
FACT_SETS = ("questions.jsonl", "questions_ru.jsonl", "questions_kk.jsonl")
# notes in another language than the lecture (language name -> lecture)
CROSS = [("Russian", "lecture01_intro_ml.pdf"), ("Kazakh", "lecture02_linear_models.pdf")]


def parse_verdicts(text: str, n: int) -> list[bool | None]:
    out: list[bool | None] = [None] * n
    for m in re.finditer(r"(\d+)\D{0,5}?(UNSUPPORTED|SUPPORTED)", text.upper()):
        i = int(m.group(1)) - 1
        if 0 <= i < n and out[i] is None:
            out[i] = m.group(2) == "SUPPORTED"
    return out


def plant(text: str) -> str | None:
    """The statement with its first number changed (e.g. 40% -> 47%), or None if it has no number."""
    m = re.search(r"(?<![\w.,])\d+(?![\d])", text)
    return text[:m.start()] + str(int(m.group(0)) + 7) + text[m.end():] if m else None


def fact_hit(fact: str, text: str) -> bool:
    return any(alt.strip().lower() in text.lower() for alt in fact.split("|"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checker-model", default=None)
    ap.add_argument("--sleep", type=float, default=12.0)
    args = ap.parse_args()

    settings = get_settings()
    store = VectorStore(get_embedder(settings.embedding_backend, settings.embedding_model), None, "summary-eval")
    store.reset()
    llm = OpenAICompatibleLLM(settings)
    checker = OpenAICompatibleLLM(settings)
    checker.model = args.checker_model or settings.llm_model
    checker.temperature = 0.0
    assistant = StudyAssistant(store, llm, settings)
    for folder in FOLDERS:
        for pdf in sorted((ROOT / "data" / folder).glob("*.pdf")):
            assistant.ingest_file(pdf)
    facts: dict[str, dict[str, str]] = {}  # lecture -> key fact -> question type (duplicates counted once)
    for qs in FACT_SETS:
        for it in load_questions(ROOT / "eval" / qs):
            for f in it.key_facts:
                facts.setdefault(it.source, {}).setdefault(f, it.type)

    runs = [(None, s) for s in store.sources()] + CROSS
    rows, summary_rows = [], []
    failed = []
    for language, source in runs:
        try:
            s = summarize(store, llm, source, language)  # summarize() itself asks once more on broken JSON
        except SummaryError as exc:
            failed.append(f"{source} ({language or 'as lecture'}): {exc}")
            print("FAILED", failed[-1])
            time.sleep(args.sleep)
            continue
        time.sleep(args.sleep)
        pages = page_texts(store, source)
        cited = sorted({n for p in s.points for n in p.pages})
        context = "\n\n".join(f"[p. {n}]\n{pages[n]}" for n in cited)
        # control: one planted statement with a wrong number, to see that the checker is not just saying yes
        planted = next((plant(p.text) for p in s.points if plant(p.text)), None)
        texts = [p.text for p in s.points] + ([planted] if planted else [])
        statements = "\n".join(f"{i}. {t}" for i, t in enumerate(texts, start=1))
        try:
            raw = with_retry(checker.chat, prompts.SUMMARY_CHECK_SYSTEM,
                             prompts.SUMMARY_CHECK_USER.format(context=context, statements=statements), tries=2)
        except Exception as exc:  # daily quota of the checker used up: keep the code checks, mark as unchecked
            print("checker failed:", exc)
            raw = ""
        time.sleep(args.sleep)
        all_verdicts = parse_verdicts(raw, len(texts))
        verdicts = all_verdicts[: len(s.points)]
        planted_caught = (all_verdicts[-1] is False) if planted else None
        text = " ".join(p.text for p in s.points)
        own = [(f, t) for f, t in facts.get(source, {}).items() if (language is None or re.fullmatch(r"[\d.,|% ]+", f))]
        covered = sum(fact_hit(f, text) for f, _ in own)
        for i, (p, v) in enumerate(zip(s.points, verdicts), start=1):
            rows.append({"lecture": source, "language": language or "as lecture", "n": i, "point": p.text,
                         "pages": ";".join(map(str, p.pages)), "numbers_ok": not p.unsupported_numbers,
                         "unsupported_numbers": ";".join(p.unsupported_numbers), "checker_supported": v})
        summary_rows.append({
            "lecture": source, "language": language or "as lecture", "points": len(s.points),
            "with_page": sum(bool(p.pages) for p in s.points),
            "numbers_ok": sum(not p.unsupported_numbers for p in s.points),
            "supported": sum(v is True for v in verdicts), "unparsed": sum(v is None for v in verdicts),
            "facts": len(own), "covered": covered, "calls": s.calls, "planted": planted or "",
            "planted_caught": planted_caught})
        print(raw[:300])
        print(summary_rows[-1])

    out = ROOT / "eval" / "results"
    run = "summary_" + datetime.now().strftime("%Y%m%d_%H%M")
    with open(out / f"{run}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    tot = {k: sum(r[k] for r in summary_rows) for k in ("points", "with_page", "numbers_ok", "supported", "facts", "covered")}
    lines = [f"# Lecture notes evaluation `{run}`", "",
             f"- Notes written by `{settings.llm_model}`; points checked by `{checker.model}` against the cited pages",
             "- Coverage = key facts of our evaluation questions about that lecture found in the notes "
             "(notes in another language: numeric key facts only)", "",
             "- Control: in every checker call one extra statement with a wrong number was planted; "
             "a checker that just says yes would miss it", "",
             "| Lecture | Notes language | LLM calls | Points | Cite an existing page | Numbers on the cited page | "
             "Checker: supported | Key facts covered | Planted wrong statement caught |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in summary_rows:
        lines.append(f"| {r['lecture']} | {r['language']} | {r['calls']} | {r['points']} | {r['with_page']}/{r['points']} | "
                     f"{r['numbers_ok']}/{r['points']} | {r['supported']}/{r['points']} | {r['covered']}/{r['facts']} | "
                     f"{ {True: 'yes', False: 'no', None: '-'}[r['planted_caught']] } |")
    caught = [r["planted_caught"] for r in summary_rows if r["planted_caught"] is not None]
    lines.append(f"| **All** | | {sum(r['calls'] for r in summary_rows)} | {tot['points']} | {tot['with_page']}/{tot['points']} | {tot['numbers_ok']}/{tot['points']} | "
                 f"{tot['supported']}/{tot['points']} | {tot['covered']}/{tot['facts']} | {sum(caught)}/{len(caught)} |")
    if failed:
        lines += ["", "## Notes that failed (no usable reply twice)", ""] + [f"- {f}" for f in failed]
    bad = [r for r in rows if r["checker_supported"] is not True or not r["numbers_ok"]]
    if bad:
        lines += ["", "## Points flagged by a check", ""] + [
            f"- {r['lecture']} ({r['language']}), point {r['n']}: {r['point']} "
            f"(checker: {r['checker_supported']}, numbers not on page: {r['unsupported_numbers'] or '-'})" for r in bad]
    (out / f"{run}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
