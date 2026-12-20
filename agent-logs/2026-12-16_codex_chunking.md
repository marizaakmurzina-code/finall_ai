# Codex · Размер чанка и перекрытие на английских лекциях

**16 декабря 2026 года · UTC**. Внутри вывода команд сохранено местное время.

> Цитатами выделены редакторские пометки о действиях. Личные данные скрыты. Служебные записи и ожидания без вывода опущены. Команды приведены без оболочки Codex. […] обозначает сокращение.

## Сравнение параметров поиска

### 14:35:15 · Пользователь

Почему в нашем проекте размер чанка составляет 400 символов а перекрытие 80. Что будет если использовать 200 или 800 символов? Проверь это на существующих английских лекциях и сравни результаты поиска. Основной код не меняй.


### 14:35:18 · Codex

Проверю, для какой модели выбраны 400 и 80, затем сравню три размера чанка на одних и тех же английских лекциях и вопросах. Основной код оставлю без изменений.

**14:35:21 · PowerShell**

~~~~powershell
git status --short; Get-ChildItem -Name; rg -n "400|overlap|chunk-size|embedding|retrieval-only" study_assistant/config.py eval/run_eval.py DECISIONS.md | Select-Object -First 35; Get-Content agent-logs/README.md -First 20
~~~~

**14:35:21 · Вывод**

~~~~text
fatal: not a git repository (or any of the parent directories): .git
agent-logs
data
eval
experiments
[…]
~~~~

**14:35:25 · PowerShell**

~~~~powershell
Get-Content eval/run_eval.py | Select-Object -Skip 52 -First 53; python -c "import chromadb,fastembed"; Get-ChildItem .. -Name; rg '128|cache|multilingual' study_assistant/embeddings.py; Get-Content eval/questions.jsonl -First 1
~~~~

**14:35:26 · Вывод**

~~~~text
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--retrieval-only", action="store_true", help="skip LLM calls")
    ap.add_argument("--no-judge", action="store_true", help="use key-fact matching only, no LLM judge")
    ap.add_argument("--limit", type=int, default=0, help="evaluate only the first N questions")
[…]
~~~~

**14:35:29 · PowerShell**

~~~~powershell
py -0p; Get-Command python; Get-ChildItem ~\.cache -Name; Get-Content requirements.txt; Get-ChildItem ~/Downloads -Name | Select-String 'venv|study|python'; rg 'CHUNK|TOP_K' study_assistant/config.py
~~~~

> 14:35:29 · Список локальных файлов или процессов опущен.

**14:35:33 · PowerShell**

~~~~powershell
Get-ChildItem -Force -Name; Get-ChildItem ~ -Name -Force | Select-String 'venv|study'; Get-ChildItem ~\.cache\study_assistant -Recurse -Filter *.onnx | Select-Object Length; python -m pip list | Select-String 'chroma|fastembed|onnx'
~~~~

> 14:35:33 · Список локальных файлов или процессов опущен.

**14:35:37 · PowerShell**

~~~~powershell
python -c "import chromadb,fastembed; print(chromadb.__version__)"
~~~~

**14:35:43 · Вывод**

~~~~text
Traceback (most recent call last):
  File "<string>", line 1, in <module>
ModuleNotFoundError: No module named 'chromadb'
~~~~

**14:35:47 · PowerShell**

~~~~powershell
python -m pip install --target "$env:TEMP\study_chunk_deps" chromadb fastembed pypdf python-dotenv openai --quiet --retries 1
~~~~

**14:36:12 · PowerShell**

~~~~powershell
Get-Content study_assistant/chunking.py; Get-Content eval/run_eval.py | Select-Object -Skip 106 -First 41; rg 'CORPUS|QUESTIONS' eval/run_eval.py; Get-ChildItem ~/.cache/study_assistant -Recurse -Filter tokenizer.json | ForEach-Object { (Get-Content $_.FullName -Raw).Substring(0,180) }
~~~~

**14:36:12 · Вывод**

~~~~text
"""Split pages into overlapping chunks. Chunks never cross page boundaries,
so every chunk can be cited as (file, page)."""
from __future__ import annotations

import hashlib
[…]
~~~~

