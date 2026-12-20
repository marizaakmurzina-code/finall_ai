"""Evaluate OCR of scanned lectures (no LLM needed).

The scans in data/sample_scans/ are image-only copies of three sample lectures (English, Russian,
Kazakh; made by scripts/make_scanned_samples.py) in two qualities, "scan" (flatbed scan) and "rough"
(bad phone photo), so the true text of every page is known.
1. Text quality: character error rate (edit distance / length) and the share of the page's numbers
   that survive OCR (numbers are what the course-specific answers depend on).
2. Retrieval: the same questions are asked once with the original PDFs indexed and once with the
   scans indexed instead (all other lectures stay); is the gold page still found?

Usage:  python eval/run_ocr_eval.py
"""
from __future__ import annotations

import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from study_assistant.config import get_settings  # noqa: E402
from study_assistant.embeddings import get_embedder  # noqa: E402
from study_assistant.evaluation import key_fact_recall, load_questions  # noqa: E402
from study_assistant.grounding import numbers_in  # noqa: E402
from study_assistant.pdf_loader import load_pdf  # noqa: E402
from study_assistant.rag import StudyAssistant  # noqa: E402
from study_assistant.vector_store import VectorStore  # noqa: E402

DATA = ROOT / "data"
SCANS = {"lecture02_linear_models.pdf": "sample_lectures",
         "lecture05_clustering_trees_ru.pdf": "sample_lectures_ru",
         "lecture06_time_series_kk.pdf": "sample_lectures_kk"}
QUESTION_SETS = ["questions.jsonl", "questions_ru.jsonl", "questions_kk.jsonl"]


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        cur = [i]
        for j, cb in enumerate(b, start=1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


PROFILES = ("scan", "rough")


def build(settings, profile: str | None) -> StudyAssistant:
    store = VectorStore(get_embedder(settings.embedding_backend, settings.embedding_model), None,
                        f"ocr-{profile or 'text'}")
    store.reset()
    assistant = StudyAssistant(store, None, settings)
    for folder in ("sample_lectures", "sample_lectures_ru", "sample_lectures_kk"):
        for pdf in sorted((DATA / folder).glob("*.pdf")):
            if profile and pdf.name in SCANS:
                assistant.ingest_file(DATA / "sample_scans" / pdf.name.replace(".pdf", f"_{profile}.pdf"))
            else:
                assistant.ingest_file(pdf)
    return assistant


def main() -> None:
    os.environ.setdefault("QUERY_TRANSLATION", "off")
    settings = get_settings()
    settings.query_translation = "off"  # same-language questions only; no LLM in this evaluation
    lines = [f"# OCR evaluation `ocr_{datetime.now():%Y%m%d_%H%M}`", "",
             f"- OCR: Tesseract, languages `{settings.ocr_langs}`, pages rendered at 300 dpi",
             f"- Embeddings: `{settings.embedding_backend}`, top-k {settings.top_k}, threshold {settings.max_distance}",
             "", "## 1. Text quality", "",
             "| Scanned lecture | Quality | Pages | Time | Character error rate | Numbers kept |",
             "|---|---|---|---|---|---|"]
    for (name, folder), profile in [(item, p) for p in PROFILES for item in SCANS.items()]:
        original = {p.page: p.text for p in load_pdf(DATA / folder / name, ocr="off")}
        report: dict = {}
        start = time.time()
        scanned = {p.page: p.text for p in load_pdf(DATA / "sample_scans" / name.replace(".pdf", f"_{profile}.pdf"),
                                                    ocr_langs=settings.ocr_langs, report=report)}
        seconds = time.time() - start
        if report.get("ocr_error"):
            raise SystemExit(report["ocr_error"])
        errors = chars = nums = kept = 0
        for page, text in original.items():
            a, b = normalise(text), normalise(scanned.get(page, ""))
            errors += edit_distance(b, a)
            chars += len(a)
            page_numbers = numbers_in(text)
            nums += len(page_numbers)
            kept += sum(n in b for n in page_numbers)
        lines.append(f"| {name} | {profile} | {len(report['ocr_pages'])}/{len(original)} OCR | {seconds:.1f} s | "
                     f"{100 * errors / chars:.1f}% | {kept}/{nums} |")
        print(lines[-1])

    lines += ["", "## 2. Retrieval: original PDFs vs scans (all 6 lectures indexed)", "",
              "| Question set (questions about the scanned lectures) | Index | Gold page first | Gold page in top-k | Key facts in context |",
              "|---|---|---|---|---|"]
    for profile in (None,) + PROFILES:
        assistant = build(settings, profile)
        for qs in QUESTION_SETS:
            items = [it for it in load_questions(ROOT / "eval" / qs) if it.source in SCANS]
            first = topk = facts = 0
            for it in items:
                gold = it.source.replace(".pdf", f"_{profile}.pdf") if profile else it.source
                hits = assistant.search(it.question)
                ranks = [i for i, h in enumerate(hits) if h.source == gold and h.page == it.page]
                first += bool(ranks and ranks[0] == 0)
                topk += bool(ranks)
                context = " ".join(h.text for h in hits if h.distance <= settings.max_distance)
                facts += key_fact_recall(context, it.key_facts) == 1.0
            n = len(items)
            lines.append(f"| {qs} ({n}) | {f'{profile} (OCR)' if profile else 'original text'} | {first}/{n} | "
                         f"{topk}/{n} | {facts}/{n} |")
            print(lines[-1])
    out = ROOT / "eval" / "results" / f"ocr_{datetime.now():%Y%m%d_%H%M}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("Saved", out)


if __name__ == "__main__":
    main()
