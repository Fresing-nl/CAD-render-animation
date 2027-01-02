"""1051c: only whole, independent entries settle a conflict in the four named places."""

SECS = 15      # until a run has recorded it (task 1022)
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import merge_train as mt  # noqa: E402

LINES = "fresing_render/pccheck/lines/motion.py"
FUNCTIONS = "fresing_render/core/functions/motion.py"
TOUR = "fresing_render/blender/tour_sets/basics.py"
COMPANY = "docs/COMPANY-USE.md"
HEADER = "| # | What |\n| --- | --- |\n"


def line(key):
    return (f'\n\n@line("{key}", "A title", "next",\n      order=5)\n'
            f'def check_{key}(ctx):\n    # Keep {key} as written\n    return "{key}"\n')


def fn(key):
    return f'fn(id="{key}", order=5,\n   title="A title")  # {key}\n'


def stop(key):
    return f'stop("{key}", MOTION, "basics", "Move",\n     "See the crane")\n'


def row(key):
    return f'| {key} | Item {key} |\n'


@pytest.mark.parametrize("path,head,entry", [
    (LINES, "from ..checks import line\n", line),
    (FUNCTIONS, "from . import fn\n", fn),
    (TOUR, "from ..tour import stop\n", stop),
    (COMPANY, HEADER, row),
])
def test_real_git_keeps_both_in_the_middle_in_either_direction(tmp_path, path, head, entry):
    def git(*args):
        return subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True, text=True).stdout

    git("init", "-q", "-b", "base")
    git("config", "user.name", "test")
    git("config", "user.email", "test@example.org")
    mt.install_driver(str(tmp_path))
    (tmp_path / ".gitattributes").write_bytes((ROOT / ".gitattributes").read_bytes())
    file = tmp_path / path
    file.parent.mkdir(parents=True)
    prefix, end = head + entry("1"), entry("5")
    for branch, middle in [("base", ""), ("left", entry("4")), ("right", entry("2") + entry("3"))]:
        if branch != "base":
            git("checkout", "-qb", branch, "base")
        file.write_text(prefix + middle + end)
        git("add", ".gitattributes", path)
        git("commit", "-qm", branch)
    for a, b in [("left", "right"), ("right", "left")]:
        git("checkout", "--detach", a)
        git("merge", "--no-edit", b)
        assert file.read_text() == prefix + entry("2") + entry("3") + entry("4") + end


def driver(path, base, left, right):
    return mt._driver_text(base, left, right, path)


@pytest.mark.parametrize("path,base,entry", [
    (LINES, line("a"), line),
    (FUNCTIONS, fn("a"), fn),
    (TOUR, stop("a"), stop),
    (COMPANY, HEADER + row("1"), row),
])
def test_duplicate_ids_and_edits_stay_conflicts(path, base, entry):
    two, three = entry("2"), entry("3")
    edited = base.replace("title", "word").replace("crane", "ship").replace("Item", "Name")
    assert edited != base
    for a, b in [(base + two, base + two + three), (base + two * 2, base + three),
                 (base + two, base + base + three), (base + two, edited + three)]:
        assert driver(path, base, a, b)[1]
    # The same new id at separate locations, even where Git sees no overlap.
    end = entry("4") + entry("5")
    assert driver(path, base + end, base + two + end, base + end + two)[1]


@pytest.mark.parametrize("bad", [
    'fn(id=variable)\n', 'fn(**kw)\n', 'fn(id="b", title=fn(id="c"))\n',
    'fn(id="b", order=(x := 2))\n', 'fn(id="b"); flag = True\n',
    'fn(id="b") # note\rflag = True\n', 'fn(id="b"\n', 'fn(id="\\x63")\n',
    'if True:\n    fn(id="b")\n', '"""\nfn(id="b")\n"""\n',
    'from elsewhere import helper\n' + fn("b"), 'fn(id="b", order=1, order=2)\n',
])
def test_unknown_python_and_disguised_duplicates_are_not_entries(bad):
    base = fn("a")
    text, left = driver(FUNCTIONS, base, base + bad, base + fn("c"))
    assert left and "<<<<<<<" in text


