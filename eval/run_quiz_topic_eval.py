"""Evaluate quiz topics written in another language than the lecture.

For each topic we know which lecture it is about. The excerpts the quiz would be written from are
selected twice: with the embedding search alone (before 18 Dec) and with the app's search, which
translates the topic like a question (DECISIONS.md D21). Then quizzes are generated for some
cross-language topics and an independent solver checks the answer keys from the cited page.

Usage:  python eval/run_quiz_topic_eval.py --translator-model openai/gpt-oss-20b --solver-model qwen/qwen3.8-27b --generate 4
"""
from __future__ import annotations

import argparse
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
from study_assistant.quiz import QuizParseError, generate_quiz, select_chunks  # noqa: E402
from study_assistant.rag import StudyAssistant, detect_language  # noqa: E402
from study_assistant.vector_store import VectorStore  # noqa: E402
from run_eval import with_retry  # noqa: E402
from run_quiz_eval import parse_choice  # noqa: E402

L = {"en1": "lecture01_intro_ml.pdf", "en2": "lecture02_linear_models.pdf", "en3": "lecture03_model_evaluation.pdf",
     "en4": "lecture04_neural_networks.pdf", "ru": "lecture05_clustering_trees_ru.pdf", "kk": "lecture06_time_series_kk.pdf"}
TOPICS = [  # (topic, lecture it is about)
    ("градиентный спуск", L["en2"]),
    ("переобучение и регуляризация", L["en3"]),
    ("обратное распространение ошибки", L["en4"]),
    ("точность и полнота классификатора", L["en3"]),
    ("k-means clustering", L["ru"]),
    ("decision trees and random forests", L["ru"]),
    ("time series forecasting", L["kk"]),
    ("временные ряды", L["kk"]),
    ("кездейсоқ орман", L["ru"]),
    ("градиенттік түсу", L["en2"]),
    ("нейрондық желілер", L["en4"]),
    # same language as the lecture, to see that nothing got worse
    ("gradient descent", L["en2"]),
    ("кластеризация", L["ru"]),
    ("уақыттық қатарлар", L["kk"]),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--translator-model", default=None)
    ap.add_argument("--solver-model", default=None)
    ap.add_argument("--translation-cache", default=str(ROOT / "eval" / "results" / "translations_multi_gpt-oss-20b.json"))
    ap.add_argument("--generate", type=int, default=0, help="generate quizzes for the first N cross-language topics")
    ap.add_argument("--sleep", type=float, default=12.0)
    args = ap.parse_args()

    settings = get_settings()
    store = VectorStore(get_embedder(settings.embedding_backend, settings.embedding_model), None, "quiz-topic")
    store.reset()
    llm = OpenAICompatibleLLM(settings)
    assistant = StudyAssistant(store, llm, settings)
    if args.translator_model:
        assistant.translator = OpenAICompatibleLLM(settings)
        assistant.translator.model = args.translator_model
    cache = Path(args.translation_cache)
    if cache.exists():
        assistant._translations.update(json.loads(cache.read_text(encoding="utf-8")))
    for folder in ("sample_lectures", "sample_lectures_ru", "sample_lectures_kk"):
        for pdf in sorted((ROOT / "data" / folder).glob("*.pdf")):
            assistant.ingest_file(pdf)

    k = 4  # what the app selects for a quiz of up to 4 questions
    lines = [f"# Quiz topic in another language `quiz-topic_{datetime.now():%Y%m%d_%H%M}`", "",
             f"- 6 lectures indexed (4 English, 1 Russian, 1 Kazakh); {k} excerpts selected per topic, threshold {settings.max_distance}",
             f"- Translations by `{assistant.translator.model if assistant.translator else settings.llm_model}`", "",
             "- Before = embedding search over all files (until 18 Dec); after = topic translated like a question "
             "(D19) and only the file of the best match used (D21)", "",
             "| Topic | Lecture | Before: excerpts from that lecture | After: excerpts from that lecture |",
             "|---|---|---|---|"]
    totals = {"before": [0, 0, 0, 0], "after": [0, 0, 0, 0]}  # right, selected, topics with nothing, all right
    cross_topics = []
    for topic, lecture in TOPICS:
        cells = []
        for name, search in (("before", None), ("after", assistant.search)):
            if search is None:  # the selection as it was before 18 Dec: plain search over all files
                chunks = [h for h in store.search(topic, k=k) if h.distance <= settings.max_distance]
            else:
                chunks = select_chunks(store, None, topic, k=k, max_distance=settings.max_distance, search=search)
            right = sum(c.source == lecture for c in chunks)
            totals[name][0] += right
            totals[name][1] += len(chunks)
            totals[name][2] += not chunks
            totals[name][3] += bool(chunks) and right == len(chunks)
            cells.append(f"{right}/{len(chunks)}" + (" (nothing found)" if not chunks else ""))
        same = detect_language(topic) == assistant.source_language(lecture)
        if not same:
            cross_topics.append((topic, lecture))
        lines.append(f"| {topic}{'' if not same else ' (same language)'} | {lecture} | {cells[0]} | {cells[1]} |")
        print(lines[-1])
    for name in ("before", "after"):
        r, n, empty, all_right = totals[name]
        lines.append(f"| **All {len(TOPICS)} topics, {name}** | | {r}/{n} excerpts from the right lecture; "
                     f"{all_right} topics with only the right lecture; {empty} topic(s) with nothing found | |")
    cache.write_text(json.dumps(assistant._translations, ensure_ascii=False, indent=1), encoding="utf-8")

    if args.generate:
        solver = OpenAICompatibleLLM(settings)
        solver.model = args.solver_model or settings.llm_model
        solver.temperature = 0.0
        lines += ["", f"## Quizzes for {args.generate} cross-language topics (3 questions each, language: as the lecture)", "",
                  "| Topic | Questions | From the right lecture | In the lecture's language | Key confirmed by solver |",
                  "|---|---|---|---|---|"]
        for topic, lecture in cross_topics[: args.generate]:
            try:
                quiz = with_retry(generate_quiz, store, llm, 3, None, topic, 7, settings.max_distance, assistant.search)
            except QuizParseError as exc:
                lines.append(f"| {topic} | failed: {exc} | | | |")
                continue
            time.sleep(args.sleep)
            right = sum(q.source.startswith(lecture) for q in quiz)
            lang = sum(detect_language(q.question) == assistant.source_language(lecture) for q in quiz)
            confirmed = 0
            for q in quiz:
                m = re.match(r"(.+), p\. (\d+)$", q.source)
                if not m:
                    continue
                page = "\n".join(c.text for c in store.get_source_chunks(m.group(1)) if c.page == int(m.group(2)))
                raw = with_retry(solver.chat, prompts.QUIZ_SOLVER_SYSTEM, prompts.QUIZ_SOLVER_USER.format(
                    context=page, question=q.question,
                    options="\n".join(f"{i}. {o}" for i, o in enumerate(q.options, start=1))))
                confirmed += parse_choice(raw) == q.answer + 1
                time.sleep(args.sleep)
                print(f"  {topic} | {q.source} | {q.question[:70]}")
            lines.append(f"| {topic} | {len(quiz)} | {right}/{len(quiz)} | {lang}/{len(quiz)} | {confirmed}/{len(quiz)} |")
            print(lines[-1])

    out = ROOT / "eval" / "results" / f"quiz-topic_{datetime.now():%Y%m%d_%H%M}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
