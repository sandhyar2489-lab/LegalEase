"""
Interactive Q&A about a contract — uses same LLM as analyzer (Gemini or Anthropic).
"""

import os
from typing import List, Dict
from dotenv import load_dotenv

from utils.analyzer import MODEL
from utils.prompts import load_prompt
from utils.rag import retrieve

load_dotenv()

MAX_CONTRACT_CHARS = 100_000

SYSTEM = (
    "You are LegalEase, a helpful legal contract assistant. "
    "You have been given a contract. Answer questions about it in plain English, "
    "as if explaining to a friend with no legal background. "
    "Be direct and concise. Highlight any risks in your answer. "
    "If the answer isn't clearly in the contract, say so honestly."
)


def _get_gemini_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()


def _get_anthropic_key() -> str:
    return os.getenv("ANTHROPIC_API_KEY", "").strip()


def answer_question(question: str, contract_text: str, history: List[Dict], api_key: str = None) -> str:
    """Answer a question about the contract, with conversation history context."""
    try:
        if _get_gemini_key():
            return _gemini_chat(question, contract_text, history)
        elif _get_anthropic_key():
            return _anthropic_chat(question, contract_text, history)
        else:
            return "No API key found. Please add GEMINI_API_KEY or ANTHROPIC_API_KEY to your .env file."
    except Exception as e:
        return f"Sorry, I couldn't answer that right now. Error: {str(e)}"


def _gemini_chat(question: str, contract_text: str, history: List[Dict]) -> str:
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
    from langchain_google_genai import ChatGoogleGenerativeAI

    # Include the previous question so follow-ups like "and after that?" still find the right parts.
    previous = [m["content"] for m in history if m["role"] == "user"][-1:]
    try:
        context = retrieve(contract_text, " ".join(previous + [question]), _get_gemini_key())
    except Exception:
        context = contract_text[:MAX_CONTRACT_CHARS]  # fall back to the whole contract

    messages = [SystemMessage(content=load_prompt("chat_v1"))]
    for msg in history[-6:]:
        cls = HumanMessage if msg["role"] == "user" else AIMessage
        messages.append(cls(content=msg["content"]))
    messages.append(HumanMessage(content=f"Contract parts:\n{context}\n\nQuestion: {question}"))

    llm = ChatGoogleGenerativeAI(
        model=MODEL, google_api_key=_get_gemini_key(), temperature=0.2, max_output_tokens=2048, max_retries=2
    )
    return str(llm.invoke(messages).text).strip()


def _anthropic_chat(question: str, contract_text: str, history: List[Dict]) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=_get_anthropic_key())

    messages = [
        {"role": "user", "content": f"Here is the contract:\n\n---\n{contract_text[:MAX_CONTRACT_CHARS]}\n---\nAnswer my questions about it."},
        {"role": "assistant", "content": "I've read the contract. Ask me anything and I'll explain it in plain English."}
    ]

    for msg in history[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": question})

    r = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=500,
        system=SYSTEM,
        messages=messages
    )
    return r.content[0].text.strip()
