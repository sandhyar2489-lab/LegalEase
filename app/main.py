"""
LegalEase — AI Contract Risk Analyzer
Full app with Signup / Login / Analysis / History
"""

import streamlit as st
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.auth import signup, login, get_user, increment_analysis_count
from utils.pdf_parser import extract_text_from_pdf
from utils.chunker import chunk_text
from utils.analyzer import analyze_contract
from utils.risk_scorer import compute_risk_score, get_risk_color, get_risk_label
from utils.history import save_analysis, get_history_index, get_analysis_detail, append_chat_message, delete_analysis
from utils.chat import answer_question
from utils.safe_html import esc

# ─── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LegalEase",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ─── Global CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:opsz,wght@9..40,300;9..40,400;9..40,500;9..40,600&display=swap');

:root {
    --bg: #0b0d12;
    --surface: #12151d;
    --surface2: #191d28;
    --border: #1f2435;
    --accent: #c9a84c;
    --accent2: #e8c97a;
    --danger: #e05c5c;
    --warning: #e09c4a;
    --safe: #5cb8a0;
    --text: #d4d8e8;
    --muted: #636880;
    --muted2: #8892a4;
}

html, body, [class*="css"] {
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'DM Sans', sans-serif !important;
}
.stApp { background-color: var(--bg) !important; }
section[data-testid="stSidebar"] { display: none !important; }

/* ── Typography ── */
.serif { font-family: 'DM Serif Display', serif; }
.wordmark {
    font-family: 'DM Serif Display', serif;
    font-size: 2rem;
    color: var(--accent2);
    letter-spacing: -0.02em;
}
.page-title {
    font-family: 'DM Serif Display', serif;
    font-size: 2.6rem;
    color: var(--accent2);
    line-height: 1.1;
    margin-bottom: 0.3rem;
}
.page-sub {
    font-size: 1rem;
    color: var(--muted2);
    font-weight: 300;
    margin-bottom: 1.8rem;
}
.section-head {
    font-family: 'DM Serif Display', serif;
    font-size: 1.35rem;
    color: var(--accent2);
    margin: 1.2rem 0 0.8rem;
}

/* ── Cards ── */
.card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 1.4rem 1.6rem;
    margin-bottom: 1rem;
}
.card-hover {
    transition: border-color 0.2s, transform 0.15s;
    cursor: pointer;
}
.card-hover:hover {
    border-color: var(--accent);
    transform: translateY(-2px);
}

/* ── Auth form ── */
.auth-wrap {
    max-width: 440px;
    margin: 3rem auto;
}
.auth-logo {
    text-align: center;
    margin-bottom: 2rem;
}
.auth-logo .wordmark { font-size: 2.8rem; }
.auth-tagline {
    text-align: center;
    color: var(--muted2);
    font-size: 0.95rem;
    margin-top: -1rem;
    margin-bottom: 2rem;
}

/* ── Inputs ── */
.stTextInput > label { color: var(--muted2) !important; font-size: 0.82rem !important; }
.stTextInput > div > div > input {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
    font-family: 'DM Sans', sans-serif !important;
}
.stTextInput > div > div > input:focus { border-color: var(--accent) !important; }

/* ── Buttons ── */
.stButton > button {
    background: var(--accent) !important;
    color: #0b0d12 !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    font-family: 'DM Sans', sans-serif !important;
    padding: 0.55rem 1.5rem !important;
    transition: background 0.15s !important;
}
.stButton > button:hover { background: var(--accent2) !important; }

/* ── Badges ── */
.badge {
    display: inline-block;
    padding: 3px 11px;
    border-radius: 20px;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
}
.badge-high   { background: rgba(224,92,92,0.14); color: var(--danger);  border: 1px solid rgba(224,92,92,0.3); }
.badge-medium { background: rgba(224,156,74,0.14); color: var(--warning); border: 1px solid rgba(224,156,74,0.3); }
.badge-low    { background: rgba(92,184,160,0.14); color: var(--safe);   border: 1px solid rgba(92,184,160,0.3); }