def test_a_merge_cannot_drop_an_entry_inside_a_string_or_code_fence():
    base = "# space\n# note\n" + fn("old")
    ours = "# space\n" + fn("new") + "# note\n" + fn("old")
    theirs = '"""\n# space\n# note\n"""\n' + fn("old")
    table = HEADER + row("1") + row("4") + row("5")
    for path, before, a, b in [(FUNCTIONS, base, ours, theirs),
                               (COMPANY, table, table.replace(row("4"), row("2") + row("4")), "```\n" + table + "```\n")]:
        assert mt.git_hunks(before, a, b)[2]
        assert driver(path, before, a, b)[1]


def test_pc_check_decorator_and_definition_are_one_entry():
    base = line("old")
    for bad in ["@other" + line("b"), line("b").replace("check_b", "check_a"),
                line("b").replace("check_b", "line"), line("b").replace("@line", "@other")]:
        assert driver(LINES, base, base + line("a"), base + bad)[1]
    # Changing the body of an existing entry while adding a different one is unsafe.
    assert driver(LINES, base, base + line("a"), base.replace("return", "yield") + line("b"))[1]


def test_comments_crlf_and_multiple_gaps_survive():
    start, end = fn("a"), fn("z")
    first = "# readable\n" + fn("b")
    left = start + first + end + fn("f")
    right = start + fn("c") + end + fn("e")
    text, clash = driver(FUNCTIONS, *(s.replace("\n", "\r\n") for s in (start + end, left, right)))
    assert not clash
    assert text == (start + first + fn("c") + end + fn("e") + fn("f")).replace("\n", "\r\n")


def test_tour_builders_and_stops_keep_their_own_ids():
    base = "from ..tour import tour_set, stop\n"
    builder = '@tour_set("a", "One")\ndef build_one(b):\n    pass\n'
    assert driver(TOUR, base, base + builder, base + stop("b")) == (base + stop("b") + builder, 0)
    assert driver(TOUR, base, base + builder, base + builder.replace("build_one", "build_two"))[1]


@pytest.mark.parametrize("bad", ["| 2 |\n", "| 2 | bad | extra |\n", "| | blank |\n", "| 02 | alias |\n",
                                "| 3 | same |\n", "| 2 | broken\\|\n", "# Heading\n" + row("2")])
def test_only_complete_rows_in_the_table(bad):
    base = HEADER + row("1")
    assert driver(COMPANY, base, base + bad, base + row("3"))[1]


@pytest.mark.parametrize("before,after", [("```\n", "```\n"), ("<!--\n", "-->\n")])
def test_examples_are_not_tables(before, after):
    base = before + HEADER + row("1")
    assert driver(COMPANY, base + after, base + row("2") + after, base + row("3") + after)[1]


def test_a_second_table_and_prose_are_untouched():
    base = HEADER + row("1") + "\n## Files\n\n| What | Where |\n| --- | --- |\n"
    assert driver(COMPANY, base, base + row("B"), base + row("A")) == (base + row("A") + row("B"), 0)


def test_allowlist_is_exact():
    import merge_entries
    for path in ["other/" + LINES, FUNCTIONS + ".txt", TOUR.replace("basics", "dir/basics"),
                 "fresing_render/licenses/COMPANY-USE.md", "docs/OTHER.md"]:
        assert merge_entries.kind(path) is None


def test_a_decorated_definition_cannot_replace_an_existing_helper_or_the_decorator():
    base = "def helper(ctx): return 1\n"
    for extra in [line("a").replace("check_a", "helper"), line("a").replace("(ctx)", "(ctx=(line := 0))")]:
        assert driver(LINES, base, base + extra, base + line("b"))[1]


def test_edits_to_separate_lines_of_one_entry_need_a_person():
    base = line("old")
    ours = base.replace("A title", "Changed")
    theirs = base.replace('return "old"', 'return "new"')
    assert mt.git_hunks(base, ours, theirs)[2]
    text, conflict = driver(LINES, base, ours, theirs)
    assert conflict and "<<<<<<<" in text and ">>>>>>>" in text
    assert ours in text and theirs in text


def test_unrelated_clean_git_edits_are_kept():
    a, b = fn("a"), fn("b")
    first = a.replace("order=5", "order=3")
    second = b.replace("A title", "Second title")
    assert driver(FUNCTIONS, a + b, first + b, a + second) == (first + second, 0)
