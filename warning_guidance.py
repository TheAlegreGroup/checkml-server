"""Match report warning names to the guidance exported from CheckML's documentation."""

import html
import json
from pathlib import Path
import re
import unicodedata

CATALOG = json.loads((Path(__file__).resolve().parent / "assets/warning_guidance.json").read_text(encoding="utf-8"))


def _normalized(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "\u00ad": ""}))
    return " ".join(text.split()).casefold()


_BY_NAME = {_normalized(entry["name"]): entry for entry in CATALOG["warnings"]}
_PARAMETER = next(entry for entry in CATALOG["warnings"] if "{parameter}" in entry["name"])
_PARAMETER_PATTERN = re.compile(re.escape(_normalized(_PARAMETER["name"])).replace(
    re.escape("{parameter}"), r"[a-z_][a-z0-9_]*"))


def guidance_for(warning: str) -> dict | None:
    """Use exact normalized names, including the documented parameter placeholder.

    Never guess from a section number or a partial/fuzzy name: different warnings
    share sections but have different causes and recommended actions.
    """
    normalized = _normalized(warning)
    return _BY_NAME.get(normalized) or (_PARAMETER if _PARAMETER_PATTERN.fullmatch(normalized) else None)


def _inline_rst(text: str) -> str:
    """Render only the inline bold/code used in the tables, escaping all HTML."""
    escaped = html.escape(text)
    return re.sub(r"\*\*(.+?)\*\*|``(.+?)``", lambda match:
                  f"<strong>{match[1]}</strong>" if match[1] else f"<code>{match[2]}</code>", escaped)


def guidance_html(warning: str) -> str:
    entry = guidance_for(warning)
    if entry is None:
        explanation = "This warning has no matching entry in the bundled documentation. Review the referenced report section for its meaning."
        actions = "Review the report and the List of warnings help box before deciding how to address this issue."
    else:
        explanation, actions = entry["explanation"], entry["actions"]
    boxes = "".join(
        f'<section class="warning-guidance-box"><h5>{title}</h5><p>{_inline_rst(text)}</p></section>'
        for title, text in (("Explanation, trigger, and implications", explanation), ("Suggested actions", actions))
    )
    return '<div class="warning-guidance">' + boxes + '</div>'
