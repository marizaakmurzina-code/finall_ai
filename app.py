"""Streamlit UI for the AI Study Assistant.

Run:  streamlit run app.py
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from study_assistant import build_assistant, get_settings
from study_assistant.feedback import explain_mistakes, find_mistakes, review_plan
from study_assistant.llm import DailyLimitReached
from study_assistant.quiz import QuizParseError, generate_quiz
from study_assistant.summary import SummaryError, summarize

DATA_DIR = Path(__file__).parent / "data"
SAMPLE_DIRS = [DATA_DIR / "sample_lectures", DATA_DIR / "sample_lectures_ru", DATA_DIR / "sample_lectures_kk"]
LANGUAGES = {"As in the lecture": None, "English": "English", "Русский": "Russian", "Қазақша": "Kazakh"}

st.set_page_config(page_title="AI Study Assistant", page_icon="📚", layout="wide")


def error_text(prefix: str, exc: Exception) -> str:
    """Short, readable message for LLM errors instead of the raw API response."""
    from openai import RateLimitError

    if isinstance(exc, DailyLimitReached):
        when = f"in {exc.retry_after}" if exc.retry_after else "later"
        return (f"Daily request limit for model {exc.model} is used up. "
                f"Try again {when} or set another model in LLM_MODEL.")
    if isinstance(exc, RateLimitError):
        return "Too many requests to the model right now. Please wait a minute and try again."
    return f"{prefix}: {exc}"


@st.cache_resource
def get_assistant():
    return build_assistant(get_settings())


assistant = get_assistant()
settings = assistant.settings

# ---------------- sidebar: materials ----------------
with st.sidebar:
    st.header("📂 Your materials")
    uploads = st.file_uploader("Upload lecture PDFs or notes (.pdf, .txt, .md)",
                               type=["pdf", "txt", "md"], accept_multiple_files=True)
    if uploads and st.button("Index uploaded files", type="primary"):
        with st.spinner("Reading and embedding..."):
            for f in uploads:
                n = assistant.ingest_bytes(f.getvalue(), f.name)
                report = assistant.last_ingest if f.name.lower().endswith(".pdf") else {}
                ocr_pages = report.get("ocr_pages") or []
                if n:
                    st.success(f"{f.name}: {n} chunks" +
                               (f" (OCR on page(s) {', '.join(map(str, ocr_pages))})" if ocr_pages else ""))
                else:
                    st.error(f"{f.name}: no text found")
                if report.get("ocr_error"):
                    st.warning(f"{f.name}: some pages are scans and could not be read. {report['ocr_error']}")

    if st.button("Load sample lectures"):
        with st.spinner("Indexing sample lectures (English, Russian, Kazakh)..."):
            for folder in SAMPLE_DIRS:
                for pdf in sorted(folder.glob("*.pdf")):
                    assistant.ingest_file(pdf)
        st.success("Sample lectures indexed")

    sources = assistant.store.sources()
    st.caption(f"{len(sources)} file(s), {assistant.store.count()} chunks indexed")
    for s in sources:
        st.write(f"• {s}")
    if sources and st.button("Clear all"):
        assistant.store.reset()
        st.rerun()

    st.divider()
    st.caption(f"LLM: `{settings.llm_model}`" if assistant.llm else "⚠️ LLM not configured (see README)")
    st.caption(f"Embeddings: `{settings.embedding_backend}` · answer check: `{settings.verify_answers}`")

st.title("📚 AI Study Assistant")
if assistant.llm is None:
    st.error("Set LLM_BASE_URL, LLM_API_KEY and LLM_MODEL in your .env file, then restart the app.")
if not sources:
    st.info("Upload a lecture on the left (or click **Load sample lectures**) to start.")

scope = st.selectbox("Search in", ["All files"] + sources) if sources else "All files"
scope_source = None if scope == "All files" else scope

tab_ask, tab_quiz, tab_notes = st.tabs(["💬 Ask a question", "📝 Practice quiz", "📄 Lecture notes"])

# ---------------- Q&A ----------------
with tab_ask:
    if "history" not in st.session_state:
        st.session_state.history = []
    for q, a in st.session_state.history:
        with st.chat_message("user"):
            st.write(q)
        with st.chat_message("assistant"):
            st.markdown(a.text)
            if a.citations:
                st.caption("Sources: " + "; ".join(a.citations))
            g = a.grounding
            if g.status == "supported":
                st.caption("✅ Checked: the answer is supported by the cited passages")
            elif g.status == "unsupported":
                detail = (f" Numbers not found in the cited passages: {', '.join(g.unsupported_numbers)}."
                          if g.unsupported_numbers else "")
                st.warning("⚠️ This answer may not be fully supported by the cited passages." + detail +
                           " Check the passages below before relying on it.")
            elif g.status == "no_citation":
                st.warning("⚠️ The answer cites no source, so it could not be verified against your materials.")
            if a.sources:
                with st.expander("Retrieved passages"):
                    for i, c in enumerate(a.sources, start=1):
                        st.markdown(f"**[{i}] {c.citation}** (distance {c.distance:.2f})")
                        st.write(c.text)

    question = st.chat_input("Ask about your lectures...", disabled=not (sources and assistant.llm))
    if question:
        with st.spinner("Thinking..."):
            try:
                answer = assistant.ask(question, source=scope_source)
            except Exception as exc:  # show API errors instead of crashing the app
                st.error(error_text("LLM error", exc))
                answer = None
        if answer:
            st.session_state.history.append((question, answer))
            st.rerun()

# ---------------- Quiz ----------------
with tab_quiz:
    col1, col2, col3 = st.columns([2, 1, 1])
    topic = col1.text_input("Topic (optional, any language, e.g. 'gradient descent' or 'градиентный спуск')")
    n = col2.number_input("Questions", min_value=1, max_value=10, value=5)
    quiz_lang = col3.selectbox("Quiz language", list(LANGUAGES), key="quiz_lang")
    if st.button("Generate quiz", disabled=not (sources and assistant.llm)):
        with st.spinner("Writing questions..."):
            try:
                st.session_state.quiz = generate_quiz(assistant.store, assistant.llm, int(n),
                                                      source=scope_source, topic=topic or None,
                                                      max_distance=settings.max_distance,
                                                      search=assistant.search, language=LANGUAGES[quiz_lang])
                st.session_state.quiz_checked = False
                st.session_state.quiz_explanations = None
                for key in [k for k in st.session_state if str(k).startswith("q") and str(k)[1:].isdigit()]:
                    del st.session_state[key]  # answers of the previous quiz
            except (QuizParseError, Exception) as exc:
                st.error(error_text("Could not generate quiz", exc))

    quiz = st.session_state.get("quiz")
    if quiz:
        with st.form("quiz_form"):
            for i, q in enumerate(quiz):
                st.markdown(f"**{i + 1}. {q.question}**")
                st.radio("Your answer", q.options, key=f"q{i}", index=None, label_visibility="collapsed")
            if st.form_submit_button("Check answers"):
                st.session_state.quiz_checked = True
                st.session_state.quiz_explanations = None
        if st.session_state.get("quiz_checked"):
            choices = [st.session_state.get(f"q{i}") for i in range(len(quiz))]
            mistakes = find_mistakes(quiz, choices)
            for i, q in enumerate(quiz):
                icon = "✅" if choices[i] == q.options[q.answer] else "❌"
                st.markdown(f"{icon} **{i + 1}.** Correct answer: {q.options[q.answer]}")
                st.caption(f"{q.explanation} — source: {q.source or 'n/a'}")
            st.metric("Score", f"{len(quiz) - len(mistakes)} / {len(quiz)}")

            if mistakes:
                st.subheader("📌 What to review")
                for item in review_plan(mistakes, assistant.store):
                    label = item.citation or "Questions without a source page"
                    nums = ", ".join(str(x) for x in item.questions)
                    with st.expander(f"{label} — question(s) {nums}"):
                        st.write(item.passage or "No source page for these questions.")
                if st.button("Explain my mistakes", disabled=assistant.llm is None):
                    with st.spinner("Explaining..."):
                        try:
                            st.session_state.quiz_explanations = explain_mistakes(
                                assistant.llm, mistakes, assistant.store, LANGUAGES[quiz_lang])
                        except Exception as exc:
                            st.error(error_text("LLM error", exc))
                explanations = st.session_state.get("quiz_explanations")
                if explanations is not None:
                    for m in mistakes:
                        e = explanations.get(m.number)
                        st.markdown(f"**{m.number}. {m.question.question}**")
                        if e:
                            st.write(e["why"])
                            if e["review"]:
                                st.caption("Re-read: " + e["review"])
                        else:
                            st.caption(f"No explanation returned; re-read {m.question.source or 'the lecture'}.")
            else:
                st.success("All correct!")

# ---------------- Lecture notes ----------------
with tab_notes:
    if not sources:
        st.info("Index a lecture first.")
    else:
        col1, col2 = st.columns([2, 1])
        note_file = col1.selectbox("Lecture", sources, index=sources.index(scope_source) if scope_source else 0)
        note_lang = col2.selectbox("Language", list(LANGUAGES), key="note_lang")
        notes = st.session_state.setdefault("notes", {})
        key = (note_file, note_lang)
        if st.button("Make study notes", disabled=assistant.llm is None):
            with st.spinner("Reading the lecture..."):
                try:
                    notes[key] = summarize(assistant.store, assistant.llm, note_file, LANGUAGES[note_lang])
                except (SummaryError, Exception) as exc:
                    st.error(error_text("Could not make notes", exc))
        summary = notes.get(key)
        if summary:
            st.markdown(summary.markdown())
            bad = [p for p in summary.points if not p.ok]
            for p in bad:
                why = (f"numbers not found on the cited page: {', '.join(p.unsupported_numbers)}"
                       if p.unsupported_numbers else "no source page")
                st.warning(f"⚠️ Check this point ({why}): {p.text}")
            st.download_button("Download notes (.md)", summary.markdown(),
                               file_name=note_file.rsplit(".", 1)[0] + "_notes.md")
