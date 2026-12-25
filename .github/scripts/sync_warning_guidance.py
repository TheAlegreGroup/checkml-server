"""Export CheckML's documented warning tables for offline server rendering."""

import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
DESTINATION = ROOT / "assets/warning_guidance.json"
SOURCE_URL = "https://checkml.readthedocs.io/en/latest/CheckML/score.html#list-of-warnings"
HEADERS = ["Warning as printed in the PDF", "Problem type",
           "Explanation, trigger, and implications", "Suggested actions"]


def export_guidance(source: str) -> dict:
    """Read the four-column RST tables; reject missing cells and conflicting entries."""
    section = source.split(".. tab-item:: List of warnings", 1)[1].split(
        ".. tab-item:: CV-Test Split Diagnostic", 1)[0]
    entries = {}
    area, cells = None, []

    def finish_row():
        if not cells:
            return
        values = [" ".join(cell) for cell in cells]
        if values == HEADERS:
            return
        if len(values) != 4 or not all(values) or area is None:
            raise ValueError(f"Invalid warning table row: {values}")
        name, problem_type, explanation, actions = values
        if not re.match(r"\*\*(Severe|Moderate)\.\*\* ", explanation):
            raise ValueError(f"Missing documented severity: {name}")
        record = {"name": name, "problem_type": problem_type,
                  "explanation": explanation, "actions": actions, "areas": [area]}
        if name in entries:
            previous = entries[name]
            if any(previous[key] != record[key] for key in ("problem_type", "explanation", "actions")):
                raise ValueError(f"Conflicting documentation for warning: {name}")
            if area in previous["areas"]:
                raise ValueError(f"Repeated warning in {area}: {name}")
            previous["areas"].append(area)
        else:
            entries[name] = record

    for line in section.splitlines():
        if line.strip() in {"**Interpolation**", "**Boundary robustness**"}:
            finish_row()
            cells = []
            area = "interpolation" if line.strip() == "**Interpolation**" else "boundary"
        elif line.startswith("         * - "):
            finish_row()
            cells = [[line[len("         * - "):].strip()]]
        elif line.startswith("           - ") and cells:
            cells.append([line[len("           - "):].strip()])
        elif line.startswith("             ") and cells:
            cells[-1].append(line.strip())
        elif cells:
            finish_row()
            cells = []
    finish_row()
    if not entries or {area for entry in entries.values() for area in entry["areas"]} != {"interpolation", "boundary"}:
        raise ValueError("Both documented warning tables are required")
    return {"source_url": SOURCE_URL,
            "source_sha256": hashlib.sha256(section.encode("utf-8")).hexdigest(),
            "warnings": list(entries.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Path to CheckML's docs/CheckML/score.rst")
    parser.add_argument("--check", action="store_true", help="Fail if the exported guidance needs updating")
    args = parser.parse_args()
    payload = export_guidance(args.source.read_text(encoding="utf-8"))
    content = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not DESTINATION.is_file() or DESTINATION.read_text(encoding="utf-8") != content:
            parser.exit(1, "Warning guidance is out of date; run this script without --check.\n")
    else:
        DESTINATION.write_text(content, encoding="utf-8")
    print(f"{'Verified' if args.check else 'Exported'} {len(payload['warnings'])} documented warnings.")


if __name__ == "__main__":
    main()
