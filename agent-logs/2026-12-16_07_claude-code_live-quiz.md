# Session 7 – Live check of quiz generation (Claude Code, 16 Dec 2026, 16:35–16:50 Almaty time)

Module: `study_assistant/quiz.py`, quiz prompt in `prompts.py`. Same format and same request as session 6
(a teammate asked the agent to run sessions on this part: «давай ты сделаешь это для части иланы , одну или две
сессии вот .»); the agent chose the cases. Writer model here: `openai/gpt-oss-120b` on Groq, i.e. *not* the
model used in the quiz evaluation.

Cases: a Russian topic on the Russian lecture; a Russian topic over all lectures; a topic that is not in the
lectures; 10 questions from one 3-page file.

### 1. First run

```

### RU topic, RU lecture: asked 3, got 3 (1.7s), key positions [1, 3, 4]
 - Why must features be standardized before clustering according to the excerpt?
     -> To prevent features with large scales from dominating distance calculations   [lecture05_clustering_trees_ru.pdf, p. 1]
 - What silhouette coefficient was reported for k = 4 in the excerpt?
     -> 0.62   [lecture05_clustering_trees_ru.pdf, p. 2]
 - According to the description of the k‑means algorithm, when does the iterative process stop?
     -> When the centroids stop changing   [lecture05_clustering_trees_ru.pdf, p. 1]

### RU topic, EN lectures: asked 3, got 3 (1.7s), key positions [3, 3, 2]
 - According to the excerpt, what happens if the learning rate is set too small when using gradient descent?
     -> Training converges very slowly   [lecture02_linear_models.pdf, p. 2]
 - In gradient descent, what role does the learning rate play?
     -> It controls the size of each step taken opposite the gradient   [lecture02_linear_models.pdf, p. 2]
 - In the context of training neural networks, what does one epoch represent?
     -> One full pass over the training data   [lecture04_neural_networks.pdf, p. 2]

### topic not in the materials: asked 3, got 3 (1.9s), key positions [1, 4, 4]
 - According to the lecture, what is a limitation of a single perceptron?
     -> It can only separate classes with a straight line   [lecture04_neural_networks.pdf, p. 1]
 - Given TP = 40, FP = 10, and FN = 20, what is the approximate F1 score reported in the lecture?
     -> 0.73   [lecture03_model_evaluation.pdf, p. 2]
 - What dropout rate and early‑stopping patience were used in Lab 5 according to the lecture?
     -> Dropout rate 0.3, patience 3 epochs   [lecture04_neural_networks.pdf, p. 3]

### 10 questions from one 3-page file: ERROR QuizParseError: LLM did not return JSON
```

Three problems in four cases:

1. **Wrong language.** The Russian lecture got English questions. The quiz prompt never said which language to
   use; in the quiz evaluation the other writer model happened to answer in Russian, so this was not noticed.
2. **Off-topic topic.** "Французская революция 1789 года" produced a quiz about perceptrons and F1. Topic
   search had no relevance threshold (question answering has one).
3. **10 questions: "LLM did not return JSON".** Caused by the agent's own change one hour earlier
   (session 6): with `max_tokens=900` the JSON for 10 questions is cut off in the middle.

(The Russian topic over English lectures worked: gradient-descent questions from lecture 2.)

### 2. Fixes

- prompt: "write the questions, options and explanations in the same language as the excerpts" and "every
  question must be about a different fact";
- `select_chunks(..., max_distance)`: only chunks within the relevance threshold; if none, a new error
  `NoRelevantMaterial` with a message for the student; `app.py` passes the threshold;
- questions are generated in batches of 3 per call, each batch with its own excerpts; a batch that fails to
  parse does not lose the others; duplicate questions are dropped.

One existing test failed after the change, correctly: it fed five identical questions and expected three back,
which the new duplicate filter reduces to one. The test data was fixed, not the filter.

```
$ python -m pytest -q
FAILED tests/test_quiz.py::test_generate_quiz_end_to_end_with_fake_llm - Asse...
1 failed, 63 passed in 2.32s
[test data changed to five different questions]
64 passed in 2.10s
```

### 3. Same cases again

