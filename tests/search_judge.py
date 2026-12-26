"""Task 0880c: how the guide-search tests judge ``tests/data/guide_questions.json`` – shared by
``tests/test_user_guide.py`` and ``tests/test_app_search.py``.

**Hard** (every run): every question's section is in the top 3, in the guide and in the app; over all questions
together our search beats MiniSearch. **A warning only:** one question where MiniSearch is a place higher while ours is
still in the top 3 – every new section of the guide shifts the weights a little, and a task that is green alone must not
go red in the mix for that.

A failure says which question, which sections pushed in front, and the line for ``docs/SEARCH-WORDS.md`` – tried here
first, so it says whether the line is enough."""

from __future__ import annotations

from fresing_render.core import guide_search as GS

TOP = 3
NOT_FOUND = 99


def place(ids: list, want: list) -> int:
    return next((n for n, x in enumerate(ids, 1) if x in want), NOT_FOUND)


def guide_places(search, questions: list) -> list:
    """[(question, right anchors, place, results)] in the guide's own search."""
    out = []
    for q, want in questions:
        rows = search.find(q)
        out.append((q, want, place([r.id for r in rows], want), rows))
    return out


def fix_line(q: str, want: list) -> str:
    """The line for docs/SEARCH-WORDS.md: the whole question as typed (a comma or ``|`` would split it)."""
    typed = " ".join(q.replace(",", " ").replace("|", " ").split())
    return f"| {typed} | #{want[0]} |"


def with_line(entries: list, q: str, want: list) -> list:
    """The entries as they would be with ``fix_line`` in docs/SEARCH-WORDS.md."""
    target = next((e.get("alias") or e["id"] for e in entries if e["id"] == want[0]), want[0])
    typed = fix_line(q, want).split("|")[1].strip()
    return [dict(e, o=", ".join(x for x in (e.get("o", ""), typed) if x))
            if e["id"] == target and "alias" not in e else e for e in entries]


def advice(q: str, want: list, place_after: int) -> str:
    text = f"add to docs/SEARCH-WORDS.md:  {fix_line(q, want)}"
    if place_after <= TOP:
        return text + f"   (tried: place {place_after})"
    return (text + f"   (tried: NOT enough, place {'none' if place_after == NOT_FOUND else place_after} – a one-word "
            "question gets no extra points for its line; give the right section the word in its title or text, or "
            "change the wording of the section in front)")


def report(q: str, want: list, where: int, in_front: list, place_after: int) -> str:
    """``in_front``: [(name of what stands before the right answer)] in order."""
    at = "not found" if where == NOT_FOUND else f"at place {where}"
    return (f"\n  “{q}” – #{' or #'.join(want)} is {at}; in front of it: {', '.join(in_front) or 'nothing'}\n"
            f"    {advice(q, want, place_after)}")


def guide_failures(entries: list, questions: list) -> list:
    """A message for every question whose section is not in the guide's top 3."""
    search = GS.Search(entries)
    out = []
    for q, want, where, rows in guide_places(search, questions):
        if where <= TOP:
            continue
        front = [f"#{r.id} “{r.title[:40]}” ({r.score} points)" for r in rows[:min(where - 1, TOP)]]
        after = place([r.id for r in GS.Search(with_line(entries, q, want)).find(q)], want)
        out.append(report(q, want, where, front, after))
    return out


def overall(places: list) -> tuple:
    """(how good over all questions: the sum of 1/place, how many first places)."""
    return (round(sum(1 / p for p in places if p != NOT_FOUND), 6), sum(p == 1 for p in places))


def against_yardstick(questions: list, ours: list, theirs: list) -> tuple:
    """(failures, warnings) of our places against MiniSearch's for the same questions."""
    failures, warns = [], []
    for (q, want), o, m in zip(questions, ours, theirs):
        if o <= m:
            continue
        line = f"“{q}”: ours {o}, MiniSearch {m} (#{want[0]}; {fix_line(q, want)})"
        if o <= TOP:
            warns.append(line)
        else:
            failures.append("not in our top 3 and MiniSearch is better – " + line)
    mine, its = overall(ours), overall(theirs)
    if not (mine[0] > its[0] and mine[1] >= its[1]):
        failures.append(f"over all {len(questions)} questions ours is not better than MiniSearch: sum of 1/place "
                        f"{mine[0]} against {its[0]}, first places {mine[1]} against {its[1]}")
    return failures, warns
