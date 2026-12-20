# Session 9 – Stretch goals, Kazakh and the untested language directions (Claude Code, 18 Dec 2026, 16:30–18:30 Almaty time)

Modules: `pdf_loader.py` (OCR), `rag.py` (language detection, translation into several languages),
`quiz.py`, new `summary.py` and `feedback.py`, `prompts.py`, `app.py`, `eval/` (five new or changed scripts,
three new question sets), `scripts/` (Kazakh lecture, scanned copies), `tests/` (73 → 102).
Same honesty rule as sessions 6–8: the prompt is verbatim, commands and outputs are the real ones, shortened
where marked `[...]`. API keys are replaced by `[REDACTED]`. The session was run by the agent at a
teammate's request, not by the module owners.

### The prompt

> Ни одной цели из stretch (конспекты лекций, рекомендации по неверным ответам в квизе, OCR для сканов).
> Не измерено: казахский язык, английский вопрос по русской лекции, тема квиза на другом языке давай это исправим

(It quotes the "What we did not finish" paragraph of our REFLECTION draft.)

### Plan the agent wrote first

1. Measure first: a Kazakh lecture and question sets for the three untested directions, run **before** any
   code change.
2. Fix what the measurement shows; make quiz topics use the same search as questions.
3. Lecture notes, quiz feedback, OCR – each with code checks, tests and its own evaluation script.
4. Plan the Groq quota: 100 requests per day per model, three models (`gpt-oss-120b` answers, `gpt-oss-20b`
   translations, `qwen3.8-27b` judge/checker), so that no model checks its own output.

### 1. Kazakh lecture and 35 new questions, measured before changing code

```
$ python scripts/make_sample_corpus.py          # + data/sample_lectures_kk/lecture06_time_series_kk.pdf
$ for s in kk en_over_ru ru_en_over_kk; do python eval/run_eval.py --retrieval-only \
    --questions eval/questions_$s.jsonl --corpus data/sample_lectures data/sample_lectures_ru data/sample_lectures_kk \
    --tag ${s//_/-}-before; done
kk:            hit@1 42.1%  hit@8 94.7%  key facts in context 68.4%
en-over-ru:    hit@1 100%   hit@8 100%   key facts 100%
ru-en-over-kk: hit@1 50.0%  hit@8 83.3%  key facts 33.3%
```

Per question, 5 of 7 Kazakh questions about English lectures had the *Kazakh* lecture first. The 16 Dec
rule translated only when the top matches were in another **script**; Kazakh and Russian are both Cyrillic,
so Kazakh questions were never translated (DECISIONS W18). English questions about the Russian lecture
already worked.

### 2. Fix: detect the language, translate into every language in scope with one call

`detect_language()` tells Kazakh from Russian by ә ғ қ ң ө ұ ү һ і. If any file in scope is in another
language than the question, one call returns `{"en": ..., "ru": ...}`; each chunk is ranked by its distance
to the question in its own language. Retrieval after (translations by `gpt-oss-20b`, cached):

```
kk:            hit@8 100%  key facts 78.9%
ru-en-over-kk: hit@8 100%  key facts 66.7%
en-over-ru:    hit@1 90%   hit@8 100%  key facts 100%
```

Before keeping it, the agent tried two other rankings on the same cached translations (no API calls):
smallest distance over all versions, and reciprocal rank fusion. Fusion was best for Kazakh (13/19 first)
but worst for English (24/30), so the D18 ranking stayed. It also re-ran the older sets with the 5 original
lectures: English gold page first 25/30 instead of 27/30 (top 8 and key facts unchanged) – the price of
translating every question when lectures are in two languages, written into DECISIONS D19 and README.

While re-running, the agent first converted the old translation cache wrongly (it labelled every entry
"English"; W20). The loader now detects the language of each cached translation.

