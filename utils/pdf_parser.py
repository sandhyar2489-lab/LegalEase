"""
PDF text extraction.
Tries PyMuPDF → pdfplumber → pypdf → raw text decode.
Install at least one: pip install pymupdf
"""

import io


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF bytes. Tries multiple libraries in order."""

    # ── 1. PyMuPDF (fastest) ──────────────────────────────────────
    try:
        import fitz  # pymupdf
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc)
        doc.close()
        if text.strip():
            return text.strip()
    except ImportError:
        pass
    except Exception:
        pass

    # ── 2. pdfplumber ─────────────────────────────────────────────
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        if text.strip():
            return text.strip()
    except ImportError:
        pass
    except Exception:
        pass

    # ── 3. pypdf (pure Python, no C deps) ────────────────────────
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        text = "\n".join(
            page.extract_text() or "" for page in reader.pages
        )
        if text.strip():
            return text.strip()
    except ImportError:
        pass
    except Exception:
        pass

    # ── 4. Nothing worked ─────────────────────────────────────────
    raise RuntimeError(
        "Could not extract PDF text. Please install a PDF library:\n\n"
        "    pip install pymupdf\n\n"
        "Then restart the app."
    )
