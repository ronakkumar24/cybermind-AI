import streamlit as st
import os
from groq import Groq
from rag_engine import ingest_pdfs, rag_query, get_doc_count, get_ingested_sources
from database import init_db, add_task, get_tasks, complete_task, delete_task, add_note, get_notes, delete_note

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title="CyberMind RAG",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── CSS ───────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Inter:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    background-color: #0a0e1a !important;
    color: #e2e8f0 !important;
    font-family: 'Inter', sans-serif !important;
}
.stApp { background-color: #0a0e1a !important; }
[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#0d1117,#111827) !important;
    border-right: 1px solid #1e293b !important;
}
[data-testid="stChatMessage"] {
    background: #111827 !important;
    border: 1px solid #1e293b !important;
    border-radius: 12px !important;
    padding: 12px !important;
    margin: 6px 0 !important;
}
[data-testid="stChatInput"] textarea {
    background: #1a2235 !important;
    border: 1px solid #00d4ff !important;
    color: #e2e8f0 !important;
    border-radius: 10px !important;
}
.stButton > button {
    background: linear-gradient(135deg,#00d4ff15,#7c3aed15) !important;
    border: 1px solid #00d4ff !important;
    color: #00d4ff !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    transition: all .2s !important;
}
.stButton > button:hover {
    background: linear-gradient(135deg,#00d4ff30,#7c3aed30) !important;
    transform: translateY(-1px) !important;
}
.stSelectbox>div>div, .stTextInput>div>div>input, .stTextArea>div>div>textarea {
    background: #1a2235 !important;
    border: 1px solid #1e293b !important;
    color: #e2e8f0 !important;
    border-radius: 8px !important;
}
.source-badge {
    display: inline-block;
    background: #00d4ff15;
    color: #00d4ff;
    border: 1px solid #00d4ff40;
    border-radius: 20px;
    padding: 2px 10px;
    font-size: .75rem;
    margin: 2px 3px;
}
.rag-answer {
    background: #111827;
    border: 1px solid #1e293b;
    border-left: 3px solid #00d4ff;
    border-radius: 10px;
    padding: 16px;
    margin: 8px 0;
}
.kb-stat {
    background: #111827;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 14px;
    text-align: center;
}
.kb-num { font-size: 1.8rem; font-weight: 700; color: #00d4ff; }
.kb-lbl { font-size: .78rem; color: #64748b; }
::-webkit-scrollbar { width: 4px; }
::-webkit-scrollbar-thumb { background: #7c3aed; border-radius: 3px; }
</style>
""", unsafe_allow_html=True)

# ── Init ──────────────────────────────────────────────────────
init_db()
os.makedirs("docs", exist_ok=True)

# ── Session ───────────────────────────────────────────────────
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "api_key" not in st.session_state:
    st.session_state.api_key = st.secrets.get("GROQ_API_KEY","")

# ── Groq call (general chat) ──────────────────────────────────
GENERAL_PROMPT = """You are CyberMind, an expert AI assistant for a BCA cybersecurity student.
You know: penetration testing, OWASP, CTFs, Linux, Python scripting, CEH, eJPT, RSSB exams,
career advice for Indian govt IT jobs, resume writing, study planning.
Be concise, practical, and friendly. Use Hinglish when the user does."""

def call_groq(messages):
    if not st.session_state.api_key:
        return "⚠️ Please add your Groq API key in the sidebar."
    try:
        client = Groq(api_key=st.session_state.api_key)
        resp = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "system", "content": GENERAL_PROMPT}] + messages,
            temperature=0.7,
            max_tokens=1200
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"❌ Error: {e}"

# ── Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<span style="font-family:JetBrains Mono;font-size:1.3rem;color:#00d4ff;font-weight:700;">⚡ CyberMind</span>', unsafe_allow_html=True)
    st.markdown('<p style="color:#64748b;font-size:.78rem;margin-top:0;">RAG · Cybersec · Daily Life</p>', unsafe_allow_html=True)
    st.divider()

    # API Key
    st.markdown("**🔑 Groq API Key**")
    key = st.text_input("key", type="password", placeholder="gsk_...", label_visibility="collapsed", value=st.session_state.api_key)
    if key:
        st.session_state.api_key = key
        st.success("✓ Key saved")
    else:
        st.markdown('<p style="color:#64748b;font-size:.75rem;">Free at <a href="https://console.groq.com" target="_blank" style="color:#00d4ff">console.groq.com</a></p>', unsafe_allow_html=True)

    st.divider()

    # Navigation
    st.markdown("**📌 Navigation**")
    page = st.radio("nav", [
        "💬 General Chat",
        "📚 Knowledge Base Chat",
        "⬆️ Upload Docs",
        "✅ Tasks",
        "📝 Notes"
    ], label_visibility="collapsed")

    st.divider()

    # KB Stats
    doc_count = get_doc_count()
    sources = get_ingested_sources()
    tasks = get_tasks()
    pending = [t for t in tasks if not t[3]]
    notes = get_notes()

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f'<div class="kb-stat"><div class="kb-num">{doc_count}</div><div class="kb-lbl">Doc Chunks</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="kb-stat"><div class="kb-num">{len(pending)}</div><div class="kb-lbl">Tasks</div></div>', unsafe_allow_html=True)

    if sources:
        st.markdown("**📄 Loaded Docs:**")
        for s in sources:
            st.markdown(f'<span class="source-badge">📄 {s}</span>', unsafe_allow_html=True)

    st.divider()
    if st.button("🗑️ Clear Chat"):
        st.session_state.chat_history = []
        st.rerun()

# ═══════════════════════════════════════════════════
# PAGE 1 — General Chat
# ═══════════════════════════════════════════════════
if page == "💬 General Chat":
    st.markdown("## 💬 General Chat")
    st.markdown('<p style="color:#64748b;">Ask anything — cybersecurity, study, career, daily life</p>', unsafe_allow_html=True)

    if not st.session_state.chat_history:
        st.markdown("""
        <div style="background:#111827;border:1px solid #1e293b;border-left:3px solid #00d4ff;border-radius:10px;padding:16px;margin:12px 0;">
        <b style="color:#00d4ff;">🤖 CyberMind ready!</b><br><br>
        Try asking:<br>
        &nbsp;🔐 "Explain SQL injection with a Python example"<br>
        &nbsp;🗺️ "Give me nmap commands for port scanning"<br>
        &nbsp;🐧 "How to escalate privileges on Linux?"<br>
        &nbsp;📧 "Draft an email to my internship supervisor"<br>
        &nbsp;📅 "Make a 1-week study plan for eJPT exam"
        </div>
        """, unsafe_allow_html=True)

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Kuch bhi poocho..."):
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                reply = call_groq(st.session_state.chat_history)
            st.markdown(reply)
        st.session_state.chat_history.append({"role": "assistant", "content": reply})

# ═══════════════════════════════════════════════════
# PAGE 2 — Knowledge Base Chat (RAG)
# ═══════════════════════════════════════════════════
elif page == "📚 Knowledge Base Chat":
    st.markdown("## 📚 Knowledge Base Chat")
    st.markdown('<p style="color:#64748b;">Ask questions — answers come from YOUR uploaded PDFs</p>', unsafe_allow_html=True)

    if get_doc_count() == 0:
        st.warning("⚠️ No documents in knowledge base yet. Go to **⬆️ Upload Docs** first to add cybersecurity PDFs.")
    else:
        st.markdown(f'<p style="color:#00ff9d;font-size:.85rem;">✅ {get_doc_count()} chunks from {len(get_ingested_sources())} document(s) loaded</p>', unsafe_allow_html=True)

        question = st.text_input(
            "Ask your knowledge base",
            placeholder="e.g. What is XSS? How to prevent SQL injection? What does OWASP say about auth?",
            label_visibility="collapsed"
        )

        col1, col2 = st.columns([1, 4])
        with col1:
            n_chunks = st.selectbox("Context chunks", [3, 5, 7], index=1)

        if st.button("🔍 Search Knowledge Base", use_container_width=False) and question:
            if not st.session_state.api_key:
                st.error("Please add your Groq API key first.")
            else:
                with st.spinner("🔍 Searching docs + generating answer..."):
                    result = rag_query(question, st.session_state.api_key, n_results=n_chunks)

                st.markdown("#### 🤖 Answer")
                st.markdown(f'<div class="rag-answer">{result["answer"]}</div>', unsafe_allow_html=True)

                if result["sources"]:
                    st.markdown("**📄 Sources used:**")
                    for src in result["sources"]:
                        st.markdown(f'<span class="source-badge">📄 {src}</span>', unsafe_allow_html=True)

        st.divider()
        st.markdown("#### 💡 Try these questions:")
        example_qs = [
            "What is SQL Injection and how to prevent it?",
            "Explain Cross-Site Scripting (XSS)",
            "What are the OWASP Top 10 vulnerabilities?",
            "How does broken authentication happen?",
            "What is IDOR vulnerability?",
        ]
        cols = st.columns(2)
        for i, q in enumerate(example_qs):
            with cols[i % 2]:
                if st.button(q, key=f"eq_{i}", use_container_width=True):
                    if st.session_state.api_key:
                        with st.spinner("Searching..."):
                            result = rag_query(q, st.session_state.api_key)
                        st.markdown(f'<div class="rag-answer">{result["answer"]}</div>', unsafe_allow_html=True)
                        if result["sources"]:
                            for src in result["sources"]:
                                st.markdown(f'<span class="source-badge">📄 {src}</span>', unsafe_allow_html=True)
                    else:
                        st.error("Please add your Groq API key first.")

# ═══════════════════════════════════════════════════
# PAGE 3 — Upload Docs
# ═══════════════════════════════════════════════════
elif page == "⬆️ Upload Docs":
    st.markdown("## ⬆️ Upload Documents")
    st.markdown('<p style="color:#64748b;">Upload cybersecurity PDFs — the AI will read and learn from them</p>', unsafe_allow_html=True)

    st.markdown("""
    <div style="background:#111827;border:1px solid #7c3aed40;border-radius:10px;padding:14px;margin-bottom:16px;">
    <b style="color:#7c3aed;">📥 Recommended PDFs to upload:</b><br><br>
    &nbsp;• <b>OWASP Top 10</b> — owasp.org/Top10 (free PDF download)<br>
    &nbsp;• <b>CEH Study Guide</b> — any chapter PDFs<br>
    &nbsp;• <b>Your internship reports</b> — learn from your own work<br>
    &nbsp;• <b>eJPT study material</b> — ine.com free resources<br>
    &nbsp;• <b>Kali Linux documentation</b> — kali.org/docs<br>
    &nbsp;• <b>NIST Cybersecurity Framework</b> — nist.gov (free PDF)
    </div>
    """, unsafe_allow_html=True)

    uploaded = st.file_uploader(
        "Upload PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed"
    )

    if uploaded:
        for f in uploaded:
            save_path = os.path.join("docs", f.name)
            with open(save_path, "wb") as fp:
                fp.write(f.read())
        st.success(f"✅ {len(uploaded)} file(s) saved! Now click **Process** below.")

    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("⚙️ Process All PDFs", use_container_width=True):
            progress_bar = st.progress(0)
            status = st.empty()

            def update_progress(msg, val):
                status.markdown(f'<p style="color:#00d4ff;">{msg}</p>', unsafe_allow_html=True)
                progress_bar.progress(val)

            with st.spinner("Loading PDFs into knowledge base..."):
                new = ingest_pdfs(progress_callback=update_progress)

            progress_bar.progress(1.0)
            status.success(f"✅ Done! {new} new document(s) added to knowledge base.")
            st.rerun()

    st.divider()
    st.markdown("#### 📄 Currently in Knowledge Base")
    sources = get_ingested_sources()
    if sources:
        for src in sources:
            st.markdown(f'<span class="source-badge">📄 {src}</span>', unsafe_allow_html=True)
        st.markdown(f'<p style="color:#64748b;font-size:.8rem;margin-top:8px;">Total chunks: {get_doc_count()}</p>', unsafe_allow_html=True)
    else:
        st.markdown('<p style="color:#64748b;">No documents yet. Upload PDFs above.</p>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════
# PAGE 4 — Tasks
# ═══════════════════════════════════════════════════
elif page == "✅ Tasks":
    st.markdown("## ✅ Task Manager")

    col1, col2, col3 = st.columns([3, 1, 1])
    with col1:
        new_task = st.text_input("task", placeholder="e.g. Complete nmap lab, Read OWASP chapter...", label_visibility="collapsed")
    with col2:
        priority = st.selectbox("pri", ["🔴 High", "🟡 Medium", "🟢 Low"], label_visibility="collapsed")
    with col3:
        if st.button("➕ Add", use_container_width=True):
            if new_task.strip():
                add_task(new_task.strip(), priority)
                st.rerun()

    st.divider()
    tasks = get_tasks()
    pending = [t for t in tasks if not t[3]]
    done = [t for t in tasks if t[3]]

    if not tasks:
        st.markdown('<p style="color:#64748b;text-align:center;padding:30px;">No tasks yet!</p>', unsafe_allow_html=True)
    else:
        if pending:
            st.markdown("**📌 Pending**")
            for task in pending:
                tid, title, pri, comp, created = task
                c1, c2, c3 = st.columns([0.5, 5, 1])
                with c1:
                    if st.checkbox("", key=f"chk_{tid}"):
                        complete_task(tid); st.rerun()
                with c2:
                    st.markdown(f"{pri} &nbsp; {title}")
                with c3:
                    if st.button("🗑️", key=f"del_{tid}"):
                        delete_task(tid); st.rerun()

        if done:
            with st.expander(f"✅ Completed ({len(done)})"):
                for task in done:
                    tid, title, pri, comp, created = task
                    c1, c2 = st.columns([5, 1])
                    with c1:
                        st.markdown(f'<span style="color:#64748b;text-decoration:line-through;">{title}</span>', unsafe_allow_html=True)
                    with c2:
                        if st.button("🗑️", key=f"deld_{tid}"):
                            delete_task(tid); st.rerun()

# ═══════════════════════════════════════════════════
# PAGE 5 — Notes
# ═══════════════════════════════════════════════════
elif page == "📝 Notes":
    st.markdown("## 📝 Notes")

    c1, c2 = st.columns([2, 1])
    with c1:
        ntitle = st.text_input("Title", placeholder="Note title...")
    with c2:
        ntag = st.selectbox("Tag", ["🔐 Cybersec", "📚 Study", "💼 Internship", "📌 General"])

    ncontent = st.text_area("Content", placeholder="Commands, concepts, writeups...", height=120)

    if st.button("💾 Save Note", use_container_width=True):
        if ntitle.strip() and ncontent.strip():
            add_note(ntitle.strip(), ncontent.strip(), ntag)
            st.success("Saved!"); st.rerun()
        else:
            st.error("Please fill title and content.")

    st.divider()
    notes = get_notes()
    if not notes:
        st.markdown('<p style="color:#64748b;text-align:center;">No notes yet!</p>', unsafe_allow_html=True)
    else:
        tag_filter = st.selectbox("Filter", ["All"] + list(set(n[3] for n in notes)))
        filtered = notes if tag_filter == "All" else [n for n in notes if n[3] == tag_filter]
        for note in filtered:
            nid, title, content, tag, created = note
            with st.expander(f"{tag} · {title}"):
                st.markdown(content)
                if st.button("🗑️ Delete", key=f"dn_{nid}"):
                    delete_note(nid); st.rerun()
