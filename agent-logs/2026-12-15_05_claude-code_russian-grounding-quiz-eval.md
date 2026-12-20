# Session 5 – Review notes: Russian, answer check, quiz evaluation (Claude Code, 15 Dec 2026, 16:47–17:45)

Same format as the other logs: prompt verbatim, commands and outputs as actually run, `[...]` marks cuts.

---

**User (review notes pasted as received):**

> 4. Слабая поддержка русского языка по умолчанию
> Модель all-MiniLM-L6-v2 ориентирована на английский язык. Для русскоязычных лекций предусмотрена альтернативная многоязычная модель, но её необходимо отдельно настроить и проверить.
> 5. Не гарантируется достоверность всех ответов
> Код проверяет номера источников, но не проверяет, действительно ли содержание ответа подтверждается указанным отрывком. LLM всё ещё может галлюцинировать или отвечать без корректной ссылки.
> 6. Квизы отдельно не оценены
> Есть тесты обработки JSON и проверки структуры вопросов, но нет отдельной оценки правильности сгенерированных вопросов и ответов.
> 7. Две версии GUIDE_RU.md отличаются [...] Коммиты должны отражать реальную работу каждой участницы, а не имитировать историю разработки.

### 1. Russian (note 4)

Added a Russian lecture (`data/sample_lectures_ru/`), 12 Russian questions and 10 Russian questions about the
English lectures; added the `multilingual` backend (fastembed, ONNX). First comparison, chunks of 800 characters:

```
== onnx EN30          | hit@1 | 93.3% | hit@4 | 100.0% |
== onnx RU            | hit@1 | 66.7% | hit@4 | 100.0% |
== onnx RU->EN        | hit@1 |  0.0% | hit@4 |  10.0% |
== multilingual EN30  | hit@1 | 66.7% | hit@4 |  90.0% |
== multilingual RU    | hit@1 | 91.7% | hit@4 | 100.0% |
== multilingual RU->EN| hit@1 | 50.0% | hit@4 |  70.0% |
```

Multilingual was worse on English and weak cross-language. Listing the model's properties showed why:

```
sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 384 0.22 Text embeddings, [...] Multilingual
(~50 languages), 128 input tokens truncatio[n]
```

Two alternatives tried:

```
== MiniLM-multi chunk400    EN 90.0% / 96.7%   RU 83.3% / 100%   RU->EN 90.0% / 100%     (hit@1 / hit@4)
== mpnet-multi chunk800     EN 80.0% / 86.7%   RU 83.3% / 100%   RU->EN 50.0% /  80.0%
```

→ multilingual MiniLM with 400-character chunks became the default (DECISIONS D12, W9). Threshold measured
the same way as before: best-chunk distance ≤ 0.55 for 51 of 52 questions, off-topic questions ≥ 0.71 → 0.65.

Answer-level runs (answers qwen3.8-27b, judge gpt-oss-120b, no baseline to save quota):

```
full_multilingual_ru_20261215_1206              Answer correctness 91.7% | key facts 100% | cites gold 100%
full_multilingual_ru-crosslingual_20261215_1209 Answer correctness 100%  | key facts 100% | cites gold 100%
not judged correct: 107 Чему был равен коэффициент силуэта [...] | Коэффициент силуэта в лабораторной работе 6
составил 0,62 [3].      <- correct answer; judge error (W11)
```

English with the new default (no judge, quota):

```
full_multilingual_en-default-config_20261215_1217   key-fact recall 90.0% | cites gold page 90.0%
1  True  0.0 | I could not find this in your materials.
12 False 0.0 | I could not find this in your materials.
28 True  0.0 | I could not find this in your materials.
```

Context check without an LLM, by number of chunks and threshold:

```
k th    English                      RU     RU->EN   off-topic refused
4 0.65  26/30 [1, 12, 20, 28]        12/12  10/10    8/8
8 0.65  29/30 [28]                   12/12  10/10    8/8
8 0.8   30/30                        12/12  10/10    6/8
```

→ top-k raised to 8 for the multilingual backend; threshold kept at 0.65 because 0.8 lets off-topic questions
through. Answer-level run not repeated (W10).

### 2. Answer check (note 5)

New module `study_assistant/grounding.py`; 12 new tests. Evaluation:

```
$ LLM_MODEL=openai/gpt-oss-20b python eval/run_grounding_eval.py --answers eval/results/full_onnx_20261215_0619.csv --embedding onnx
| Real correct RAG answers (should pass)    | 30 | 30 | 0 (false alarms) |
| Hand-written wrong answers (should fail)  | 14 | 0 (missed) | 14 |
| wrong_number   | 6 | 6 | 0 | 0 |      (caught by numeric / by LLM / missed)
| swapped_number | 2 | 0 | 2 | 0 |
| wrong_fact     | 6 | 0 | 6 | 0 |
```

### 3. Quiz evaluation (note 6)

```
$ LLM_MODEL=qwen/qwen3.8-27b python eval/run_quiz_eval.py --solver-model openai/gpt-oss-20b --per-lecture 4
| Valid questions returned / requested | 20 / 20 |
| Structure OK (4 distinct options, source page resolved) | 20 / 20 |
| Answer key confirmed by independent solver from the source page | 20 / 20 (100%) |
```

The agent then read all 20 questions: keys correct, but the right answer was option 2 in 14 of 20 →
`shuffle_options` added (D15).

### 4. Guide (note 7)

The sentence advising to spread commits over several days "so the history looks like real work" was removed
from the guide; one copy of the guide is kept.

### Final state

```
$ python -m pytest -q
52 passed in 2.59s
```

### Follow-up, 16 Dec 2026 (quota restored)

**User:** Давай продолжим

```
$ LLM_MODEL=qwen/qwen3.8-27b python eval/run_eval.py --corpus data/sample_lectures data/sample_lectures_ru \
    --tag en-default-k8 --no-baseline --judge-model openai/gpt-oss-20b --sleep 8
# Evaluation run `full_multilingual_en-default-k8_20261216_1103`
- Embeddings: `multilingual`, chunk size 400, overlap 80, top-k 8
| hit@1 | 90.0% |   | hit@8 | 100.0% |
| Context shown to the LLM contains all key facts (threshold 0.65) | 96.7% |
| Answer correctness (LLM judge), all | 96.7% |
| Answer cites the gold page | 96.7% |
[28] rank=1 rag=False
28 | I could not find this in your materials.
```

29/30, exactly what the context check had predicted the day before. README section 3 and DECISIONS W10 updated.
