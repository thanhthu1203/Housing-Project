"""Build the About page from a readable HTML template and retained study notes."""

from pathlib import Path
import html
import json
import re
import textwrap

ROOT = Path(__file__).resolve().parents[1]


def render_study_notes(notes):
    """Keep the original analytical wording available in an optional disclosure."""
    sections = []
    for key, title, paragraph in notes:
        body = textwrap.fill(html.escape(paragraph), width=92)
        sections.append(
            f'<section id="study-{key}">\n'
            f"  <h3>{html.escape(title)}</h3>\n"
            f"  <p>{body}</p>\n"
            "</section>"
        )
    return "\n".join(sections)


def main():
    template = (ROOT / "scripts/templates/about.html").read_text()
    notes = json.loads((ROOT / "config/methodology.json").read_text())
    page = re.sub(
        r"(?m)^([ \t]*)<!-- STUDY_NOTES -->",
        lambda match: textwrap.indent(render_study_notes(notes), match[1]),
        template,
    )
    (ROOT / "dist/about.html").write_text(page)
    old_page = ROOT / "dist/methodology.html"
    if old_page.exists():
        old_page.unlink()
    print("About this project page generated")


if __name__ == "__main__":
    main()
