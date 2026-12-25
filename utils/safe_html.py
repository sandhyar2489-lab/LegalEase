"""Escape untrusted text before placing it inside unsafe_allow_html blocks."""

import html

# Characters that Streamlit's Markdown would still interpret after HTML escaping.
_MARKDOWN = {c: f"&#{ord(c)};" for c in "[]*_`$~\\"}


def esc(value) -> str:
    text = html.escape(str(value), quote=True).translate(str.maketrans(_MARKDOWN))
    return "<br>".join(text.splitlines())