### 14:36:26 · Codex

В локальном токенизаторе multilingual MiniLM указан предел в 128 токенов. Проверю, сколько фрагментов его превышают. Для основного сравнения сохраню перекрытие 80 символов, а отдельно проверю 400 без перекрытия.

**14:36:28 · PowerShell**

~~~~powershell
Get-ChildItem data/sample_lectures -Name; Get-Content eval/run_eval.py | Select-Object -Skip 150 -First 23; rg '^def ' study_assistant/pdf_loader.py; Get-ChildItem "$env:TEMP\study_chunk_deps" -ErrorAction SilentlyContinue | Measure-Object; Get-Content study_assistant/embeddings.py | Select-String 'TextEmbedding' -Context 1,5
~~~~

**14:36:28 · Вывод**

~~~~text
lecture01_intro_ml.pdf
lecture02_linear_models.pdf
lecture03_model_evaluation.pdf
lecture04_neural_networks.pdf
             f"- Questions: {len(rows)} ({sum(r['type'] == 'course' for r in rows)} course-specific, "
[…]
~~~~

**14:36:52 · Вывод**

~~~~text
[notice] A new release of pip is available: 25.0.1 -> 26.3.1
[notice] To update, run: python.exe -m pip install --upgrade pip
~~~~

**14:36:54 · PowerShell**

~~~~powershell
$env:PYTHONPATH="$env:TEMP\study_chunk_deps"; $env:HF_HUB_OFFLINE='1'; $env:ANONYMIZED_TELEMETRY='False'; $env:PYTHONIOENCODING='utf-8'
@'
from pathlib import Path
import os,sys
from eval import run_eval
from study_assistant.pdf_loader import load_pdf
from study_assistant.chunking import chunk_pages
from study_assistant.config import get_settings
from tokenizers import Tokenizer
t=Tokenizer.from_file(str(next((Path.home()/'.cache/study_assistant').rglob('tokenizer.json'))))
limit=t.truncation['max_length']
t.no_padding()
t.no_truncation()
pages=[p for f in run_eval.CORPUS.glob('*.pdf') for p in load_pdf(f)]
lines=['size,overlap,pages,chunks,token_limit,over_limit']
for size,overlap in [(200,80),(400,80),(800,80),(400,0)]:
    os.environ.update(CHUNK_SIZE=str(size),CHUNK_OVERLAP=str(overlap),TOP_K='8')
    if hasattr(get_settings,'cache_clear'): get_settings.cache_clear()
    chunks=chunk_pages(pages,size,overlap)
    lines.append(f'{size},{overlap},{len(pages)},{len(chunks)},{limit},{sum(len(t.encode(c.text).ids)>limit for c in chunks)}')
    sys.argv=['run_eval.py','--retrieval-only','--embedding','multilingual','--tag',f'en_size{size}_o{overlap}']
    run_eval.main()
print(lines)
Path('eval/results/en_chunk_stats.csv').write_text('\n'.join(lines)+'\n')
'@ | python -
~~~~

**14:36:54 · Вывод**

~~~~text
Traceback (most recent call last):
  File "<stdin>", line 3, in <module>
  File "eval\run_eval.py", line 24, in <module>
    from study_assistant import prompts  # noqa: E402
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "study_assistant\__init__.py", line 7, in <module>
    from .rag import StudyAssistant
  File "study_assistant\rag.py", line 9, in <module>
    from .chunking import chunk_pages
  File "study_assistant\chunking.py", line 9, in <module>
    from .pdf_loader import Page
  File "study_assistant\pdf_loader.py", line 10, in <module>
    from pypdf import PdfReader
ImportError: cannot import name 'PdfReader' from 'pypdf' (unknown location)
~~~~

> 14:36:58 · Повторный запуск предыдущей команды за пределами песочницы.

**14:37:18 · Вывод**

~~~~text
Total output lines: 207