/* ── Stats ── */
.stat-box {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.1rem;
    text-align: center;
}
.stat-num  { font-family: 'DM Serif Display', serif; font-size: 2.1rem; line-height: 1; }
.stat-desc { font-size: 0.75rem; color: var(--muted); margin-top: 0.3rem; }

/* ── Nav bar ── */
.navbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.9rem 0;
    border-bottom: 1px solid var(--border);
    margin-bottom: 2rem;
}
.nav-links { display: flex; gap: 1.5rem; align-items: center; }
.nav-link {
    color: var(--muted2);
    font-size: 0.9rem;
    text-decoration: none;
    cursor: pointer;
    padding: 4px 10px;
    border-radius: 6px;
    transition: color 0.15s;
}
.nav-link:hover { color: var(--accent2); }
.nav-link-active { color: var(--accent2) !important; font-weight: 600; }
.nav-user {
    font-size: 0.85rem;
    color: var(--muted2);
}
.nav-user span { color: var(--accent2); font-weight: 600; }

/* ── History item ── */
.history-item {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.1rem 1.3rem;
    margin-bottom: 0.75rem;
    transition: border-color 0.2s;
}
.history-item:hover { border-color: var(--accent); }
.history-filename {
    font-weight: 600;
    font-size: 0.97rem;
    color: var(--text);
    margin-bottom: 0.25rem;
}
.history-meta { font-size: 0.78rem; color: var(--muted); }

/* ── Finding card ── */
.finding-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 0.9rem;
}
.finding-card:hover { border-color: var(--accent); }
.clause-text {
    font-size: 0.86rem;
    color: var(--muted2);
    font-style: italic;
    border-left: 3px solid var(--border);
    padding-left: 0.8rem;
    margin: 0.55rem 0;
    line-height: 1.6;
}
.tip-box {
    margin-top: 0.7rem;
    padding: 0.55rem 0.8rem;
    background: rgba(201,168,76,0.07);
    border-radius: 8px;
    font-size: 0.86rem;
    color: #c9a84c;
}

