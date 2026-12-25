# ⚖️ LegalEase — AI Contract Risk Analyzer

> Upload any legal contract. Get instant risk analysis in plain English, powered by Google Gemini.
> Full user authentication, persistent history, and contract Q&A chat.

![Python](https://img.shields.io/badge/Python-3.9+-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red) ![Gemini](https://img.shields.io/badge/Gemini-3.5%20Flash--Lite-orange)

---

## ✨ Features

- 🔐 **Signup / Login** — each user has their own account and private history
- 📄 **Contract Upload** — PDF or TXT, parsed and chunked automatically
- 🤖 **AI Analysis** — Gemini identifies risky clauses by severity
- 📊 **Risk Score** — 0–100 score with category breakdown
- 🕘 **History Dashboard** — all past analyses saved and searchable
- 💬 **Contract Chat** — ask follow-up questions, answers are saved too
- 🗑️ **Delete** — remove any past analysis from history
- 👤 **Profile** — view your stats (total analyses, high-risk contracts)

---

## 🚀 Quick Start

### 1. Clone and install

```bash
git clone https://github.com/sandhyar2489-lab/LegalEase.git
cd LegalEase
pip install -r requirements.txt
```

### 2. Set up your API key

Create a file named `.env` in the project folder:

```
GEMINI_API_KEY=your_key_here
```

Get a key at [Google AI Studio](https://aistudio.google.com/apikey). If no Gemini key is set, the app uses `ANTHROPIC_API_KEY` instead.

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
│   ├── analyzer.py              ← LLM integration with retries
│   ├── risk_scorer.py           ← 0–100 risk scoring
│   └── chat.py                  ← Contract Q&A chat
├── data/                        ← Auto-created at runtime
│   ├── users/users.json         ← User accounts (hashed passwords)
│   ├── uploads/<user_id>/       ← Uploaded contract files per user
│   └── history/<user_id>/       ← Analysis JSON records per user
├── sample_contracts/
│   └── sample_nda.txt           ← Risky NDA to test immediately
├── tests/                       ← Automated tests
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
      │                       passwords hashed with bcrypt
      │
      ├── graph.py         → LangGraph workflow: analyze → verify → summarize
      ├── rag.py           → retrieves the relevant contract parts for chat
      ├── prompts.py       → loads versioned prompts from prompts/
      ├── tracking.py      → optional MLflow run tracking
      │
      ├── pdf_parser.py    → PyMuPDF extracts text from PDF
      ├── chunker.py       → splits on clause boundaries (1500 char chunks, 150 overlap)
      │
      ├── analyzer.py      → calls Gemini (gemini-3.5-flash-lite) through LangChain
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

## 🧪 Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

---

## 📈 MLflow tracking (optional)

```bash
pip install -r requirements-mlflow.txt
# analyze a contract in the app, then:
mlflow ui --backend-store-uri sqlite:///mlflow.db
```

---

## 🐳 Docker (optional)

```bash
docker build -t legalease .
docker run -p 8501:8501 --env-file .env legalease
```

---

## 🔭 Planned Enhancements (2R)

- [ ] Persistent vector store (FAISS) for retrieval
- [ ] Multi-document comparison side-by-side
- [ ] Export risk report as PDF
- [ ] Fine-tune a BERT classifier on labeled clauses
- [ ] Email signup verification

---


## ⚠️ Disclaimer

LegalEase is educational and does **not** constitute legal advice. Always consult a qualified attorney.

## 📄 License

MIT
