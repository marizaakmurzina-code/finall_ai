# Session 3 – API keys and the full RAG vs no-RAG evaluation (Claude Code, 15 Dec 2026, 10:42–11:25)

Same format: prompts verbatim, commands and outputs as actually run. **API keys and the provider's organisation
id are replaced by `[REDACTED]`.** Raw evaluation logs are in `raw/`.

---

**Agent:** (instructions for a free Google Gemini key – the only LLM provider reachable from the agent's sandbox
at that moment.)

**User:** `[REDACTED – Gemini API key]`

### 1. Gemini: key works for listing models, not for generating

```
$ curl -s https://generativelanguage.googleapis.com/v1beta/openai/models -H "Authorization: Bearer [REDACTED]"
['models/gemini-2.5-flash', 'models/gemini-flash-latest', 'models/gemma-4-31b-it', [...]]
$ LLM_MODEL=gemini-2.5-flash python -c "<ask one question>"
openai.PermissionDeniedError: Error code: 403
$ curl -s .../v1beta/openai/chat/completions [...] -d '{"model":"gemini-2.5-flash","messages":[{"role":"user","content":"Say hi"}]}'
{ "error": { "code": 403,
  "message": "The Gemini API free tier is not available for this project. To use the Gemini API, please set up
   billing to upgrade to the paid tier at https://aistudio.google.com/billing. [...]",
  "status": "PERMISSION_DENIED" } }
```

Same answer for `gemma-4-31b-it`, `gemini-2.5-flash-lite`, `gemini-3.1-flash-lite` (DECISIONS W8).

**Agent:** (explained the error, proposed Groq, asked for permission to open `api.groq.com` in the sandbox
network; the user approved.)

**User:** `[REDACTED – Groq API key]`

### 2. Groq: pick a model

```
$ curl -s https://api.groq.com/openai/v1/models -H "Authorization: Bearer [REDACTED]"
['allam-2-7b', [...], 'openai/gpt-oss-120b', 'openai/gpt-oss-20b', 'openai/gpt-oss-safeguard-20b',
 'qwen/qwen3.8-27b', 'whisper-large-v3', 'whisper-large-v3-turbo']

== openai/gpt-oss-120b
'The Lab 2 experiment used a learning rate of 0.01 and ran gradient descent for 500 iterations [1].'
['lecture02_linear_models.pdf, p. 2'] 0.8          <- seconds
(no-RAG) 'I’m sorry, but I don’t have that information.'
== qwen/qwen3.8-27b
'In Lab 2, linear regression was trained with a learning rate of 0.01 [1]. The training process ran for 500
iterations [1].' ['lecture02_linear_models.pdf, p. 2'] 0.7
(no-RAG) 'The specific train/test split and random_state values depend on the particular course and lab [...]
a very common convention [...] is to use an 80/20 split (0.8/0.2) with a random_state of 42 [...]'
```

### 3. Run 1 crashed and lost everything (DECISIONS W7)

```
$ LLM_MODEL=openai/gpt-oss-120b python eval/run_eval.py --sleep 2
[ 1] rank=1 rag=True base=True
[...]
[18] rank=1 rag=True base=True
Traceback (most recent call last): [...]
openai.RateLimitError: Error code: 429 - Rate limit reached for model `openai/gpt-oss-120b` in organization
`org_[REDACTED]` service tier `on_demand` on requests per day (RPD): Limit 100, Used 100, Requested 1.
Please try again in 14m24s.
```

The agent had not checked the free-tier limits: one run = 30 × (RAG + baseline + 2 judge calls) = 120 requests,
the limit is 100 per day per model. `run_eval.py` writes results only at the end, so 18 finished questions were
lost. (raw log: `raw/eval_run1_gpt-oss-120b_crashed.log`)

Check the limits of the other models:

```
== qwen/qwen3.8-27b      x-ratelimit-limit-requests: 100   x-ratelimit-limit-tokens: 8000
== openai/gpt-oss-20b    x-ratelimit-limit-requests: 100   x-ratelimit-limit-tokens: 8000
```

Fix: new option `--judge-model` in `eval/run_eval.py`; answers from one model (60 calls), grading by another
(60 calls). Side benefit: the model no longer grades its own answers.

### 4. Run 2 – the reported result

```
$ LLM_MODEL=qwen/qwen3.8-27b python eval/run_eval.py --judge-model openai/gpt-oss-20b --sleep 8
[...]
  API error (RateLimitError: Error code: 429 - Request too large for model `qwen/qwen3.8-27b` [...] on output
  tokens per minute (OTPM): Limit 1000, Requested 1576. [...]); retrying in 10s
[...]
# Evaluation run `full_onnx_20261215_0619`
- Questions: 30 (13 course-specific, 17 general)
- Embeddings: `onnx`, chunk size 800, overlap 150, top-k 4
- LLM: `qwen/qwen3.8-27b`
- Judge: `openai/gpt-oss-20b`

| Metric | All | Course-specific | General |
| hit@1 | 96.7% | 92.3% | 100.0% |
| hit@4 | 100.0% | 100.0% | 100.0% |
| MRR | 0.983 | | |

| Metric | RAG | No-RAG baseline |
| Answer correctness (LLM judge), all | 100.0% | 56.7% |
| Answer correctness, course | 100.0% | 7.7% |
| Answer correctness, general | 100.0% | 94.1% |
| Key-fact recall (string match) | 100.0% | 70.0% |
| Answer cites the gold page | 100.0% | n/a |
| Citation precision (cited chunks from gold page) | 100.0% | n/a |
```

(raw log: `raw/eval_run2_qwen_judge-gpt-oss-20b.log`; per-question CSV in `eval/results/`.) One request hit the
tokens-per-minute limit and succeeded on retry.

### 5. Hand check of the judge

```
3  base=False | RAG: In all labs of this course, an 80/20 train/test split is used [2]. The random_state is set
   to 42 [...] lecture01_intro_ml.pdf, p. 2 | BASE: The specific train/test split and random_state values depend
   entirely on which university course [...]
13 base=False | RAG: The final training MSE in Lab 2 was 3.2 [1][4]. lecture02_linear_models.pdf, p. 2 | BASE: I
   do not have access to your specific university course materials [...]
21 base=True  | RAG: [...] precision is calculated as 40 / 50, which equals 0.80 [1]. The recall [...] 0.67 [1].
   lecture03_model_evaluation.pdf, p. 2 | BASE: Precision is calculated as TP / (TP + FP), which equals 40 / 50 =
   0.8. Recall [...] ≈ 0.667.
29 base=False | RAG: In Lab 5, the dropout rate was 0.3 [1]. The early stopping patience was set to 3 epochs [1].
   lecture04_neural_networks.pdf, p. 3 | BASE: I do not have access to the specific materials or code for "Lab 5"
30 base=False | RAG: RAG combines a retriever with a large language model [1]. [...] | BASE: Retrieval-Augmented
   Generation (RAG) enhances large language models by first retrieving relevant external documents [...]
```

Observations written into README and DECISIONS:
- the only course-specific question the baseline got right (Q21) is a calculation it can do without the lecture;
- Q30 baseline is a reasonable description of RAG but was graded INCORRECT → the judge is strict;
- **100% with RAG means the test set is too easy** (12 clean pages, gold page always in the top 4), not that the
  app is perfect.

Before packaging:

```
$ python -m pytest -q
34 passed in 1.40s
$ grep -rn "gsk_\|AIza[0-9A-Za-z]" .       # key scan over the repo
(no matches)
```