/* ── Divider ── */
.divider { border: none; border-top: 1px solid var(--border); margin: 1.5rem 0; }

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] { background: var(--surface) !important; border-radius: 10px; padding: 4px; }
.stTabs [data-baseweb="tab"] { color: var(--muted2) !important; border-radius: 7px; }
.stTabs [aria-selected="true"] { background: var(--accent) !important; color: #0b0d12 !important; font-weight: 600 !important; }

/* ── File uploader ── */
.stFileUploader > div { background: var(--surface2) !important; border: 1px dashed var(--border) !important; border-radius: 12px !important; }
.stFileUploader > div:hover { border-color: var(--accent) !important; }

/* ── Expander ── */
div[data-testid="stExpander"] { background: var(--surface) !important; border: 1px solid var(--border) !important; border-radius: 10px !important; }

/* ── Alert ── */
.stAlert { border-radius: 10px !important; }

/* ── Empty state ── */
.empty-state {
    text-align: center;
    padding: 3rem 1rem;
    color: var(--muted);
}
.empty-icon { font-size: 3rem; margin-bottom: 0.8rem; }
.empty-title { font-family: 'DM Serif Display', serif; font-size: 1.4rem; color: var(--muted2); margin-bottom: 0.4rem; }
.empty-sub { font-size: 0.9rem; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# Session state init
# ══════════════════════════════════════════════════════════════════════════════
def init_state():
    defaults = {
        "logged_in": False,
        "user": None,
        "page": "auth",          # auth | analyze | history | view_analysis
        "auth_tab": "login",     # login | signup
        "current_analysis_id": None,
        "chat_history": [],
        "analysis_result": None,
        "uploaded_filename": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════
def go(page: str, **kwargs):
    st.session_state.page = page
    for k, v in kwargs.items():
        st.session_state[k] = v
    st.rerun()


def render_navbar():
    user = st.session_state.user
    page = st.session_state.page

    analyze_cls = "nav-link nav-link-active" if page == "analyze" else "nav-link"
    history_cls = "nav-link nav-link-active" if page == "history" else "nav-link"

    st.markdown(f"""
    <div class="navbar">
        <div class="wordmark">⚖️ LegalEase</div>
        <div class="nav-links">
            <div class="nav-user">Signed in as <span>{esc(user['name'])}</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    n1, n2, n3, _, n4 = st.columns([1, 1, 1, 4, 1])
    with n1:
        if st.button("📄 Analyze", use_container_width=True):
            go("analyze")
    with n2:
        if st.button("🕘 History", use_container_width=True):
            go("history")
    with n3:
        if st.button("👤 Profile", use_container_width=True):
            go("profile")
    with n4:
        if st.button("🚪 Logout", use_container_width=True):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()

    st.markdown("<hr class='divider'>", unsafe_allow_html=True)


def risk_score_display(score: int):
    color = get_risk_color(score)
    label = get_risk_label(score)
    st.markdown(f"""
    <div class="card" style="text-align:center; border-color:{color}33;">
        <div style="font-family:'DM Serif Display',serif; font-size:3.5rem; color:{color}; line-height:1;">{score}</div>
        <div style="font-size:0.72rem; color:{color}; text-transform:uppercase; letter-spacing:0.1em; font-weight:700; margin-top:0.3rem;">{label}</div>
        <div style="font-size:0.75rem; color:var(--muted); margin-top:0.4rem;">Risk Score / 100</div>
    </div>
    """, unsafe_allow_html=True)


def render_findings(findings):
    if not findings:
        st.success("✅ No significant risky clauses detected.")
        return
    for f in findings:
        sev = f.get("severity", "low")
        icon = "🔴" if sev == "high" else "🟡" if sev == "medium" else "🟢"
        tip = f.get("suggestion", "")
        st.markdown(f"""
        <div class="finding-card">
            <span class="badge badge-{sev}">{icon} {sev} risk</span>
            <div style="font-weight:600; font-size:0.96rem; color:var(--accent2); margin:0.4rem 0 0.2rem;">
                {esc(f.get('category','Clause'))}
            </div>
            <div class="clause-text">"{esc(f.get('clause_text',''))}"</div>
            <div style="font-size:0.92rem; line-height:1.75; margin-top:0.6rem;">
                <span style="font-size:0.75rem; color:var(--muted); text-transform:uppercase; letter-spacing:0.05em; font-weight:600;">What this means for you</span><br>
                {esc(f.get('explanation',''))}
            </div>
            {"<div class='tip-box'>💡 <b>Tip:</b> " + esc(tip) + "</div>" if tip else ""}
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# AUTH PAGE
# ══════════════════════════════════════════════════════════════════════════════
def page_auth():
    st.markdown("""
    <div class="auth-logo">
        <div class="wordmark">⚖️ LegalEase</div>
    </div>
    <div class="auth-tagline">Upload any contract. Get instant risk analysis in plain English.</div>
    """, unsafe_allow_html=True)

    _, col, _ = st.columns([1, 2, 1])
    with col:
        tab1, tab2 = st.tabs(["🔑 Login", "✨ Sign Up"])

        with tab1:
            st.markdown("<br>", unsafe_allow_html=True)
            email = st.text_input("Email", key="login_email", placeholder="you@example.com")
            password = st.text_input("Password", type="password", key="login_pw", placeholder="Your password")
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Login →", use_container_width=True, key="btn_login"):
                if not email or not password:
                    st.error("Please fill in all fields.")
                else:
                    result = login(email, password)
                    if result["success"]:
                        st.session_state.logged_in = True
                        st.session_state.user = result["user"]
                        go("analyze")
                    else:
                        st.error(result["error"])

        with tab2:
            st.markdown("<br>", unsafe_allow_html=True)
            name = st.text_input("Full Name", key="signup_name", placeholder="Jane Smith")
            email2 = st.text_input("Email", key="signup_email", placeholder="you@example.com")
            pw2 = st.text_input("Password", type="password", key="signup_pw", placeholder="Min 6 characters")
            pw3 = st.text_input("Confirm Password", type="password", key="signup_pw2", placeholder="Repeat password")
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Create Account →", use_container_width=True, key="btn_signup"):
                if pw2 != pw3:
                    st.error("Passwords do not match.")
                else:
                    result = signup(name, email2, pw2)
                    if result["success"]:
                        st.session_state.logged_in = True
                        st.session_state.user = result["user"]
                        st.success(f"Welcome, {result['user']['name']}!")
                        go("analyze")
                    else:
                        st.error(result["error"])

        st.markdown("""
        <div style="text-align:center; margin-top:2rem; font-size:0.8rem; color:var(--muted);">
            ⚠️ For educational use only. Not legal advice.
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# ANALYZE PAGE
# ══════════════════════════════════════════════════════════════════════════════
def page_analyze():
    render_navbar()

    st.markdown('<div class="page-title">Analyze a Contract</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Upload a PDF or TXT contract. AI will identify and explain every risky clause.</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader("Drop your contract here", type=["pdf", "txt"])

    if uploaded:
        file_bytes = uploaded.read()
        file_ext = "pdf" if uploaded.type == "application/pdf" else "txt"

        with st.spinner("📄 Parsing contract..."):
            try:
                if file_ext == "pdf":
                    text = extract_text_from_pdf(file_bytes)
                else:
                    text = file_bytes.decode("utf-8")
            except RuntimeError as e:
                st.error(f"❌ {e}")
                st.code("pip install pymupdf", language="bash")
                st.stop()
            except Exception as e:
                st.error(f"❌ Could not read file: {e}")
                st.stop()

        chunks = chunk_text(text)
        word_count = len(text.split())

        st.markdown(f"""
        <div style="display:flex; gap:1rem; margin:1rem 0;">
            <div class="stat-box" style="flex:1;"><div class="stat-num">{word_count:,}</div><div class="stat-desc">Words</div></div>
            <div class="stat-box" style="flex:1;"><div class="stat-num">{len(chunks)}</div><div class="stat-desc">Sections</div></div>
            <div class="stat-box" style="flex:1;"><div class="stat-num">~{max(1, round(word_count/300))}</div><div class="stat-desc">Est. Pages</div></div>
            <div class="stat-box" style="flex:1;"><div class="stat-num">✓</div><div class="stat-desc">Ready</div></div>
        </div>
        """, unsafe_allow_html=True)

        with st.expander("📃 Preview Extracted Text"):
            st.text_area("", text[:3000] + ("..." if len(text) > 3000 else ""), height=180, disabled=True)

        if st.button("🔍 Analyze Contract", use_container_width=False):
            with st.spinner("🤖 Reading your contract... (long contracts take longer)"):
                result = analyze_contract(text, chunks)

            if "error" in result:
                st.error(f"❌ {result['error']}")
            else:
                findings = result.get("findings", [])
                summary = result.get("summary", "")
                score = compute_risk_score(findings)

                # Save to history
                analysis_id = save_analysis(
                    user_id=st.session_state.user["user_id"],
                    filename=uploaded.name,
                    file_bytes=file_bytes,
                    file_ext=file_ext,
                    findings=findings,
                    summary=summary,
                    risk_score=score,
                    contract_text=text,
                    warnings=result.get("warnings", []),
                )
                increment_analysis_count(st.session_state.user["email"])

                st.session_state.analysis_result = result
                st.session_state.current_analysis_id = analysis_id
                st.session_state.uploaded_filename = uploaded.name
                st.session_state.chat_history = []
                go("view_analysis")


# ══════════════════════════════════════════════════════════════════════════════
# VIEW ANALYSIS PAGE
# ══════════════════════════════════════════════════════════════════════════════
def page_view_analysis():
    render_navbar()

    analysis_id = st.session_state.current_analysis_id
    user_id = st.session_state.user["user_id"]

    # Load from disk if coming from history
    detail = get_analysis_detail(user_id, analysis_id)
    if not detail:
        st.error("Analysis not found.")
        return

    findings = detail.get("findings", [])
    summary  = detail.get("summary", "")
    score    = detail.get("risk_score", 0)
    fname    = detail.get("filename", "Contract")
    ts       = detail.get("timestamp", "")[:10]
    contract_text = detail.get("contract_text", "")

    # Load persisted chat
    if "chat_history" not in st.session_state or not st.session_state.chat_history:
        st.session_state.chat_history = detail.get("chat_history", [])

    # Header
    st.markdown(f'<div class="page-title">{esc(fname)}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-sub">Analyzed on {ts} · {len(findings)} findings</div>', unsafe_allow_html=True)

    for warning in detail.get("warnings", []):
        st.warning(f"⚠️ Incomplete analysis: {warning} The risk score may be too low.")

    col_score, col_summary = st.columns([1, 2.8])

    with col_score:
        risk_score_display(score)
        high = sum(1 for f in findings if f.get("severity") == "high")
        med  = sum(1 for f in findings if f.get("severity") == "medium")
        low  = sum(1 for f in findings if f.get("severity") == "low")
        st.markdown(f"""
        <div class="card">
            <div style="font-size:0.86rem;">
                <div style="display:flex;justify-content:space-between;margin-bottom:0.4rem;">
                    <span>🔴 High Risk</span><span style="color:var(--danger);font-weight:700;">{high}</span>
                </div>
                <div style="display:flex;justify-content:space-between;margin-bottom:0.4rem;">
                    <span>🟡 Medium Risk</span><span style="color:var(--warning);font-weight:700;">{med}</span>
                </div>
                <div style="display:flex;justify-content:space-between;">
                    <span>🟢 Low Risk</span><span style="color:var(--safe);font-weight:700;">{low}</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_summary:
        st.markdown('<div class="section-head">Executive Summary</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="card"><p style="line-height:1.85;font-size:0.95rem;">{esc(summary.replace(chr(42)*2,str()))}</p></div>', unsafe_allow_html=True)

    st.markdown("<hr class='divider'>", unsafe_allow_html=True)

    # Findings
    st.markdown('<div class="section-head">Clause-by-Clause Analysis</div>', unsafe_allow_html=True)
    render_findings(findings)

    st.markdown("<hr class='divider'>", unsafe_allow_html=True)

    # Chat
    st.markdown('<div class="section-head">💬 Ask About This Contract</div>', unsafe_allow_html=True)

    chat_history = st.session_state.chat_history
    for msg in chat_history:
        role_color = "var(--accent)" if msg["role"] == "user" else "var(--safe)"
        role_label = "You" if msg["role"] == "user" else "LegalEase AI"
        with st.container(border=True):
            st.markdown(f'<div style="font-size:0.75rem;color:{role_color};font-weight:700;">{role_label}</div>', unsafe_allow_html=True)
            # No unsafe_allow_html here, so HTML stays inert while Markdown renders.
            # Images are turned into links so a contract cannot trigger a remote request.
            st.markdown(msg["content"].replace("![", "[").replace("$", "\\$"))

    q = st.text_input("Ask anything about this contract...", placeholder="e.g. Can they fire me without notice?", key="chat_q")
    if st.button("Ask →", key="btn_ask") and q:
        with st.spinner("Thinking..."):
            answer = answer_question(q, contract_text, chat_history)
        # Save to session
        st.session_state.chat_history.append({"role": "user", "content": q})
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
        # Persist to disk
        append_chat_message(user_id, analysis_id, "user", q)
        append_chat_message(user_id, analysis_id, "assistant", answer)
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# HISTORY PAGE
# ══════════════════════════════════════════════════════════════════════════════
def page_history():
    render_navbar()

    user = st.session_state.user
    st.markdown('<div class="page-title">Analysis History</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">All your past contract analyses — click any to review.</div>', unsafe_allow_html=True)

    history = get_history_index(user["user_id"])

    if not history:
        st.markdown("""
        <div class="empty-state">
            <div class="empty-icon">📂</div>
            <div class="empty-title">No analyses yet</div>
            <div class="empty-sub">Upload your first contract to get started.</div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("➕ Analyze a Contract"):
            go("analyze")
        return

    # Stats row
    total = len(history)
    high_risk_total = sum(1 for h in history if h.get("risk_score", 0) >= 70)
    avg_score = int(sum(h.get("risk_score", 0) for h in history) / total) if total else 0

    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown(f'<div class="stat-box"><div class="stat-num">{total}</div><div class="stat-desc">Contracts Analyzed</div></div>', unsafe_allow_html=True)
    with s2:
        st.markdown(f'<div class="stat-box"><div class="stat-num">{high_risk_total}</div><div class="stat-desc">High Risk Contracts</div></div>', unsafe_allow_html=True)
    with s3:
        st.markdown(f'<div class="stat-box"><div class="stat-num">{avg_score}</div><div class="stat-desc">Avg Risk Score</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Search
    search = st.text_input("🔍 Search by filename...", placeholder="e.g. employment", key="history_search")
    filtered = [h for h in history if search.lower() in h.get("filename", "").lower()] if search else history

    if not filtered:
        st.info("No results match your search.")
        return

    for item in filtered:
        score = item.get("risk_score", 0)
        color = get_risk_color(score)
        label = get_risk_label(score)
        ts = item.get("timestamp", "")[:10]
        fname = item.get("filename", "Contract")
        hc = item.get("high_count", 0)
        mc = item.get("medium_count", 0)
        lc = item.get("low_count", 0)
        summary_short = item.get("summary_short", "")

        col_main, col_btn, col_del = st.columns([5, 1, 1])

        with col_main:
            st.markdown(f"""
            <div class="history-item">
                <div class="history-filename">📄 {esc(fname)}</div>
                <div class="history-meta">
                    {ts} &nbsp;·&nbsp;
                    <span style="color:{color};font-weight:700;">{label} ({score}/100)</span> &nbsp;·&nbsp;
                    🔴 {hc} &nbsp; 🟡 {mc} &nbsp; 🟢 {lc}
                </div>
                <div style="font-size:0.83rem;color:var(--muted2);margin-top:0.4rem;line-height:1.6;">{esc(summary_short.replace(chr(42)*2,str()))}</div>
            </div>
            """, unsafe_allow_html=True)

        with col_btn:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("View", key=f"view_{item['analysis_id']}"):
                st.session_state.current_analysis_id = item["analysis_id"]
                st.session_state.chat_history = []
                go("view_analysis")

        with col_del:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🗑️", key=f"del_{item['analysis_id']}", help="Delete this analysis"):
                delete_analysis(user["user_id"], item["analysis_id"])
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PROFILE PAGE
# ══════════════════════════════════════════════════════════════════════════════
def page_profile():
    render_navbar()
    user = st.session_state.user

    st.markdown('<div class="page-title">Your Profile</div>', unsafe_allow_html=True)

    _, col, _ = st.columns([1, 2, 1])
    with col:
        fresh = get_user(user["email"])
        history = get_history_index(user["user_id"])
        total = len(history)
        high_risk = sum(1 for h in history if h.get("risk_score", 0) >= 70)

        st.markdown(f"""
        <div class="card" style="text-align:center; padding:2rem;">
            <div style="font-size:3rem; margin-bottom:0.5rem;">👤</div>
            <div style="font-family:'DM Serif Display',serif; font-size:1.6rem; color:var(--accent2);">{esc(fresh.get('name',''))}</div>
            <div style="color:var(--muted); font-size:0.9rem; margin-top:0.3rem;">{esc(fresh.get('email',''))}</div>
            <div style="color:var(--muted); font-size:0.8rem; margin-top:0.2rem;">Member since {fresh.get('created_at','')[:10]}</div>
        </div>
        """, unsafe_allow_html=True)

        s1, s2 = st.columns(2)
        with s1:
            st.markdown(f'<div class="stat-box"><div class="stat-num">{total}</div><div class="stat-desc">Contracts Analyzed</div></div>', unsafe_allow_html=True)
        with s2:
            st.markdown(f'<div class="stat-box"><div class="stat-num">{high_risk}</div><div class="stat-desc">High-Risk Found</div></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("📄 Go to My History", use_container_width=True):
            go("history")


# ══════════════════════════════════════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════════════════════════════════════
if not st.session_state.logged_in:
    page_auth()
else:
    page = st.session_state.page
    if page == "analyze":
        page_analyze()
    elif page == "view_analysis":
        page_view_analysis()
    elif page == "history":
        page_history()
    elif page == "profile":
        page_profile()
    else:
        page_analyze()
