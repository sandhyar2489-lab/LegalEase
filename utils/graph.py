"""
LangGraph workflow:  analyze -> verify -> summarize
If no section can be analyzed, the graph ends straight after "analyze".
"""

import json
from difflib import SequenceMatcher
from typing import List, TypedDict

from langgraph.graph import END, START, StateGraph

from utils import analyzer
from utils.prompts import load_prompt


class State(TypedDict, total=False):
    full_text: str
    chunks: List[str]
    max_chunks: int
    findings: list
    errors: List[str]
    warnings: List[str]
    error: str
    summary: str


def analyze(state: State) -> State:
    eligible = [c for c in state["chunks"] if len(c.strip()) > 80]
    selected = eligible[: state["max_chunks"]]
    if not selected:
        return {"error": "Not enough readable text to analyze."}

    findings, errors, succeeded = [], [], 0
    for i, chunk in enumerate(selected):
        prompt = (
            f"Analyze this contract section (part {i+1} of {len(selected)}) "
            f"and return a JSON array of risk findings:\n\n{chunk}"
        )
        try:
            result = analyzer._retry(
                lambda: analyzer._extract_json(analyzer._call_llm(prompt, analyzer.SYSTEM_PROMPT))
            )
        except Exception as e:
            message = str(e)
            if "No API key" in message:
                return {"error": message}
            if "404" in message or "not found" in message.lower():
                return {"error": f"Model not found. Detail: {message}"}
            if "api_key" in message.lower() or "authentication" in message.lower():
                return {"error": f"Invalid API key: {message}"}
            errors.append(f"Chunk {i+1} error: {message}")
            continue
        if not isinstance(result, list):
            errors.append(f"Chunk {i+1} error: unexpected response")
            continue
        succeeded += 1
        for f in result:
            if isinstance(f, dict) and all(k in f for k in ["category", "severity", "clause_text", "explanation"]):
                f["severity"] = str(f["severity"]).lower()
                if f["severity"] not in ("high", "medium", "low"):
                    f["severity"] = "medium"
                findings.append(f)

    if succeeded == 0:
        return {"error": f"Analysis failed, so this contract has NOT been checked. {errors[0]}"}

    warnings = []
    failed = len(selected) - succeeded
    if failed:
        warnings.append(f"{failed} of {len(selected)} sections could not be analyzed. Reason: {errors[-1][:200]}.")
    skipped = len(eligible) - len(selected)
    if skipped:
        warnings.append(f"{skipped} sections were beyond the {state['max_chunks']}-section limit and were not analyzed.")
    return {"findings": findings, "errors": errors, "warnings": warnings}


def _normal(text) -> str:
    return " ".join(str(text).split()).lower()


def merge_overlaps(findings: list) -> list:
    """Drop findings that repeat a quote from overlapping sections."""
    order = {"high": 0, "medium": 1, "low": 2}
    kept = []
    # Most severe first, then longest quote, so the best version survives.
    for f in sorted(findings, key=lambda f: (order[f["severity"]], -len(str(f["clause_text"])))):
        quote = _normal(f["clause_text"])
        for other in kept:
            if other["category"] != f["category"]:
                continue
            seen = _normal(other["clause_text"])
            match = SequenceMatcher(None, quote, seen, autojunk=False).find_longest_match()
            if match.size >= 0.8 * min(len(quote), len(seen)):
                break
        else:
            kept.append(f)
    return kept


def verify(state: State) -> State:
    """Merge repeats, check quotes against the contract, then check explanations."""
    findings = merge_overlaps(state["findings"])
    errors = list(state["errors"])
    if findings:
        items = [
            {"index": i, "clause_text": f["clause_text"], "explanation": f["explanation"]}
            for i, f in enumerate(findings)
        ]
        try:
            fixes = analyzer._retry(
                lambda: analyzer._extract_json(analyzer._call_llm(json.dumps(items), load_prompt("verify_v1")))
            )
            for fix in fixes:
                i, text = fix.get("index"), fix.get("explanation")
                if isinstance(i, int) and 0 <= i < len(findings) and isinstance(text, str) and text.strip():
                    findings[i]["explanation"] = text.strip()
        except Exception as e:
            errors.append(f"Verification step failed: {e}")

        contract = _normal(state["full_text"])
        for f in findings:
            if _normal(f["clause_text"]).strip(' ."') not in contract:
                f["explanation"] += " (Please check this quote against your contract.)"
    return {"findings": findings, "errors": errors}


def summarize(state: State) -> State:
    return {"summary": analyzer._generate_summary(state["findings"])}


def build_graph():
    graph = StateGraph(State)
    graph.add_node("analyze", analyze)
    graph.add_node("verify", verify)
    graph.add_node("summarize", summarize)
    graph.add_edge(START, "analyze")
    graph.add_conditional_edges("analyze", lambda s: "stop" if s.get("error") else "go", {"stop": END, "go": "verify"})
    graph.add_edge("verify", "summarize")
    graph.add_edge("summarize", END)
    return graph.compile()


GRAPH = build_graph()


def run_analysis(full_text: str, chunks: List[str], max_chunks: int) -> State:
    return GRAPH.invoke({"full_text": full_text, "chunks": chunks, "max_chunks": max_chunks})
