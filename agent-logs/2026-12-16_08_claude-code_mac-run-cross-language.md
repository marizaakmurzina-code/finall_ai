# Session 8 – First run on another computer and the cross-language failure (Claude Code, 16 Dec 2026, 17:00–17:25 Almaty time)

Modules: `study_assistant/rag.py`, `prompts.py`, `embeddings.py`, `eval/run_eval.py`, README.
There is no prompt from a person in this session. The input was a report written by another agent session
that had installed and run the app from our zip on a Mac (Safari 17.6, Python 3.12). The agent was asked
to check each point itself before changing anything. Same honesty rule as sessions 6 and 7: commands and
outputs are the real ones, shortened where marked `[...]`.

### The report (shortened)

1. Safari 17.6 shows a white page: `e.keys().toArray is not a function` (Streamlit 1.68). Chrome works.
2. Several Pythons on the Mac: `pip install` put the packages elsewhere, `ImportError: fastembed`.
3. fastembed keeps the 240 MB model in `$TMPDIR/fastembed_cache`, which the system may clean.
4. Groq: `qwen/qwen3.8-27b` daily limit (100 requests) used up, HTTP 429.
5. «Что такое переобучение и как с ним бороться?» over the English lectures: "could not find". The same
   question in English is answered from lecture03. README claims 100% on the cross-language set.

### 1. Reproducing point 5

Distances of the best chunks for the Russian question and for its English version (threshold 0.65):

```
RU: 0.65 lecture01 p.2 | 0.66 lecture03 p.3 | 0.67 ...         -> one irrelevant chunk passes
EN: 0.46 lecture03 p.1 | 0.52 lecture03 p.1 | ...              -> correct page
```

Confirmed. Why did our 10 cross-language questions give 100%? Reading them again: 8 of 10 contain a token
that is the same in both languages ("Lab 2", "Student Pass Predictor", "recall", "dropout", numbers). The
agent had written that set itself the day before. A new set without shared tokens was written,
`eval/questions_ru_crosslingual_concepts.jsonl` (12 questions), and run before any fix:

```
$ python eval/run_eval.py --retrieval-only --questions eval/questions_ru_crosslingual_concepts.jsonl \
    --corpus data/sample_lectures data/sample_lectures_ru --tag ru-concepts-before
| hit@1 | 58.3% |   | hit@8 | 91.7% |   | MRR | 0.697 |
| Context shown to the LLM contains all key facts (threshold 0.65) | 58.3% |
```

### 2. Fix, first version: translate the question, merge by smallest distance

`StudyAssistant.search()`: if the best matches are in another script than the question, one LLM call
translates the question into the language of the lectures; both result lists are merged.

```
| hit@1 | 75.0% |   | hit@8 | 91.7% |   | Context ... | 83.3% |
- Q302: Как работает обратное распространение ошибки? (gold lecture04 p.2, top-1 was lecture03 p. 1)
```

Better, but Q302 is still missed. Looking at it:

```
302 raw: [('03_model p. 1', 0.53), ('02_linear p. 3', 0.54), ('03_model p. 2', 0.54), ...]
    tr : How does backpropagation work?
    new: [... 4 wrong cross-language matches at 0.53-0.56 ..., ('04_neural p. 2', 0.56)]
```

A wrong Russian-to-English match at 0.53 beats the right English-to-English match at 0.56. Cross-language
distances are not comparable with same-language ones. Four ways of merging, measured offline on the 12
questions with the same translations:

```
orig         hit1 7  hit8 11 ctx 7
min          hit1 9  hit8 11 ctx 10
trans_only   hit1 11 hit8 12 ctx 10
trans_first  hit1 11 hit8 12 ctx 10
```

### 3. The agent's second version broke a case it had not looked at

"Translated results first" was implemented. Then a check on the *same-language* sets with a spy LLM:

```
eval/questions.jsonl translation calls: 3
eval/questions_ru.jsonl translation calls: 2
4 How much does the final project count towards the final grade? | gold lecture01
   [('lecture01', 'lat', 0.22), ('lecture05', 'cyr', 0.53), ('lecture05', 'cyr', 0.55), ...]
```

With both lecture languages in the index, an English question whose answer is found at distance 0.22 would
be "translated" (two of its top three matches are from the Russian lecture) and the Russian matches would
be put first. Final rule: same-language matches of either query go first, sorted by distance;
cross-language matches only fill the remaining places. Result on all four sets (gold page first / in top 8
/ retrieved text has the key facts):

```
questions.jsonl                          30  hit1 27 hit8 30 ctx 29   (before: 27 / 30 / 29)
questions_ru.jsonl                       12  hit1 11 hit8 12 ctx 12   (before: 10 / 12 / 12)
questions_ru_crosslingual.jsonl          10  hit1 8  hit8 10 ctx 10   (before: 9 / 10 / 10)
questions_ru_crosslingual_concepts.jsonl 12  hit1 10 hit8 12 ctx 10   (before: 7 / 11 / 7)
```

So the final rule is slightly worse on the new set than "translated first" (10 instead of 11) and one
question worse on the old cross-language set, but it does not damage same-language questions.

### 4. Answers on the new set

```
$ LLM_MODEL=openai/gpt-oss-120b python eval/run_eval.py --no-baseline --judge-model openai/gpt-oss-20b \
    --translation-cache eval/results/translations_gpt-oss-120b.json \
    --questions eval/questions_ru_crosslingual_concepts.jsonl [...] --tag ru-concepts-translated --sleep 6
| Answer correctness (LLM judge), all | 83.3% |
| Answer cites the gold page | 83.3% |
302 judge False | Как работает обратное распространение ошибки? | I could not find this in your materials.
304 judge False | Что такое регуляризация и какие виды бывают? | [...] Один из основных видов — L1 [...]
```

Both misses have the right passage at distance 0.64–0.68 even for the English translation: a short
definition question is weak for this embedding model in any language. Not fixed. `--translation-cache`
was added so that repeated runs do not spend the daily quota on the same 12 translations.

### 5. The other points

- Point 3 checked in the fastembed source: default cache is `tempfile.gettempdir()/fastembed_cache`. The
  embedder now passes `cache_dir=~/.cache/study_assistant/fastembed` (or `EMBEDDING_CACHE_DIR`). Test added.
- Point 2: README and the guide now use `python3 -m pip`, `python3 -m streamlit`, `python3 -m pytest`.
- Point 1 could **not** be reproduced here (no Safari). README says to use Chrome, Firefox or Edge and that
  a newer Safari was not tested. The Streamlit version was not pinned, because we could not test which
  older version works in Safari 17.
- Point 4: README now says how many calls one question costs and what to do on a free key.

```
$ python -m pytest -q
73 passed in 3.20s
```

### What we take from this session

- A test set written by the author of a feature measured what the author expected (W17).
- One run by someone else on another computer found five problems that 65 passing tests did not.
- Not done: answers on the new set before the fix, English question over a Russian lecture, Safari.
