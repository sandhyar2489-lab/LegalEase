"""
Core contract analysis — supports Google Gemini (default) and Anthropic Claude.
Set GEMINI_API_KEY in .env to use Gemini (free tier available).
Set ANTHROPIC_API_KEY in .env to use Claude as fallback.
"""

import json
import re
import os
import time
from typing import List, Dict
from dotenv import load_dotenv

from utils.prompts import load_prompt
from utils.tracking import log_run

load_dotenv()

# Upper limit on sections per contract, to protect your API quota.
MAX_CHUNKS = 40
ATTEMPTS = 3
RETRY_WAIT = 5  # seconds, multiplied by the attempt number

SYSTEM_PROMPT = load_prompt("analyze_v1")
MODEL = "gemini-3.5-flash-lite"


def get_gemini_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()


def get_anthropic_key() -> str:
    return os.getenv("ANTHROPIC_API_KEY", "").strip()


def _call_gemini(prompt: str, system: str) -> str:
    from langchain_core.messages import HumanMessage, SystemMessage
    from langchain_google_genai import ChatGoogleGenerativeAI

    llm = ChatGoogleGenerativeAI(
        model=MODEL,
        google_api_key=get_gemini_key(),
        temperature=0.1,
        max_output_tokens=8192,
        max_retries=1,
        # Strict JSON for analysis and checking; plain text for the summary.
        response_mime_type="application/json" if system else "text/plain",
    )
    messages = ([SystemMessage(content=system)] if system else []) + [HumanMessage(content=prompt)]
    return str(llm.invoke(messages).text).strip()


def _call_anthropic(prompt: str, system: str) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=get_anthropic_key())
    r = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1500,
        system=system,
        messages=[{"role": "user", "content": prompt}]
    )
    return r.content[0].text.strip()


def _call_llm(prompt: str, system: str = "") -> str:
    if get_gemini_key():
        return _call_gemini(prompt, system)
    elif get_anthropic_key():
        return _call_anthropic(prompt, system)
    else:
        raise ValueError("No API key found. Add GEMINI_API_KEY or ANTHROPIC_API_KEY to your .env file.")


def _extract_json(raw: str) -> list:
    raw = re.sub(r'```(?:json)?\s*', '', raw)
    raw = re.sub(r'```', '', raw)
    raw = raw.strip()

    # Handle wrapped object {"findings": [...]}
    obj_match = re.search(r'"findings"\s*:\s*(\[.*\])', raw, re.DOTALL)
    if obj_match:
        raw = obj_match.group(1)

    # Extract first [...] block
    start = raw.find('[')
    end = raw.rfind(']')
    if start != -1 and end != -1 and end > start:
        raw = raw[start:end + 1]

    return json.loads(raw)


def _retry(work):
    """Retry bad JSON and temporary API errors."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return work()
        except Exception as e:
            temporary = isinstance(e, json.JSONDecodeError) or any(
                t in str(e).lower() for t in ("429", "500", "503", "504", "quota", "overloaded", "deadline")
            )
            if not temporary or attempt == ATTEMPTS:
                raise
            time.sleep(RETRY_WAIT * attempt)


def analyze_contract(full_text: str, chunks: List[str], api_key: str = None, max_chunks: int = MAX_CHUNKS) -> Dict:
    """Run the LangGraph workflow and record the run."""
    from utils.graph import run_analysis

    started = time.time()
    state = run_analysis(full_text, chunks, max_chunks)
    findings = state.get("findings", [])
    log_run(
        {"model": MODEL, "analyze_prompt": "analyze_v1", "verify_prompt": "verify_v1", "summary_prompt": "summary_v1"},
        {
            "seconds": time.time() - started,
            "findings": len(findings),
            "sections": len(chunks),
            "errors": len(state.get("errors", [])),
            "failed": int(bool(state.get("error"))),
        },
    )
    if state.get("error"):
        return {"error": state["error"]}
    return {k: state[k] for k in ("findings", "summary", "errors", "warnings")}


def _deduplicate(findings: list) -> list:
    seen, unique = set(), []
    for f in findings:
        key = (f.get("category", ""), f.get("clause_text", "")[:80])
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique


def _generate_summary(findings: list) -> str:
    high = sum(1 for f in findings if f.get("severity") == "high")
    med  = sum(1 for f in findings if f.get("severity") == "medium")
    low  = sum(1 for f in findings if f.get("severity") == "low")
    desc = "\n".join(
        f"- [{f.get('severity','').upper()}] {f.get('category','')}: {f.get('explanation','')} Clause: {f.get('clause_text','')}"
        for f in findings[:10]
    )
    prompt = load_prompt("summary_v1").format(
        high=high, med=med, low=low, issues=desc or "No major issues found."
    )
    try:
        return _retry(lambda: _call_llm(prompt))
    except Exception:
        if not findings:
            return "No significant risk clauses were detected. Always have a qualified attorney review before signing."
        return f"This contract contains {high} high-risk, {med} medium-risk, and {low} low-risk clauses. Review the findings carefully."
