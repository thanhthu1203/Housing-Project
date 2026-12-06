"""Bundle local modules into an optional, generated offline preview.

Edit dist/js/, dist/css/ and scripts/templates/about.html as the source of truth.
This bundler supports the project's named ES imports and exports without npm.
"""

import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
IMPORT = re.compile(
    r"^import\s*\{(?P<names>[^}]+)\}\s*from\s*[\"'](?P<path>[^\"']+)[\"'];?",
    re.MULTILINE,
)
EXPORT = re.compile(r"\bexport\s+(?:async\s+)?(?:function|const)\s+(\w+)")


def bundle_modules(entry):
    """Visit dependencies first and isolate each module in its own scope."""
    namespaces = {}
    visiting = set()
    chunks = []

    def visit(path):
        path = path.resolve()
        if path in visiting:
            raise ValueError(f"Circular module dependency: {path.name}")
        if path in namespaces:
            return namespaces[path]
        if not path.is_relative_to((DIST / "js").resolve()):
            raise ValueError(f"Module outside the source directory: {path}")

        visiting.add(path)
        source = path.read_text()
        bindings = []
        for match in IMPORT.finditer(source):
            dependency = visit(path.parent / match["path"])
            names = re.sub(r"\b(\w+)\s+as\s+(\w+)\b", r"\1: \2", match["names"])
            bindings.append(f"const {{{names}}} = {dependency};")

        exported = EXPORT.findall(source)
        source = IMPORT.sub("", source)
        source = re.sub(r"\bexport\s+(?=(?:async\s+)?(?:function|const)\b)", "", source)
        namespace = f"HouseLensModule{len(namespaces)}"
        chunks.append(
            f"// Module: dist/js/{path.name}\nconst {namespace} = (() => {{\n"
            + "\n".join(bindings)
            + "\n"
            + source
            + "\nreturn {"
            + ", ".join(exported)
            + "};\n})();\n"
        )
        namespaces[path] = namespace
        visiting.remove(path)
        return namespace

    visit(entry)
    return "\n".join(chunks)


def embed_about_page():
    page = (DIST / "about.html").read_text()
    main = re.search(
        r'<main id="about-content" class="about-shell">(.*?)</main>', page, re.S
    )
    if main is None:
        raise ValueError("About page must contain its documented main element")
    contents = main[1].replace('href="index.html"', 'href="#main"')
    return (
        '<details id="about-project" class="about-shell embedded-about">\n'
        "<summary>About this project</summary>\n"
        + contents
        + "\n</details>\n"
    )


def main():
    page = (DIST / "index.html").read_text()
    css = "\n".join(
        (DIST / "css" / name).read_text() for name in ["style.css", "about.css"]
    )
    for ending in [" />", ">"]:
        page = page.replace(
            '<link rel="stylesheet" href="css/style.css"' + ending,
            "<style>\n" + css + "\n</style>",
        )
    page = re.sub(r'<script\s+defer\s+src="vendor/d3.v7.min.js"></script>', "", page)
    page = re.sub(r'<script\s+type="module"\s+src="js/app.js"></script>', "", page)
    page = page.replace('href="about.html"', 'href="#about-project"')

    # Generated data stays separate from the editable custom application modules.
    payload = json.dumps(json.loads((DIST / "data/dashboard.json").read_text()), indent=2)
    payload = payload.replace("</", "<\\/")
    vendor = (DIST / "vendor/d3.v7.min.js").read_text()
    javascript = bundle_modules(DIST / "js/app.js").replace("</", "<\\/")
    about_handler = """
document.querySelectorAll('a[href="#about-project"]').forEach(link => {
  link.addEventListener('click', () => {
    document.getElementById('about-project').open = true;
  });
});
"""
    embedded = (
        embed_about_page()
        + "\n<!-- GENERATED DATA: edit the Python pipeline, not this JSON block. -->\n"
        + '<script id="embedded-data" type="application/json">\n'
        + payload
        + "\n</script>\n<!-- Third-party D3 distribution, retained unchanged."
        " -->\n<script>"
        + vendor
        + "</script>\n<!-- Bundled from the readable dist/js modules. -->\n<script>\n"
        + javascript
        + about_handler
        + "\n</script>\n"
    )
    page = page.replace("</body>", embedded + "</body>")
    page = page.replace(
        "<!doctype html>",
        "<!doctype html>\n<!-- GENERATED PREVIEW. Edit dist/ and"
        " scripts/templates/about.html. -->",
        1,
    )
    (ROOT / "OPEN_HouseLens_v3.html").write_text(page)
    for name in ["OPEN_HouseLens_v2.html", "HouseLens_Preview.html"]:
        (ROOT / name).unlink(missing_ok=True)
    print("Portable HTML generated: OPEN_HouseLens_v3.html")


if __name__ == "__main__":
    main()
