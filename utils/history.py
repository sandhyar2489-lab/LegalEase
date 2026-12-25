"""
History manager for LegalEase.
Saves contract uploads, analysis results, and chat history per user.

Folder structure:
  data/
    uploads/<user_id>/          ← saved contract files
    history/<user_id>/          ← JSON analysis records
      index.json                ← list of all analyses
      <analysis_id>.json        ← full analysis detail
"""

import json
import uuid
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

BASE_DIR = Path(__file__).parent.parent / "data"
UPLOADS_DIR = BASE_DIR / "uploads"
HISTORY_DIR = BASE_DIR / "history"


def _user_upload_dir(user_id: str) -> Path:
    p = UPLOADS_DIR / user_id
    p.mkdir(parents=True, exist_ok=True)
    return p


def _user_history_dir(user_id: str) -> Path:
    p = HISTORY_DIR / user_id
    p.mkdir(parents=True, exist_ok=True)
    return p


def _index_path(user_id: str) -> Path:
    return _user_history_dir(user_id) / "index.json"


def _load_index(user_id: str) -> List[Dict]:
    idx = _index_path(user_id)
    if idx.exists():
        return json.loads(idx.read_text())
    return []


def _save_index(user_id: str, index: List[Dict]):
    _index_path(user_id).write_text(json.dumps(index, indent=2))


def save_analysis(
    user_id: str,
    filename: str,
    file_bytes: bytes,
    file_ext: str,
    findings: List[Dict],
    summary: str,
    risk_score: int,
    contract_text: str,
    warnings: Optional[List[str]] = None,
) -> str:
    """
    Save a completed analysis to disk.
    Returns the analysis_id.
    """
    analysis_id = str(uuid.uuid4())[:12]
    timestamp = datetime.now().isoformat()

    # Save uploaded file
    safe_name = f"{analysis_id}_{filename.replace(' ', '_')}"
    upload_path = _user_upload_dir(user_id) / safe_name
    upload_path.write_bytes(file_bytes)

    # Save full analysis JSON
    analysis_data = {
        "analysis_id": analysis_id,
        "filename": filename,
        "file_path": str(upload_path),
        "file_ext": file_ext,
        "timestamp": timestamp,
        "risk_score": risk_score,
        "summary": summary,
        "findings": findings,
        "contract_text": contract_text,
        "warnings": warnings or [],
        "chat_history": [],
    }

    detail_path = _user_history_dir(user_id) / f"{analysis_id}.json"
    detail_path.write_text(json.dumps(analysis_data, indent=2))

    # Update index
    index = _load_index(user_id)
    index.insert(0, {
        "analysis_id": analysis_id,
        "filename": filename,
        "timestamp": timestamp,
        "risk_score": risk_score,
        "finding_count": len(findings),
        "high_count": sum(1 for f in findings if f.get("severity") == "high"),
        "medium_count": sum(1 for f in findings if f.get("severity") == "medium"),
        "low_count": sum(1 for f in findings if f.get("severity") == "low"),
        "summary_short": summary[:120] + "..." if len(summary) > 120 else summary,
    })
    _save_index(user_id, index)

    return analysis_id


def get_history_index(user_id: str) -> List[Dict]:
    """Return list of all past analyses (summary only)."""
    return _load_index(user_id)


def get_analysis_detail(user_id: str, analysis_id: str) -> Optional[Dict]:
    """Return the full analysis detail for a given analysis_id."""
    path = _user_history_dir(user_id) / f"{analysis_id}.json"
    if path.exists():
        return json.loads(path.read_text())
    return None


def append_chat_message(user_id: str, analysis_id: str, role: str, content: str):
    """Append a chat message to an existing analysis record."""
    path = _user_history_dir(user_id) / f"{analysis_id}.json"
    if path.exists():
        data = json.loads(path.read_text())
        if "chat_history" not in data:
            data["chat_history"] = []
        data["chat_history"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        path.write_text(json.dumps(data, indent=2))


def delete_analysis(user_id: str, analysis_id: str) -> bool:
    """Delete an analysis and its uploaded file."""
    detail = get_analysis_detail(user_id, analysis_id)
    if not detail:
        return False

    # Delete file
    fp = Path(detail.get("file_path", ""))
    if fp.exists():
        fp.unlink()

    # Delete detail JSON
    detail_path = _user_history_dir(user_id) / f"{analysis_id}.json"
    if detail_path.exists():
        detail_path.unlink()

    # Remove from index
    index = _load_index(user_id)
    index = [i for i in index if i["analysis_id"] != analysis_id]
    _save_index(user_id, index)
    return True
