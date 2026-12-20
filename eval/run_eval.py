"""Evaluate the RAG pipeline on the sample lecture corpus.

Usage (from the repo root):
    python eval/run_eval.py --retrieval-only        # no LLM needed: retrieval / citation-source metrics
    python eval/run_eval.py                         # full: RAG vs no-RAG baseline, LLM judge
    python eval/run_eval.py --limit 5 --sleep 3     # quick run that respects free-tier rate limits

Writes eval/results/<run>.csv (per question) and eval/results/<run>.md (summary).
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

from study_assistant import prompts  # noqa: E402
from study_assistant.config import get_settings  # noqa: E402
from study_assistant.embeddings import get_embedder  # noqa: E402
from study_assistant.evaluation import (  # noqa: E402
    citation_scores, key_fact_recall, load_questions, parse_judgement, retrieval_rank)
from study_assistant.llm import OpenAICompatibleLLM  # noqa: E402
from study_assistant.rag import StudyAssistant, detect_language  # noqa: E402
from study_assistant.vector_store import VectorStore  # noqa: E402

CORPUS = ROOT / "data" / "sample_lectures"
QUESTIONS = ROOT / "eval" / "questions.jsonl"
RESULTS = ROOT / "eval" / "results"


def with_retry(fn, *args, tries: int = 4, wait: float = 10.0):
    for attempt in range(tries):
        try:
            return fn(*args)
        except Exception as exc:  # rate limits / transient API errors
            if attempt == tries - 1:
                raise
            print(f"  API error ({exc.__class__.__name__}: {exc}); retrying in {wait:.0f}s")
            time.sleep(wait)
            wait *= 2


def pct(values) -> str:
    values = [v for v in values if v is not None]
    return f"{100 * sum(values) / len(values):.1f}%" if values else "n/a"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--retrieval-only", action="store_true", help="skip LLM calls")
    ap.add_argument("--no-judge", action="store_true", help="use key-fact matching only, no LLM judge")
    ap.add_argument("--limit", type=int, default=0, help="evaluate only the first N questions")
    ap.add_argument("--sleep", type=float, default=0.0, help="seconds to wait between API calls")
    ap.add_argument("--no-baseline", action="store_true", help="skip the no-RAG baseline (saves API calls)")
    ap.add_argument("--judge-model", default=None,
                    help="model for the LLM judge (default: same as LLM_MODEL); a different model avoids self-grading")
    ap.add_argument("--questions", default=str(QUESTIONS), help="path to a questions .jsonl file")
    ap.add_argument("--corpus", nargs="+", default=[str(CORPUS)], help="folder(s) with lecture PDFs to index")
    ap.add_argument("--tag", default="", help="extra label for the result file name, e.g. 'ru'")
    ap.add_argument("--with-translation", action="store_true",
                    help="with --retrieval-only: still use the LLM to translate cross-language questions")
    ap.add_argument("--translation-cache", default=None,
                    help="JSON file with question translations from an earlier run (read and updated); saves API calls")
    ap.add_argument("--translator-model", default=None,
                    help="model for question translations (default: LLM_MODEL); another model saves the answer model's quota")
    ap.add_argument("--embedding", default=None, help="override EMBEDDING_BACKEND (multilingual|onnx|hash)")
    args = ap.parse_args()

    if args.embedding:  # set before Settings() so chunk size / threshold defaults follow the backend
        os.environ["EMBEDDING_BACKEND"] = args.embedding
    settings = get_settings()
    settings.verify_answers = "off"  # grounding is measured separately by eval/run_grounding_eval.py
    store = VectorStore(get_embedder(settings.embedding_backend, settings.embedding_model), persist_dir=None, collection="eval")
    store.reset()
    llm = None if args.retrieval_only else OpenAICompatibleLLM(settings)
    judge = None
    if llm and not args.no_judge:
        judge = OpenAICompatibleLLM(settings)
        judge.model = args.judge_model or settings.llm_model
    if args.retrieval_only and not args.with_translation:
        settings.query_translation = "off"
    translator = llm or (OpenAICompatibleLLM(settings) if args.with_translation else None)
    assistant = StudyAssistant(store, translator, settings)
    if translator and args.translator_model:
        assistant.translator = OpenAICompatibleLLM(settings)
        assistant.translator.model = args.translator_model
    cache = Path(args.translation_cache) if args.translation_cache else None
    if cache and cache.exists():
        for q, t in json.loads(cache.read_text(encoding="utf-8")).items():
            # old caches (16 Dec) hold one translation per question as a plain string
            assistant._translations[q] = t if isinstance(t, dict) else {detect_language(t): t}
    for folder in args.corpus:
        for pdf in sorted(Path(folder).glob("*.pdf")):
            assistant.ingest_file(pdf)
    print(f"Indexed {store.count()} chunks from {len(store.sources())} files")

    items = load_questions(args.questions)
    if args.limit:
        items = items[: args.limit]

    def call(fn, *a):
        out = with_retry(fn, *a)
        if args.sleep:
            time.sleep(args.sleep)
        return out

    rows = []
    for item in items:
        retrieved = assistant.search(item.question)
        if args.with_translation and args.retrieval_only and args.sleep:
            time.sleep(args.sleep)
        rank = retrieval_rank(retrieved, item)
        row = {"id": item.id, "type": item.type, "question": item.question, "gold": f"{item.source} p.{item.page}",
               "hit@1": rank == 1, f"hit@{settings.top_k}": rank is not None,
               "mrr": 1 / rank if rank else 0.0,
               "top1": retrieved[0].citation if retrieved else "",
               # would the LLM even see the facts? (chunks that pass the relevance threshold)
               "context_has_keyfacts": key_fact_recall(
                   " ".join(c.text for c in retrieved if c.distance <= settings.max_distance), item.key_facts) == 1.0}
        if llm:
            rag = call(assistant.ask, item.question)
            base = None if args.no_baseline else call(assistant.ask_without_rag, item.question)
            base_text = base.text if base else ""
            cited_gold, cite_prec = citation_scores(rag.cited, item)
            row.update({
                "rag_answer": rag.text, "rag_citations": "; ".join(rag.citations),
                "rag_keyfacts": key_fact_recall(rag.text, item.key_facts),
                "base_answer": base_text,
                "base_keyfacts": key_fact_recall(base_text, item.key_facts) if base else None,
                "cites_gold_page": cited_gold, "citation_precision": cite_prec,
            })
            if not args.no_judge:
                row["base_judge"] = None
                for name, ans in (("rag", rag.text),) + ((("base", base_text),) if base else ()):
                    verdict = call(judge.chat, prompts.JUDGE_SYSTEM, prompts.JUDGE_USER.format(
                        question=item.question, reference=item.reference, answer=ans))
                    row[f"{name}_judge"] = parse_judgement(verdict)
        rows.append(row)
        print(f"[{item.id:>2}] rank={rank} " + (f"rag={row.get('rag_judge', row.get('rag_keyfacts'))} "
                                                f"base={row.get('base_judge', row.get('base_keyfacts'))}" if llm else ""))

    RESULTS.mkdir(parents=True, exist_ok=True)
    run = ("retrieval_" if not llm else "full_") + f"{settings.embedding_backend}_" + (f"{args.tag}_" if args.tag else "") + datetime.now().strftime("%Y%m%d_%H%M")
    with open(RESULTS / f"{run}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    k = settings.top_k
    lines = [f"# Evaluation run `{run}`", "",
             f"- Questions: {len(rows)} ({sum(r['type'] == 'course' for r in rows)} course-specific, "
             f"{sum(r['type'] == 'general' for r in rows)} general) from `{Path(args.questions).name}`",
             f"- Embeddings: `{settings.embedding_backend}`, chunk size {settings.chunk_size}, "
             f"overlap {settings.chunk_overlap}, top-k {k}",
             f"- LLM: `{settings.llm_model}`" if llm else (
                 f"- LLM: `{settings.llm_model}`, used only to translate cross-language questions before the search"
                 if translator else "- LLM: not used (retrieval-only run)"),
             f"- Translations by: `{assistant.translator.model}`" if assistant.translator else "",
             f"- Query translation: {settings.query_translation}"
             + (f" (translations reused from `{cache.name}` where present)" if cache else ""),
             f"- Judge: `{judge.model}`" if judge else "- Judge: not used", "",
             "## Retrieval (is the gold page among the retrieved chunks?)", "",
             "| Metric | All | Course-specific | General |", "|---|---|---|---|"]
    for metric in ("hit@1", f"hit@{k}"):
        lines.append(f"| {metric} | {pct([r[metric] for r in rows])} | "
                     f"{pct([r[metric] for r in rows if r['type'] == 'course'])} | "
                     f"{pct([r[metric] for r in rows if r['type'] == 'general'])} |")
    lines.append(f"| MRR | {sum(r['mrr'] for r in rows) / len(rows):.3f} | | |")
    lines.append(f"| Context shown to the LLM contains all key facts (threshold {settings.max_distance}) | "
                 f"{pct([r['context_has_keyfacts'] for r in rows])} | | |")
    if llm:
        lines += ["", "## Answers: RAG vs no-RAG baseline (same LLM)", "",
                  "| Metric | RAG | No-RAG baseline |", "|---|---|---|"]
        if not args.no_judge:
            lines.append(f"| Answer correctness (LLM judge), all | {pct([r['rag_judge'] for r in rows])} | "
                         f"{pct([r['base_judge'] for r in rows])} |")
            for t in ("course", "general"):
                sub = [r for r in rows if r["type"] == t]
                lines.append(f"| Answer correctness, {t} | {pct([r['rag_judge'] for r in sub])} | "
                             f"{pct([r['base_judge'] for r in sub])} |")
        lines.append(f"| Key-fact recall (string match) | {pct([r['rag_keyfacts'] for r in rows])} | "
                     f"{pct([r['base_keyfacts'] for r in rows])} |")
        lines.append(f"| Answer cites the gold page | {pct([r['cites_gold_page'] for r in rows])} | n/a |")
        lines.append(f"| Citation precision (cited chunks from gold page) | "
                     f"{pct([r['citation_precision'] for r in rows])} | n/a |")
    misses = [r for r in rows if r[f"hit@{k}"] is False]
    if misses:
        lines += ["", "## Retrieval misses", ""] + [f"- Q{r['id']}: {r['question']} (gold {r['gold']}, "
                                                    f"top-1 was {r['top1']})" for r in misses]
    (RESULTS / f"{run}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if cache and assistant._translations:
        cache.write_text(json.dumps(assistant._translations, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nSaved {RESULTS / (run + '.csv')} and .md")


if __name__ == "__main__":
    main()
