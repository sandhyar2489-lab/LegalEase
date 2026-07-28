# ⚖️ LegalEase — AI Contract Risk Analyzer

> Upload any legal contract. Get instant risk analysis in plain English, powered by Claude AI.
> Full user authentication, persistent history, and contract Q&A chat.

![Python](https://img.shields.io/badge/Python-3.9+-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red) ![Anthropic](https://img.shields.io/badge/Claude-Haiku-orange)

---

## ✨ Features

- 🔐 **Signup / Login** — each user has their own account and private history
- 📄 **Contract Upload** — PDF or TXT, parsed and chunked automatically
- 🤖 **AI Analysis** — Claude identifies risky clauses by severity
- 📊 **Risk Score** — 0–100 score with category breakdown
- 🕘 **History Dashboard** — all past analyses saved and searchable
- 💬 **Contract Chat** — ask follow-up questions, answers are saved too
- 🗑️ **Delete** — remove any past analysis from history
- 👤 **Profile** — view your stats (total analyses, high-risk contracts)

---

## 🚀 Quick Start

### 1. Clone and install

```bash
git clone https://github.com/yourname/legalease.git
cd legalease
pip install -r requirements.txt
```

### 2. Set up your API key

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key:
# ANTHROPIC_API_KEY=sk-ant-xxxxxxxx
```

Get a free key at [console.anthropic.com](https://console.anthropic.com).

### 3. Run

```bash
streamlit run app/main.py
```

Open [http://localhost:8501](http://localhost:8501), sign up, and upload `sample_contracts/sample_nda.txt`.

---

## 🗂️ Project Structure

```
legalease/
├── app/
│   └── main.py                  ← Full Streamlit app (auth + all pages)
├── utils/
│   ├── auth.py                  ← Signup, login, password hashing
│   ├── history.py               ← Save/load/delete analysis history
│   ├── pdf_parser.py            ← PDF text extraction
│   ├── chunker.py               ← Clause-aware text chunking
│   ├── analyzer.py              ← Claude API integration
│   ├── risk_scorer.py           ← 0–100 risk scoring
│   └── chat.py                  ← Contract Q&A chat
├── data/                        ← Auto-created at runtime
│   ├── users/users.json         ← User accounts (hashed passwords)
│   ├── uploads/<user_id>/       ← Uploaded contract files per user
│   └── history/<user_id>/       ← Analysis JSON records per user
├── sample_contracts/
│   └── sample_nda.txt           ← Risky NDA to test immediately
├── .env.example                 ← Copy to .env and add your API key
├── .streamlit/config.toml       ← Dark theme config
├── requirements.txt
└── README.md
```

---

## 🧠 Architecture

```
User (Browser)
      │
      ▼
Streamlit App (app/main.py)
      │
      ├── auth.py          → users stored in data/users/users.json
      │                       passwords hashed with SHA-256 + salt
      │
      ├── pdf_parser.py    → PyMuPDF extracts text from PDF
      ├── chunker.py       → splits on clause boundaries (1500 char chunks, 150 overlap)
      │
      ├── analyzer.py      → sends chunks to Claude claude-haiku-4-5-20251001
      │                       returns structured JSON findings
      │
      ├── risk_scorer.py   → high=25pts, medium=10pts, low=3pts → capped at 100
      │
      ├── history.py       → saves full analysis to data/history/<user_id>/<id>.json
      │                       saves uploaded file to data/uploads/<user_id>/
      │
      └── chat.py          → Q&A with contract context, answers saved to history JSON
```

---

## 📊 Risk Scoring

| Severity | Points |
|---|---|
| 🔴 High | +25 per finding |
| 🟡 Medium | +10 per finding |
| 🟢 Low | +3 per finding |

Score capped at 100. ≥70 = High Risk, 40–69 = Medium, <40 = Low.

---

## 🐳 Docker (optional)

```bash
docker build -t legalease .
docker run -p 8501:8501 --env-file .env legalease
```

---

## 🔭 Planned Enhancements (2R)

- [ ] FAISS vector store for semantic clause search (RAG)
- [ ] Multi-document comparison side-by-side
- [ ] Export risk report as PDF
- [ ] Fine-tune a BERT classifier on labeled clauses
- [ ] Email signup verification

---

## 📝 Resume Line

> *"Built LegalEase, a full-stack AI contract risk analyzer with user auth, persistent history, and Claude-powered clause analysis. Features signup/login, per-user contract storage, risk scoring (0–100), and an interactive Q&A chat — deployed publicly on Streamlit Cloud."*

---

## ⚠️ Disclaimer

LegalEase is educational and does **not** constitute legal advice. Always consult a qualified attorney.

## 📄 License

MIT