```

### RU topic, RU lecture: asked 3, got 3 (2.1s), key positions [2, 3, 2]
 - Почему перед кластеризацией необходимо стандартизировать признаки?
     -> Стандартизация нужна, иначе признак с большим масштабом будет доминировать в расчёте расстояний   [lecture05_clustering_trees_ru.pdf, p. 1]
 - Какое значение коэффициента силуэта было получено при k=4?
     -> 0.62   [lecture05_clustering_trees_ru.pdf, p. 2]
 - Какие шаги включает алгоритм k‑средних?
     -> Случайный выбор k центроидов, назначение объектов ближайшему центроиду, пересчёт центроидов как среднего их объектов, повтор до стабилизации центроидов   [lecture05_clustering_trees_ru.pdf, p. 1]

### topic not in the materials: NoRelevantMaterial: Nothing about "Французская революция 1789 года" was found in your materials. Try another topic or leave the topic empty.

### 10 questions from one 3-page file: asked 10, got 10 (7.2s), key positions [4, 3, 3, 3, 4, 4, 1, 3, 2, 2]
 - What effect does L1 regularisation (lasso) have on model weights?
     -> It adds the sum of absolute weights and can set some weights exactly to zero.   [lecture03_model_evaluation.pdf, p. 1]
 - Given TP = 40, FP = 10 and FN = 20, what is the classifier's F1 score (rounded to two decimals)?
     -> 0.73   [lecture03_model_evaluation.pdf, p. 2]
 - In 5‑fold cross‑validation, how many times is the model trained?
     -> 5   [lecture03_model_evaluation.pdf, p. 3]
 - According to the bias‑variance decomposition, what does high bias indicate about a model's performance?
     -> It underfits the training data   [lecture03_model_evaluation.pdf, p. 1]
 - What is the typical effect of adding more training data on a model's bias and variance?
     -> Reduces variance but does not fix high bias   [lecture03_model_evaluation.pdf, p. 1]
 - In medical screening, why is recall usually considered more important than precision?
     -> Missing a sick patient is worse than a false alarm   [lecture03_model_evaluation.pdf, p. 2]
 - What characterizes an underfitting model?
     -> High training error and high test error   [lecture03_model_evaluation.pdf, p. 1]
 - What trade‑off is described by the bias‑variance decomposition?
     -> Bias versus variance   [lecture03_model_evaluation.pdf, p. 1]
 - By how many percentage points does logistic regression improve over the majority‑class baseline on the Student Pass Predictor data?
     -> 16   [lecture03_model_evaluation.pdf, p. 3]
 - What does precision measure in classification?
     -> The proportion of predicted positive instances that are actually positive   [lecture03_model_evaluation.pdf, p. 2]
```

Russian questions for the Russian lecture; the off-topic topic is refused with a clear message; 10 of 10
questions in 4 calls (7.2 s), key positions spread.

### 4. Quiz evaluation repeated (prompt changed)

```
$ LLM_MODEL=qwen/qwen3.8-27b python eval/run_quiz_eval.py --solver-model openai/gpt-oss-20b --per-lecture 4
# Quiz evaluation `quiz_20261216_1126`

- Quiz writer: `qwen/qwen3.8-27b`; solver: `openai/gpt-oss-20b`
- Embeddings: `multilingual`; 4 questions requested per lecture, seed 7

| Check | Result |
|---|---|
| Valid questions returned / requested | 17 / 20 |
| Structure OK (4 distinct options, source page resolved) | 17 / 17 |
| Answer key confirmed by independent solver from the source page | 17 / 17 (100%) |
| Solver chose a different option | 0 |
| Solver: not answerable from the cited page / ambiguous | 0 |
```

17 of 20: lecture 4 returned one question, so its first batch of three had failed to parse. The agent tried
to reproduce that batch and got:

```
openai.RateLimitError: Error code: 429 - Rate limit reached for model `qwen/qwen3.8-27b` [...] on requests per
day (RPD): Limit 100, Used 100, Requested 1. Please try again in 14m24s.
```

The daily quota was used up, so the cause was not found. The agent added one retry for a batch that is not
valid JSON (2 more tests, 65 pass) and wrote in README that this retry is **not measured on a real model**.

### What this session showed

- Each of the three bugs needed a real model and an unusual input; none could be found with the fake LLM.
- A fix in one module (`max_tokens` in `llm.py`) broke another (`quiz.py`) within the hour.
- The agent again ran out of API quota in the middle of a diagnosis (see DECISIONS W7, W16).