Indexed 72 chunks from 4 files
[ 1] rank=1 
[ 2] rank=6 
[ 3] rank=1 
[ 4] rank=1 
[ 5] rank=1 
[ 6] rank=1 
[ 7] rank=1 
[ 8] rank=3 
[ 9] rank=1 
[10] rank=1 
[11] rank=1 
[12] rank=1 
[13] rank=1 
[14] rank=1 
[15] rank=2 
[16] rank=1 
[17] rank=2 
[18] rank=1 
[19] rank=1 
[20] rank=1 
[21] rank=1 
[22] rank=1 
[23] rank=1 
[24] rank=1 
[25] rank=1 
[26] rank=1 
[27] rank=1 
[28] rank=1 
[29] rank=1 
[30] rank=1 
# Evaluation run `retrieval_multilingual_en_size200_o80_20261216_1937`

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Embeddings: `multilingual`, chunk size 200, overlap 80, top-k 8
- LLM: not used (retrieval-only run)
- Query translation: off
- Judge: not used

## Retrieval (is the gold page among the retrieve[…] ge: not used

## Retrieval (is the gold page among the retrieved chunks?)

| Metric | All | Course-specific | General |
|---|---|---|---|
| hit@1 | 86.7% | 76.9% | 94.1% |
| hit@8 | 96.7% | 92.3% | 100.0% |
| MRR | 0.900 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 93.3% | | |

## Retrieval misses

- Q12: What learning rate and number of iterations were used in Lab 2? (gold lecture02_linear_models.pdf p.2, top-1 was lecture04_neural_networks.pdf, p. 2)

Saved eval\results\retrieval_multilingual_en_size400_o0_20261216_1937.csv and .md
['size,overlap,pages,chunks,token_limit,over_limit', '200,80,12,72,128,0', '400,80,12,35,128,0', '800,80,12,19,128,12', '400,0,12,33,128,0']
~~~~

**14:37:22 · PowerShell**

