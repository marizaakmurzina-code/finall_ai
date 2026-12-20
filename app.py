"""Streamlit UI for the AI Study Assistant.

Run:  streamlit run app.py
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from study_assistant import build_assistant, get_settings
from study_assistant.quiz import QuizParseError, generate_quiz

SAMPLE_DIR = Path(__file__).parent / "data" / "sample_lectures"

st.set_page_config(page_title="AI Study Assistant", page_icon="📚", layout="wide")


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
                st.success(f"{f.name}: {n} chunks" if n else f"{f.name}: no text found (scanned PDF?)")

    if st.button("Load sample lectures"):
        with st.spinner("Indexing sample lectures..."):
            for pdf in sorted(SAMPLE_DIR.glob("*.pdf")):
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

tab_ask, tab_quiz = st.tabs(["💬 Ask a question", "📝 Practice quiz"])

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
                st.error(f"LLM error: {exc}")
                answer = None
        if answer:
            st.session_state.history.append((question, answer))
            st.rerun()

# ---------------- Quiz ----------------
with tab_quiz:
    col1, col2 = st.columns([2, 1])
    topic = col1.text_input("Topic (optional, e.g. 'gradient descent')")
    n = col2.number_input("Questions", min_value=1, max_value=10, value=5)
    if st.button("Generate quiz", disabled=not (sources and assistant.llm)):
        with st.spinner("Writing questions..."):
            try:
                st.session_state.quiz = generate_quiz(assistant.store, assistant.llm, int(n),
                                                      source=scope_source, topic=topic or None,
                                                      max_distance=settings.max_distance)
                st.session_state.quiz_checked = False
            except (QuizParseError, Exception) as exc:
                st.error(f"Could not generate quiz: {exc}")

    quiz = st.session_state.get("quiz")
    if quiz:
        with st.form("quiz_form"):
            choices = []
            for i, q in enumerate(quiz):
                st.markdown(f"**{i + 1}. {q.question}**")
                choices.append(st.radio("Your answer", q.options, key=f"q{i}", index=None,
                                        label_visibility="collapsed"))
            submitted = st.form_submit_button("Check answers")
        if submitted:
            score = 0
            for i, (q, choice) in enumerate(zip(quiz, choices)):
                ok = choice == q.options[q.answer]
                score += ok
                icon = "✅" if ok else "❌"
                st.markdown(f"{icon} **{i + 1}.** Correct answer: {q.options[q.answer]}")
                st.caption(f"{q.explanation} — source: {q.source or 'n/a'}")
            st.metric("Score", f"{score} / {len(quiz)}")
