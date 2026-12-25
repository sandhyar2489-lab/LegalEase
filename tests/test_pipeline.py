import json

from langchain_core.embeddings import Embeddings

from utils import analyzer, rag
from utils.graph import merge_overlaps

CLAUSE = "The company may end this agreement at any time without notice."
CHUNK = (CLAUSE + " ") * 3


def finding(text, severity="high", category="Termination"):
    return {"category": category, "severity": severity, "clause_text": text, "explanation": "wrong"}


def test_overlapping_quotes_are_merged():
    full = "This Agreement shall automatically renew for successive one-year terms."
    result = merge_overlaps([finding(full), finding("ll automatically renew for successive one-year terms.")])
    assert [f["clause_text"] for f in result] == [full]


def test_different_clauses_are_kept():
    assert len(merge_overlaps([finding(CLAUSE), finding("Recipient waives any right to a jury trial.")])) == 2


def test_verify_step_corrects_explanations(monkeypatch):
    replies = iter([
        json.dumps([finding(CLAUSE)]),
        json.dumps([{"index": 0, "explanation": "fixed"}]),
        "summary",
    ])
    monkeypatch.setattr(analyzer, "_call_llm", lambda *a: next(replies))
    result = analyzer.analyze_contract(CHUNK, [CHUNK])
    assert result["findings"][0]["explanation"] == "fixed"


def test_invented_quote_is_flagged(monkeypatch):
    replies = iter([json.dumps([finding("A quote that is not there.")]), "[]", "summary"])
    monkeypatch.setattr(analyzer, "_call_llm", lambda *a: next(replies))
    result = analyzer.analyze_contract(CHUNK, [CHUNK])
    assert "check this quote" in result["findings"][0]["explanation"]


class FakeEmbeddings(Embeddings):
    words = ["jury", "renew", "payment"]

    def embed_query(self, text):
        return [text.lower().count(w) + 0.01 for w in self.words]

    def embed_documents(self, texts):
        return [self.embed_query(t) for t in texts]


def test_retrieval_picks_the_relevant_part(monkeypatch):
    monkeypatch.setattr(rag, "_embeddings", lambda key: FakeEmbeddings())
    rag._index.cache_clear()
    text = "\n\n".join(["Payment is due monthly. " * 30, "You waive a jury trial. " * 30, "Terms renew yearly. " * 30])
    out = rag.retrieve(text, "Do I get a jury?", "key", k=1)
    # A little overlap from the neighbouring chunk is expected.
    assert out.count("jury") > 10 > out.count("Payment")
