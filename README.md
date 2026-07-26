# ⚡ CyberMind AI — RAG Version

> AI assistant that learns from YOUR cybersecurity PDFs + handles daily tasks

---

## 🧠 How RAG Works

```
Your PDFs  →  Split into chunks  →  Stored in ChromaDB (vector DB)
                                              ↓
User asks question  →  Find relevant chunks  →  Groq (Llama 3) answers
```

The AI doesn't just guess — it reads YOUR documents and answers from them!

---

## 🚀 Features

| Feature | Description |
|---|---|
| 💬 General Chat | Ask anything — cybersec, career, daily life |
| 📚 Knowledge Base Chat | AI answers from YOUR uploaded PDFs |
| ⬆️ Upload Docs | Upload OWASP, CEH, any cybersec PDF |
| ✅ Tasks | Track daily tasks with priority |
| 📝 Notes | Save commands, concepts, writeups |

---

## ⚙️ Setup

### Step 1 — Get Free Groq API Key
→ https://console.groq.com (free, 30 seconds)

### Step 2 — Install dependencies
```bash
pip install -r requirements.txt
```
> First run downloads embedding model (~80MB) automatically

### Step 3 — Run
```bash
streamlit run app.py
```

### Step 4 — Upload PDFs
1. Go to **⬆️ Upload Docs** tab
2. Upload your PDFs (OWASP, CEH, etc.)
3. Click **Process All PDFs**
4. Go to **📚 Knowledge Base Chat** and ask!

---

## 📥 Recommended PDFs to Download (All Free)

| Document | URL |
|---|---|
| OWASP Top 10 2021 | owasp.org/Top10 |
| NIST Cybersecurity Framework | nist.gov/cyberframework |
| eJPT Study Notes | github.com/JasonTurley/eJPT-Notes |
| Kali Linux Docs | kali.org/docs |

---

## 📁 Project Structure

```
cybermind-rag/
├── app.py          ← Main Streamlit UI (5 pages)
├── rag_engine.py   ← PDF loading + ChromaDB + RAG query
├── database.py     ← SQLite for tasks & notes
├── requirements.txt
├── docs/           ← PUT YOUR PDFs HERE
├── chroma_db/      ← Auto-created vector database
└── cybermind.db    ← Auto-created tasks/notes DB
```

---

## 💰 Cost = ₹0

| Tool | Cost |
|---|---|
| Groq API (Llama 3 70B) | FREE |
| ChromaDB | FREE (local) |
| Sentence Transformers | FREE (local) |
| Streamlit | FREE |

---

Built for: BCA Cybersecurity Student · Jaipur, Rajasthan 🇮🇳
