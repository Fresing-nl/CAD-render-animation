"""1052d – scan shipping text, including Markdown emphasis and wrapped Python strings."""

SECS = 4      # until a run has recorded it (task 1022)
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = re.compile(
    r"\b(?:Fresing(?: menu)? [>→▸] (?:Surroundings maker|Units\b|Look\b|Keys\b|Learn\b|My learning list|"
    r"Tools and checks|User guide|Check for updates|Welcome screen|About Fresing Render|Open the Learning hub|"
    r"Learning hub|What.s new|Show (?:all|the Fresing|Blender|/ Hide)|Hide Blender|Back to the Fresing window)|"
    r"Help(?: menu)? [>→▸] (?:Make (?:demo|the Learning hub)|Open (?:demo|the app folder)|Cancel|Keys\b|"
    r"My usage|(?:Fresing Render )?PC check|Last picture|Test the app|Self-test|Fresing Render user guide|"
    r"Check for Fresing Render updates))", re.I)


def paths():
    for folder, pattern in (("fresing_render", "*.py"), ("docs/guide", "*.md"), ("app_template", "*.py"),
                            ("fresing_render/licenses", "*.md")):
        yield from (ROOT / folder).rglob(pattern)
    for name in ("docs/README-install.txt", "docs/COMPANY-USE.md", "installer/Install-FresingRender.ps1",
                 "THIRD-PARTY-NOTICES.md", "tests/data/guide_questions.json"):
        yield ROOT / name


def old_paths(text):
    text = re.sub(r'"\s*\n\s*"', "", text)
    return OLD.findall(" ".join(text.replace("**", "").split()))


def test_no_old_directions():
    found = {}
    for path in paths():
        hits = old_paths(path.read_text(encoding="utf-8"))
        if hits:
            found[str(path.relative_to(ROOT))] = hits
    assert not found
