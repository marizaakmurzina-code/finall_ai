"""Measure the answer-grounding check (study_assistant/grounding.py).

Two sets:
* positives: the 30 real RAG answers saved by a full run of run_eval.py (all judged correct), with the
  passages they cited. The check should say "supported". A flag here is a false alarm.
* negatives: eval/grounding_negatives.jsonl, 14 hand-written WRONG answers (wrong numbers, numbers swapped
  inside the passage, wrong non-numeric facts) attached to the passages of the right page. The check should
  say "unsupported". A pass here is a missed hallucination.

Usage:  python eval/run_grounding_eval.py --answers eval/results/full_onnx_20261215_0619.csv --embedding onnx
        (LLM_MODEL = the checker model; ~38 API calls)
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answers", required=True, help="CSV from a full run_eval.py run")
    ap.add_argument("--embedding", default="onnx", help="backend used in that run (to rebuild the same retrieval)")
    ap.add_argument("--sleep", type=float, default=6.0)
    args = ap.parse_args()
    os.environ["EMBEDDING_BACKEND"] = args.embedding

    from study_assistant.config import get_settings
    from study_assistant.embeddings import get_embedder
    from study_assistant.evaluation import is_gold, load_questions
    from study_assistant.grounding import check_grounding
    from study_assistant.llm import OpenAICompatibleLLM
    from study_assistant.rag import StudyAssistant, extract_citations
    from study_assistant.vector_store import VectorStore
    from run_eval import with_retry

    settings = get_settings()
    store = VectorStore(get_embedder(settings.embedding_backend, settings.embedding_model), None, "grounding-eval")
    store.reset()
    llm = OpenAICompatibleLLM(settings)
    assistant = StudyAssistant(store, llm, settings)
    for pdf in sorted((ROOT / "data" / "sample_lectures").glob("*.pdf")):
        assistant.ingest_file(pdf)
    items = {i.id: i for i in load_questions(ROOT / "eval" / "questions.jsonl")}

    def check(answer, cited, question):
        g = with_retry(check_grounding, answer, cited, llm, "llm", question)
        if g.llm_verdict is not None:
            time.sleep(args.sleep)
        return g

    rows = []
    for r in csv.DictReader(open(args.answers, encoding="utf-8")):
        item = items[int(r["id"])]
        retrieved = store.search(item.question, k=settings.top_k)
        cited = assistant.cited_pages(extract_citations(r["rag_answer"], retrieved))  # as in the app
        g = check(r["rag_answer"], cited, item.question)
        rows.append({"set": "positive", "kind": "real_answer", "qid": item.id, "answer": r["rag_answer"],
                     "status": g.status, "unsupported_numbers": " ".join(g.unsupported_numbers),
                     "caught_by": "", "llm_verdict": g.llm_verdict or ""})
        print(f"[+ {item.id:>2}] {g.status} {g.unsupported_numbers or ''}")
    for line in open(ROOT / "eval" / "grounding_negatives.jsonl", encoding="utf-8"):
        neg = json.loads(line)
        item = items[neg["qid"]]
        cited = assistant.cited_pages([c for c in store.search(item.question, k=settings.top_k) if is_gold(c, item)])
        g = check(neg["answer"], cited, item.question)
        caught = "" if g.ok else ("numeric" if g.unsupported_numbers else "llm")
        rows.append({"set": "negative", "kind": neg["kind"], "qid": item.id, "answer": neg["answer"],
                     "status": g.status, "unsupported_numbers": " ".join(g.unsupported_numbers),
                     "caught_by": caught, "llm_verdict": g.llm_verdict or ""})
        print(f"[- {item.id:>2}] {neg['kind']}: {g.status} (caught by: {caught or 'NOT CAUGHT'})")

    out = ROOT / "eval" / "results"
    run = "grounding_" + datetime.now().strftime("%Y%m%d_%H%M")
    with open(out / f"{run}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    pos = [r for r in rows if r["set"] == "positive"]
    neg = [r for r in rows if r["set"] == "negative"]
    lines = [f"# Grounding check evaluation `{run}`", "", f"- Checker LLM: `{settings.llm_model}`",
             f"- Answers checked: `{Path(args.answers).name}`", "",
             "| Set | n | Marked supported | Marked unsupported / no citation |", "|---|---|---|---|",
             f"| Real correct RAG answers (should pass) | {len(pos)} | {sum(r['status'] == 'supported' for r in pos)} | "
             f"{sum(r['status'] != 'supported' for r in pos)} (false alarms) |",
             f"| Hand-written wrong answers (should fail) | {len(neg)} | "
             f"{sum(r['status'] == 'supported' for r in neg)} (missed) | {sum(r['status'] != 'supported' for r in neg)} |",
             "", "| Kind of wrong answer | n | Caught by numeric check | Caught by LLM check | Missed |", "|---|---|---|---|---|"]
    for kind in ("wrong_number", "swapped_number", "wrong_arithmetic", "wrong_fact"):
        sub = [r for r in neg if r["kind"] == kind]
        lines.append(f"| {kind} | {len(sub)} | {sum(r['caught_by'] == 'numeric' for r in sub)} | "
                     f"{sum(r['caught_by'] == 'llm' for r in sub)} | {sum(not r['caught_by'] for r in sub)} |")
    flagged = [r for r in pos if r["status"] != "supported"]
    if flagged:
        lines += ["", "## False alarms on real answers", ""] + [
            f"- Q{r['qid']}: {r['status']} {('numbers ' + r['unsupported_numbers']) if r['unsupported_numbers'] else ''}"
            f" – {r['answer'][:160]}" for r in flagged]
    (out / f"{run}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