Answers (`gpt-oss-120b`, judge `qwen3.8-27b`): Kazakh 15/19, English→Russian lecture 10/10,
Russian/English→Kazakh lecture 3/6. The agent read all 7 failures: 5 refusals where the page was found
but not the chunk with the fact, one bad translation («Аңғал болжам» → "fuzzy prediction"), one answer the
judge marked wrong although it is right ("730 − 60 = 670 days for training").

### 3. Quiz topic in another language

`generate_quiz(..., search=assistant.search)`. First measurement (14 topics, 11 cross-language):

```
before: 35/47 excerpts from the right lecture, 1 topic with nothing found
after (translation only): 38/52, 0 topics with nothing found
```

Translation alone barely helped: other lectures' loosely related excerpts still passed the threshold. The
agent tested "only the file of the best match" offline (no API calls): 38/40, 13 of 14 topics clean, and
without translation 33/37, 11 of 14 – so both parts help. Implemented, re-run:

```
after: 46/48 excerpts from the right lecture; 13 topics with only the right lecture; 0 with nothing found
quizzes for 4 Russian topics over English lectures: 3/4 from the right lecture, 12/12 keys confirmed
```

The miss is "обратное распространение ошибки": the right passage is at the threshold even in English.

### 4. OCR

Tesseract (`rus+kaz+eng`) via `pytesseract`, pages rendered with `pypdfium2`, only pages with < 30 characters
of text. The agent's first scanned test files were too clean (0.5–1.1% character errors, retrieval identical
to the originals); it added a "rough" phone-photo profile (W19):

```
$ python eval/run_ocr_eval.py
| lecture02 | scan  | 0.5%  | 18/18 numbers |   | lecture02 | rough | 37.9% | 9/18 |
| lecture05 | scan  | 0.5%  | 18/18 |           | lecture05 | rough | 33.1% | 14/18 |
| lecture06 | scan  | 1.1%  | 10/10 |           | lecture06 | rough | 74.1% | 8/10 |
key facts in context (36 questions): original 31, scan 31, rough 17
```

### 5. Lecture notes and quiz feedback

- Notes: first version returned JSON, like the quiz. Evaluation: **4 of 9 notes failed** with broken JSON
  (W22). Switched to plain lines `[p. N] point`. Second run: 8 of 9 produced, 41 points, all cite an existing
  page, checker 39/41 supported, 7/7 planted wrong statements caught, 63/78 key facts covered. The empty
  reply and two cut-off points were the output-token limit: `gpt-oss-120b` counts its hidden reasoning in
  `max_tokens` (W23); notes now use 2500 tokens.
- Feedback: first run 13/17 explanations returned (one broken JSON reply lost a whole lecture), so a broken
  reply is now asked once more; second run 17/17 returned, 17/17 judged correct by the checker, 17/17 in the
  question's language. To fit the remaining quota, the checker was changed to one call per lecture.

### 6. UI and tests

New tab **Lecture notes** (language choice, download as .md, warnings for unsupported numbers); quiz: topic
in any language, quiz language, "What to review" with the page text, button "Explain my mistakes"; sidebar
reports OCR pages or a missing Tesseract. A new Streamlit test drives quiz → check → review → explain →
notes with a fake LLM. One of its made-up wrong numbers (45%) passed the numeric check as 15 + 30 (W21).

```
$ python3 -m pytest -q
[...] 102 passed
```

### Quota

All three Groq models reached 100/100 requests for the day during this session (`429 ... requests per day
(RPD): Limit 100, Used 100`). The re-check of the notes after the token-limit fix had to wait for the quota (one request comes back every ~14 minutes): lecture 2 (empty reply before) and lecture 3 (cut-off point before) now give 6 complete points each, all pages and numbers confirmed by the code check (`summary-recheck_20261218_1250`).

### What the teammates should check

- The Kazakh lecture and questions were written with the agent; a Kazakh speaker should read them.
- Try OCR on a real scan from your course (needs `brew install tesseract tesseract-lang`).
