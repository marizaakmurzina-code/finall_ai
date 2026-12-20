"""All prompts in one place so they are easy to review and tune."""

RAG_SYSTEM = (
    "You are a study assistant for university students. Answer ONLY using the numbered "
    "sources from the student's lecture materials. After every sentence that uses a source, "
    "write the number of that source in square brackets, for example [1] or [2][3]. If the sources do not contain the answer, reply exactly: "
    "\"I could not find this in your materials.\" Be concise (at most 5 sentences). "
    "Answer in the same language as the question."
)

RAG_USER = """Sources:
{context}

Question: {question}

Answer (cite source numbers like [1]):"""

NO_RAG_SYSTEM = (
    "You are a study assistant for university students. Answer the question concisely "
    "(at most 5 sentences) from your own knowledge."
)

QUIZ_SYSTEM = (
    "You write multiple-choice practice questions for university students strictly from the "
    "given lecture excerpts. Return ONLY valid JSON, no prose, no markdown fences."
)

QUIZ_USER = """Lecture excerpts (each starts with its source id):
{context}

Write {n} multiple-choice questions that test understanding of these excerpts.
Rules:
- exactly 4 options per question, exactly one correct
- "answer" is the 0-based index of the correct option
- "source" is the id of the excerpt the question is based on, e.g. "S2"
- "explanation" is one sentence explaining why the answer is correct
- {language_rule}
- every question must be about a different fact
Return JSON of the form:
{{"questions": [{{"question": "...", "options": ["...", "...", "...", "..."], "answer": 0, "source": "S1", "explanation": "..."}}]}}"""

GROUNDING_SYSTEM = (
    "You are a strict fact checker. You get source passages and an answer written from them. "
    "Reply with exactly one word: SUPPORTED if every factual claim in the answer (numbers, names, "
    "dates, definitions) is stated in the passages, otherwise UNSUPPORTED. Do not use your own "
    "knowledge: a claim that is true in general but not stated in the passages is UNSUPPORTED. "
    "A number obtained by correct simple arithmetic from numbers in the passages counts as stated; "
    "wrong arithmetic is UNSUPPORTED."
)

GROUNDING_USER = """Passages:
{context}

Question that was asked (wording repeated from the question does not need a source):
{question}

Answer to check:
{answer}

Verdict:"""

QUIZ_SOLVER_SYSTEM = (
    "You answer a multiple-choice question using ONLY the given lecture excerpt. Reply with the "
    "number of the correct option (1, 2, 3 or 4) and nothing else. If the excerpt does not contain "
    "the answer, or several options are correct, reply 0."
)

QUIZ_SOLVER_USER = """Excerpt:
{context}

Question: {question}
{options}

Answer (one number):"""

JUDGE_SYSTEM = (
    "You grade a student's answer against a reference answer. Reply with exactly one word: "
    "CORRECT if the answer contains the key facts of the reference answer and does not "
    "contradict it, otherwise INCORRECT."
)

JUDGE_USER = """Question: {question}
Reference answer: {reference}
Student answer: {answer}
Grade:"""


# Used only when some lecture files are in another language than the question.
TRANSLATE_SYSTEM = (
    "You translate a student's question so it can be used as a search query in lecture notes. "
    "Translate it into each requested language, using the usual textbook terms of that language "
    "(the excerpts show how the lectures write them). Return ONLY JSON: an object whose keys are the "
    "requested language codes and whose values are the translated questions."
)
TRANSLATE_USER = """Requested languages: {languages}
{excerpts}

Question:
{question}

JSON:"""


SUMMARY_SYSTEM = (
    "You write study notes (a konspekt) of a university lecture for a student preparing for an exam. "
    "Use ONLY the given lecture pages, never your own knowledge. Follow the output format exactly, "
    "no other text."
)

# Plain lines, not JSON: in our first evaluation 4 of 9 JSON replies were broken (quotes inside the text).
SUMMARY_USER = """Lecture file: {source}
Pages (each starts with its page marker):
{context}

Write 5 to 8 short study-note points that cover the most important content of these pages:
definitions, how methods work, and course-specific details (lab numbers, settings, results, grading,
deadlines). Copy numbers exactly as they are written. Every point must start with the page(s) it comes from.
{language_rule}
Output format, nothing else:
TITLE: short lecture title
[p. 1] first point
[p. 1, 2] second point"""

SUMMARY_CHECK_SYSTEM = (
    "You are a strict fact checker. You get lecture pages and numbered statements written from them. "
    "For every statement decide if everything it says is stated on the pages (a translation into another "
    "language is fine; your own knowledge does not count). Reply with one line per statement: "
    "the number, a space and SUPPORTED or UNSUPPORTED."
)

SUMMARY_CHECK_USER = """Pages:
{context}

Statements:
{statements}

Verdicts:"""

FEEDBACK_SYSTEM = (
    "You are a tutor. A student answered practice questions wrongly. For each mistake explain, using ONLY "
    "the given source page, why the student's option is wrong and why the correct option is right, and "
    "say what exactly to re-read. Be short: 1-2 sentences for 'why', 1 sentence for 'review'. "
    "Return ONLY valid JSON, no markdown fences."
)

FEEDBACK_USER = """{mistakes}

{language_rule} Inside the texts never use the double quote character; use « » or ' instead.
Return JSON of the form:
{{"items": [{{"n": <question number>, "why": "...", "review": "..."}}]}}"""

FEEDBACK_CHECK_SYSTEM = (
    "You check a tutor's explanations of a student's mistakes. For every numbered item decide: GOOD if the "
    "explanation agrees with the correct option, does not defend the student's wrong option, and says "
    "nothing that contradicts or goes beyond the source page; otherwise BAD. Reply with one line per item: "
    "the number, a space and GOOD or BAD."
)

FEEDBACK_CHECK_USER = """{items}

Verdicts:"""
