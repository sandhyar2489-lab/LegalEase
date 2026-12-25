import json

import pytest

from utils import analyzer, auth, history
from utils.safe_html import esc

analyzer.RETRY_WAIT = 0

CHUNK = "This clause lets the company end the agreement at any time without notice. " * 3


def test_all_failures_return_an_error(monkeypatch):
    monkeypatch.setattr(analyzer, "_call_llm", lambda *a: "not json")
    result = analyzer.analyze_contract(CHUNK, [CHUNK, CHUNK])
    assert "error" in result and "findings" not in result


def test_partial_failure_warns(monkeypatch):
    replies = iter(["[]", "not json", "not json", "not json", "summary"])
    monkeypatch.setattr(analyzer, "_call_llm", lambda *a: next(replies))
    result = analyzer.analyze_contract(CHUNK, [CHUNK, CHUNK])
    assert result["warnings"][0].startswith("1 of 2 sections could not be analyzed. Reason:")


def test_more_than_eight_sections_are_analyzed(monkeypatch):
    calls = []
    monkeypatch.setattr(analyzer, "_call_llm", lambda *a: calls.append(a) or "[]")
    result = analyzer.analyze_contract(CHUNK, [CHUNK] * 30)
    assert len(calls) == 31  # 30 sections and 1 summary
    assert result["warnings"] == []


def test_section_limit_warns(monkeypatch):
    monkeypatch.setattr(analyzer, "_call_llm", lambda *a: "[]")
    result = analyzer.analyze_contract(CHUNK, [CHUNK] * 5, max_chunks=3)
    assert "2 sections" in result["warnings"][0]


def test_full_text_is_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(history, "UPLOADS_DIR", tmp_path / "u")
    monkeypatch.setattr(history, "HISTORY_DIR", tmp_path / "h")
    text = "x" * 50_000
    aid = history.save_analysis("u1", "a.txt", b"x", "txt", [], "s", 0, text)
    assert history.get_analysis_detail("u1", aid)["contract_text"] == text


def test_html_is_escaped():
    out = esc("<img src=x onerror=alert(1)>\n[click](http://bad)")
    assert "<img" not in out and "[" not in out and "<br>" in out


@pytest.fixture
def users_file(tmp_path, monkeypatch):
    path = tmp_path / "users.json"
    monkeypatch.setattr(auth, "USERS_FILE", path)
    return path


def test_passwords_use_bcrypt(users_file):
    auth.signup("A", "a@x.com", "secret123")
    assert json.loads(users_file.read_text())["a@x.com"]["password_hash"].startswith("$2")
    assert auth.login("a@x.com", "secret123")["success"]
    assert not auth.login("a@x.com", "wrong123")["success"]


def test_old_account_is_upgraded_at_login(users_file):
    users_file.write_text(json.dumps({"a@x.com": {"password_hash": auth._legacy_hash("secret123")}}))
    assert not auth.login("a@x.com", "wrong123")["success"]
    assert auth.login("a@x.com", "secret123")["success"]
    assert json.loads(users_file.read_text())["a@x.com"]["password_hash"].startswith("$2")


def test_long_password_is_rejected(users_file):
    assert not auth.signup("A", "a@x.com", "p" * 73)["success"]


def test_temporary_error_is_retried(monkeypatch):
    replies = iter([RuntimeError("429 quota exceeded"), "[]", "summary"])

    def fake(*args):
        reply = next(replies)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(analyzer, "_call_llm", fake)
    result = analyzer.analyze_contract(CHUNK, [CHUNK])
    assert result["warnings"] == [] and result["summary"] == "summary"
