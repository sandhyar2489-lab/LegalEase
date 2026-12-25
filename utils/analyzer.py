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

load_dotenv()

# Upper limit on sections per contract, to protect your API quota.
MAX_CHUNKS = 40
ATTEMPTS = 3
RETRY_WAIT = 5  # seconds, multiplied by the attempt number

SYSTEM_PROMPT = """You are LegalEase, an expert legal contract analyst. Your job is to identify risky, unfair, or unusual clauses and explain them to non-lawyers.

IMPORTANT: You MUST return a valid JSON array. Even if you think clauses are standard, look harder — almost every real contract has at least some findings.

Each finding in the array must have these exact keys:
- "category": clause type string (e.g. "Termination", "IP Assignment", "Non-Compete", "Liability Cap", "Indemnification", "Auto-Renewal", "Arbitration", "Confidentiality", "Governing Law", "Liquidated Damages")
- "severity": exactly one of "high", "medium", or "low"
- "clause_text": the exact problematic text excerpt, max 200 chars
- "explanation": 2-3 plain English sentences explaining the risk to a non-lawyer
- "suggestion": one sentence of practical advice

Severity guide:
- "high" = serious harm potential: unlimited liability, IP ownership grab, non-compete over 1 year, waiving jury rights, auto-forfeiture clauses
- "medium" = worth negotiating: auto-renewal with long notice, unilateral modification rights, one-sided termination, distant jurisdiction
- "low" = minor but worth noting: standard confidentiality, short non-solicitation, minor fee clauses

Rules:
1. Return ONLY the raw JSON array. No markdown fences, no explanation text, no preamble.
2. Start your response with [ and end with ]
3. If you truly find nothing risky, return []
4. Do NOT wrap the array in an object like {"findings": [...]}"""


def get_gemini_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()


def get_anthropic_key() -> str:
    return os.getenv("ANTHROPIC_API_KEY", "").strip()


def _call_gemini(prompt: str, system: str) -> str:
    import google.generativeai as genai
    genai.configure(api_key=get_gemini_key())
    model = genai.GenerativeModel(
        model_name="gemini-3.5-flash-lite",
        system_instruction=system or None,
        generation_config={
            "temperature": 0.1,
            "max_output_tokens": 8192,
            # Ask for strict JSON when analyzing clauses; the summary stays plain text.
            "response_mime_type": "application/json" if system == SYSTEM_PROMPT else "text/plain",
        }
    )
    response = model.generate_content(prompt)
    return response.text.strip()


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
    all_findings = []
    errors = []
    succeeded = 0

    eligible = [c for c in chunks if len(c.strip()) > 80]
    chunks_to_analyze = eligible[:max_chunks]
    if not chunks_to_analyze:
        return {"error": "Not enough readable text to analyze."}
    skipped = len(eligible) - len(chunks_to_analyze)

    for i, chunk in enumerate(chunks_to_analyze):
        prompt = (
            f"Analyze this contract section (part {i+1} of {len(chunks_to_analyze)}) "
            f"and return a JSON array of risk findings:\n\n{chunk}"
        )
        try:
            findings = _retry(lambda: _extract_json(_call_llm(prompt, SYSTEM_PROMPT)))
            if isinstance(findings, list):
                valid = []
                for f in findings:
                    if isinstance(f, dict) and all(k in f for k in ["category", "severity", "clause_text", "explanation"]):
                        f["severity"] = f.get("severity", "low").lower()
                        if f["severity"] not in ("high", "medium", "low"):
                            f["severity"] = "medium"
                        valid.append(f)
                all_findings.extend(valid)
                succeeded += 1
        except json.JSONDecodeError as e:
            errors.append(f"JSON parse error on chunk {i+1}: {e}")
            continue
        except ValueError as e:
            if "No API key" in str(e):
                return {"error": str(e)}
            errors.append(f"Chunk {i+1} error: {e}")
            continue
        except Exception as e:
            err = str(e)
            if "404" in err or "not found" in err.lower():
                return {"error": f"Model not found. Detail: {err}"}
            if "api_key" in err.lower() or "authentication" in err.lower():
                return {"error": f"Invalid API key: {err}"}
            errors.append(f"Chunk {i+1} error: {err}")
            continue

    if succeeded == 0:
        detail = errors[0] if errors else "The AI returned no usable response."
        return {"error": f"Analysis failed, so this contract has NOT been checked. {detail}"}

    warnings = []
    failed = len(chunks_to_analyze) - succeeded
    if failed:
        warnings.append(f"{failed} of {len(chunks_to_analyze)} sections could not be analyzed. Reason: {errors[-1][:200] if errors else 'unusable response'}.")
    if skipped:
        warnings.append(f"{skipped} sections were beyond the {max_chunks}-section limit and were not analyzed.")

    all_findings = _deduplicate(all_findings)
    all_findings.sort(key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x.get("severity", "low"), 2))
    summary = _generate_summary(all_findings)

    return {"findings": all_findings, "summary": summary, "errors": errors, "warnings": warnings}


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
        f"- [{f.get('severity','').upper()}] {f.get('category','')}: {f.get('explanation','')}"
        for f in findings[:10]
    )
    prompt = (
        f"Write a 3-4 sentence plain English executive summary for someone about to sign a contract.\n"
        f"Risk counts: High={high}, Medium={med}, Low={low}\n\n"
        f"Key issues:\n{desc if desc else 'No major issues found.'}\n\n"
        f"Be direct and practical. Mention the most serious concerns first. No legal jargon."
    )
    try:
        return _retry(lambda: _call_llm(prompt))
    except Exception:
        if not findings:
            return "No significant risk clauses were detected. Always have a qualified attorney review before signing."
        return f"This contract contains {high} high-risk, {med} medium-risk, and {low} low-risk clauses. Review the findings carefully."