~~~~powershell
Get-ChildItem eval/results/*en_size*.md | ForEach-Object { $_.Name; Get-Content $_.FullName | Select-String '^\| (hit|MRR|Context)|^- Q' }; Get-ChildItem eval/results/*en_size*.csv | ForEach-Object { $_.Name; Import-Csv $_.FullName | Where-Object context_has_keyfacts -eq False | Select-Object -ExpandProperty id }
~~~~

**14:37:23 · Вывод**

~~~~text
retrieval_multilingual_en_size200_o80_20261216_1937.md

- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Query translation: off
| hit@1 | 86.7% | 92.3% | 82.4% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.917 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 93.3% | | |
retrieval_multilingual_en_size400_o0_20261216_1937.md
- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Query translation: off
| hit@1 | 86.7% | 76.9% | 94.1% |
| hit@8 | 96.7% | 92.3% | 100.0% |
| MRR | 0.900 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 93.3% | | |
- Q12: What learning rate and number of iterations were used in Lab 2? (gold lecture02_linear_models.pdf p.2, top-1 was
 lecture04_neural_networks.pdf, p. 2)
retrieval_multilingual_en_size400_o80_20261216_1937.md
- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Query translation: off
| hit@1 | 90.0% | 84.6% | 94.1% |
| hit@8 | 100.0% | 100.0% | 100.0% |
| MRR | 0.933 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 96.7% | | |
retrieval_multilingual_en_size800_o80_20261216_1937.md
- Questions: 30 (13 course-specific, 17 general) from `questions.jsonl`
- Query translation: off
| hit@1 | 66.7% | 61.5% | 70.6% |
| hit@8 | 90.0% | 76.9% | 100.0% |
| MRR | 0.747 | | |
| Context shown to the LLM contains all key facts (threshold 0.65) | 83.3% | | |
- Q13: What was the final training MSE in Lab 2? (gold lecture02_linear_models.pdf p.2, top-1 was lecture01_intro_ml.pd
f, p. 3)
- Q16: What accuracy did the Student Pass Predictor reach and how many records did it use? (gold lecture02_linear_model
s.pdf p.3, top-1 was lecture03_model_evaluation.pdf, p. 2)
- Q17: Which feature had the largest positive coefficient in the Student Pass Predictor? (gold lecture02_linear_models.
pdf p.3, top-1 was lecture03_model_evaluation.pdf, p. 2)
retrieval_multilingual_en_size200_o80_20261216_1937.csv
1
20
retrieval_multilingual_en_size400_o0_20261216_1937.csv
12
28
retrieval_multilingual_en_size400_o80_20261216_1937.csv
28
retrieval_multilingual_en_size800_o80_20261216_1937.csv
12
13
16
17
28
~~~~

### 14:37:26 · Codex

Все четыре прогона завершены. При 400/80 нужная страница нашлась в первой восьмёрке для всех 30 вопросов. Без перекрытия поиск пропустил страницу с параметрами Lab 2. Сохраню сводку со ссылками на результаты.

**14:37:35 · PowerShell**

~~~~powershell
@'
# English lecture retrieval experiment, 2026-12-16

The user asked why the multilingual default uses 400 characters with 80 overlap and how 200 and 800 compare. Codex ran eval/run_eval.py --retrieval-only --embedding multilingual with CHUNK_SIZE and CHUNK_OVERLAP set per row, TOP_K=8, threshold 0.65. Four sample lectures, 30 unchanged English questions. Dependencies installed in a temporary directory. No app changes or LLM calls.

| Size / overlap | Chunks | Hit@1 | Hit@8 | MRR | All key facts in filtered context |
|---|---:|---:|---:|---:|---:|
| [200 / 80](../eval/results/retrieval_multilingual_en_size200_o80_20261216_1937.md) |72|86.7%|100%|0.917|93.3%|
| [400 / 80](../eval/results/retrieval_multilingual_en_size400_o80_20261216_1937.md) |35|90%|100%|0.933|96.7%|
| [800 / 80](../eval/results/retrieval_multilingual_en_size800_o80_20261216_1937.md) |19|66.7%|90%|0.747|83.3%|
| [400 / 0](../eval/results/retrieval_multilingual_en_size400_o0_20261216_1937.md) |33|86.7%|96.7%|0.900|93.3%|

[Token counts](../eval/results/en_chunk_stats.csv) used the cached tokenizer with padding and truncation disabled to count chunks exceeding its configured 128-token limit. Only the 800 setting exceeded it. Removing overlap lost Q12 from the top eight. Keep the default for this corpus. The comparison cannot establish an optimal overlap or answer quality.
'@ | Set-Content -Encoding utf8 agent-logs/2026-12-16_09_codex_chunk_sizes.md; Get-Content eval/results/en_chunk_stats.csv
~~~~

**14:37:35 · Вывод**

~~~~text
size,overlap,pages,chunks,token_limit,over_limit
200,80,12,72,128,0
400,80,12,35,128,0
800,80,12,19,128,12
400,0,12,33,128,0
~~~~

### 14:38:08 · Codex

Проверил экспериментально на существующих английских лекциях. **Текущая конфигурация 400/80 действительно показала лучшие результаты.** Основной код проекта не изменял.

##### 1. Почему выбрали 400 символов?

В нашем проекте используется модель эмбеддингов `paraphrase-multilingual-MiniLM-L12-v2`, у которой максимальная длина входного текста составляет **128 токенов**.

Если чанк превышает этот предел, конец текста обрезается при создании эмбеддинга. В результате модель может потерять важную информацию для поиска.

Эта проблема уже описана в [DECISIONS.md](../DECISIONS.md), пункт W9–W12.

##### 2. Результаты эксперимента

Условия тестирования одинаковые для всех трёх вариантов.

- 4 английские лекции, 12 страниц.
- 30 существующих вопросов из `eval/questions.jsonl`.
- Одна и та же multilingual-модель.
- Перекрытие — 80 символов.
- Top-K = 8.
- Без использования LLM.

| Метрика | 200 символов | 400 символов | 800 символов |
|---|---:|---:|---:|
| Количество чанков | 72 | **35** | 19 |
| Hit@1 | 86,7% | **90%** | 66,7% |
| Hit@8 | 100% | **100%** | 90% |
| MRR | 0,917 | **0,933** | 0,747 |
| Полнота ключевых фактов | 93,3% | **96,7%** | 83,3% |
| Чанки длиннее 128 токенов | 0 | **0** | 12 |

###### Точность поиска с первой попытки (Hit@1)

```text
200   █████████████████░░░  86,7%
400   ██████████████████░░  90,0%
800   █████████████░░░░░░░  66,7%
```

**Что означают метрики**

- **Hit@1** — правильная страница находится на первом месте.
- **Hit@8** — правильная страница присутствует среди восьми найденных фрагментов.
- **MRR** — насколько высоко располагается правильный результат. Чем ближе к единице, тем лучше.
- **Полнота ключевых фактов** — доля вопросов, для которых найденный контекст содержит все ожидаемые ключевые факты.

##### 3. Что происходит при изменении размера?

###### 200 символов — слишком мелкие фрагменты

- Получаем вдвое больше чанков.
- Связанные факты чаще разделяются между фрагментами.
- Поиск хорошо находит конкретные термины, но иногда теряет контекст.

Результат достаточно хороший. Разница с 400 символами по Hit@1 составляет всего один вопрос.

###### 400 символов — лучший баланс

- Все чанки помещаются в ограничение модели.
- Сохраняется достаточно контекста.
- Для всех 30 вопросов правильная страница попала в Top-8.
- Наилучшие показатели MRR и полноты фактов.

###### 800 символов — потеря информации

Из 19 чанков **12 превышают ограничение модели**, то есть примерно 63%.

Например, при таком размере поиск не смог найти правильную страницу даже среди восьми результатов для следующих вопросов.

| ID | Вопрос |
|---|---|
| Q13 | What was the final training MSE in Lab 2? |
| Q16 | What accuracy did the Student Pass Predictor reach and how many records did it use? |
| Q17 | Which feature had the largest positive coefficient in the Student Pass Predictor? |

При 400 символах правильные страницы для всех этих вопросов были найдены.

##### 4. Зачем нужно перекрытие 80 символов?

Перекрытие позволяет сохранить связь между соседними фрагментами.

Условный пример:

```text
Без перекрытия

Чанк 1: [В ходе Lab 2 обучалась линейная модель.]
Чанк 2: [Learning rate составлял 0.01.]
```

```text
С перекрытием

Чанк 1: [В ходе Lab 2 обучалась линейная модель.]
Чанк 2: [В ходе Lab 2 обучалась линейная модель.
         Learning rate составлял 0.01.]
```

Во втором случае поиск может связать параметр обучения с конкретной лабораторной работой.

В нашей реализации перекрытие составляет приблизительно 80 символов, поскольку алгоритм старается переносить целые предложения.

###### Дополнительный эксперимент без перекрытия

Я отдельно проверил, что произойдёт, если отключить перекрытие.

| Метрика | 400 / 0 | 400 / 80 |
|---|---:|---:|
| Количество чанков | 33 | 35 |
| Hit@1 | 86,7% | **90%** |
| Hit@8 | 96,7% | **100%** |
| MRR | 0,900 | **0,933** |
| Полнота ключевых фактов | 93,3% | **96,7%** |

Без перекрытия поиск полностью пропустил правильную страницу для вопроса Q12:

> What learning rate and number of iterations were used in Lab 2?

Таким образом, польза перекрытия подтверждается экспериментом. Однако для доказательства оптимальности именно 80 символов потребуется сравнить дополнительные значения перекрытия.

##### 5. Сохранённые результаты

Все результаты записаны в `eval/results/`.

- [200 символов, overlap 80](../eval/results/retrieval_multilingual_en_size200_o80_20261216_1937.md)
- [400 символов, overlap 80](../eval/results/retrieval_multilingual_en_size400_o80_20261216_1937.md)
- [800 символов, overlap 80](../eval/results/retrieval_multilingual_en_size800_o80_20261216_1937.md)
- [400 символов без перекрытия](../eval/results/retrieval_multilingual_en_size400_o0_20261216_1937.md)
- [Статистика превышения лимита токенов](../eval/results/en_chunk_stats.csv)
- [Сводный отчёт эксперимента](2026-12-16_09_codex_chunk_sizes.md)

##### Вывод

**Рекомендую оставить текущие параметры `chunk_size=400`, `chunk_overlap=80`.**

На нашем английском корпусе они обеспечивают лучший баланс между точностью поиска, сохранением контекста и размером индекса.

Эксперимент оценивает именно качество поиска (Retrieval). Качество генерации конечных ответов LLM в этом эксперименте не измерялось.
