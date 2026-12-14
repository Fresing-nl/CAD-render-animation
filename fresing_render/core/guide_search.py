"""The user guide's own search (task 0537a): the rules, the index and the search – plain Python, no Blender.

ONE source of truth: the guide's page runs the same rules in its own JavaScript (``tools/guide_search.js``, inlined by
``tools/build_guide.py``; ``tests/test_guide_search.py`` proves both give the same results), and the search inside the
app (task 0537c) calls this module as it is:

    entries = read_page_index(open(".../guide/user_guide.html", encoding="utf-8").read())
    for r in Search(entries).find("turntabel"):
        r.id, r.path, r.title, r.line, r.img, r.typo, r.close

**An entry** = one anchor of the guide (a ##, ### or #### heading, or a paragraph's bold lead words): ``id`` (the anchor), ``l`` (2, 3, 4 =
the heading's level, 5 = an anchor on a paragraph), ``t`` (title), ``p`` (where: chapter › section), ``k`` (the titles of the functions whose guide anchor it is,
``core/functions.py``), ``o`` (the words people type for it, ``docs/SEARCH-WORDS.md``), ``x`` (its own text, up to the next
anchor), ``img`` (its first picture's file, "" = none).

**Words:** accents dropped, A–Z lower case, a ``-`` between two letters or digits joins them (g-code = gcode), split at
everything else, the short stop list left out, a plural ``s`` / ``ies`` taken off (hoses = hose, assemblies = assembly).

**The search:** every typed word must match (AND). A typed word matches an entry's word in one of these tiers, best
first: the same word · the start of a word (3+ letters typed) · (own list: the same words through ``o``) · a typo (5+
letters, one letter wrong / missing / extra, or two letters swapped). The points of a typed word = its best field weight x
tier points (title 4 > function names 3 > own words 2 > text 1; same 10, start 7, typo 5), plus how often it is in the text
(capped at ``TEXT_CAP``); an entry whose title words are all typed gets ``WHOLE_TITLE`` more. Typos count **only when the
tiers above give fewer than ``TYPO_GATE`` entries**; those entries then come after the others, marked ``typo`` with the
words they were close to (``close``). Nothing for all the words: the entries with the most of them, marked ``partial``.
Same points: the order of the guide. All points are whole numbers, so Python and JavaScript sort exactly alike.
"""

from __future__ import annotations

import functools
import html
import json
import re
import unicodedata
from dataclasses import dataclass, field

STOP = frozenset("a an the of to in on my i how do does is are where what can it and or with for "
                 # task 0710: the everyday fillers of a sentence ("put our logo on the machine")
                 "put our we us me you your make get did go want should there this that at by from be so into "
                 "each other will would could let".split())

FIELDS = ("t", "k", "o", "x")              # title, function names, own words, text
WEIGHT = {"t": 4, "k": 3, "o": 2, "x": 1}
SAME, START, TYPO = 10, 7, 5             # tier points
START_MIN, TYPO_MIN = 3, 5               # letters typed before a word start / a typo counts
TEXT_CAP = 8                             # at most this many points for how often a word is in the text
LEVEL = {2: 30, 3: 15, 4: 5, 5: 0}       # a chapter, a section, a sub-section, a paragraph
COVER = 30                               # all of the title's words typed; a share of it for a share of them
TYPO_GATE = 3                            # typos only when the tiers above give fewer entries than this
LIMIT = 12                               # results shown
MIN_LETTERS = 2                          # task 0710: fewer letters typed than this → no rows ("e", "é", "x")
COMMON = 3                               # task 0710: a word in more than 1/COMMON of the entries need not be found
PHRASE = 100                             # task 0710: an own words' phrase (2+ words) typed whole puts its section first

_MARKS = re.compile(r"[̀-ͯ]")
_JOIN = re.compile(r"([a-z0-9])-(?=[a-z0-9])")
_WORD = re.compile(r"[a-z0-9]+")


def norm(text: str) -> str:
    """Accents off, A–Z lower case, a hyphen between letters / digits taken out (the page does exactly this)."""
    text = _MARKS.sub("", unicodedata.normalize("NFD", text))
    text = "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in text)
    return _JOIN.sub(r"\1", text)


_VOWEL = re.compile(r"[aeiouy]")


def stem(w: str) -> str:
    """hoses → hose, assemblies → assembly; ``ss`` stays (press, process). Task 0710: an ``-ing`` / ``-ed`` ending goes
    too (flying → fly, hitting → hit, moved → mov – a start of "move"), when at least 3 letters with a vowel are left
    (string, thing, used stay) and not after ``ee`` (speed, feed); a doubled last letter is single again (hitt → hit),
    except l, s, z (filled → fill)."""
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    for end in ("ing", "ed"):
        if w.endswith(end) and not w.endswith("e" + end):
            base = w[:-len(end)]
            if len(base) >= 3 and _VOWEL.search(base):
                if len(base) >= 4 and base[-1] == base[-2] and base[-1] not in "aeiouylsz":
                    base = base[:-1]
                return base
    return w


def words(text: str) -> list:
    """The words of a text as the search compares them (stop words left out)."""
    return [stem(w) for w in _WORD.findall(norm(text)) if w not in STOP]


def bare(w: str) -> str:
    """A word without its last ``e`` (move → mov), the form ``stem`` leaves of moving / moved; 4+ letters, not ``ee``."""
    return w[:-1] if len(w) >= 4 and w.endswith("e") and not w.endswith("ee") else w


def phrase(text: str) -> str:
    """A text's words as typed, every word kept (no stop list, no stem): how a line of the own words is matched whole."""
    return " ".join(_WORD.findall(norm(text)))


def near(a: str, b: str) -> bool:
    """One letter wrong, missing or extra, or two letters next to each other swapped."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        return len(d) == 1 or (len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]])
    s, lg = (a, b) if len(a) < len(b) else (b, a)
    i = 0
    while i < len(s) and s[i] == lg[i]:
        i += 1
    return s[i:] == lg[i + 1:]


# ---------------------------------------------------------------------------------------------- the own words list

def read_own_words(md_text: str) -> list:
    """``docs/SEARCH-WORDS.md``: the table rows ``| people type | it means |`` → [(typed words, meanings)].
    A meaning is a word or words that stand in a section's title or function names, or ``#anchor`` = that section."""
    rows = []
    for line in md_text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else []
        if len(cells) < 2 or not cells[0] or set(cells[0]) <= set("-: ") or cells[0].lower() == "people type":
            continue
        typed = [t.strip() for t in cells[0].split(",") if t.strip()]
        means = [m.strip() for m in cells[1].split(",") if m.strip()]
        rows.append((typed, means))
    return rows


def attach_own_words(entries: list, rows: list) -> list:
    """Fill each entry's ``o``: the typed words of every row whose meaning fits it. A word meaning fits an entry whose
    title or function names hold all its words; ``#anchor`` fits that entry. Returns the rows' meanings that fit
    nothing (the test shows them)."""
    named = [set(words(e.get("t", "") + " " + e.get("k", ""))) for e in entries]
    by_id = {e["id"]: i for i, e in enumerate(entries) if "alias" not in e}
    by_id.update({e["id"]: by_id[e["alias"]] for e in entries if e.get("alias") in by_id})
    own = [[] for _ in entries]
    unused = []
    for typed, means in rows:
        for m in means:
            if m.startswith("#"):
                hit = [by_id[m[1:]]] if m[1:] in by_id else []
            else:
                need = set(words(m))
                hit = [i for i, n in enumerate(named) if need and need <= n]
            if not hit:
                unused.append(m)
            for i in hit:
                for t in typed:
                    if t not in own[i]:
                        own[i].append(t)
    for e, o in zip(entries, own):
        if "alias" not in e:
            e["o"] = ", ".join(o)
    return unused


# ----------------------------------------------------------------------------------------------- the guide's page

_ANCHOR = re.compile(r'<a id="([^"]+)"></a>')
_HEADING = re.compile(r'\s*(?:</p>\s*)?<h([234])[^>]*>(.*?)</h\1>', re.S)
_INLINE = re.compile(r"</?(?:a|b|strong|i|em|code|kbd|span|mark|sup|sub|small|u|s)\b[^>]*>", re.I)
_IMG = re.compile(r"""<img\b(?:[^>"']|"[^"]*"|'[^']*')*>""")
_LEAD = re.compile(r"\s*(?:</p>\s*)?(?:<(?:p|li|ul|ol|div|blockquote)\b[^>]*>\s*)*(?:-\s+)?<(strong|b)>(.*?)</\1>", re.S)
SPOT = 5                                 # an anchor on a paragraph (its bold lead words are its title)


def plain(fragment: str) -> str:
    """Text of an HTML fragment: inline tags taken out without a space (no "Render ." before a full stop), others are a
    space, pictures go."""
    t = _IMG.sub(" ", fragment)
    t = _INLINE.sub("", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s+", " ", html.unescape(t)).strip()
    return re.sub(r" ([.,;:!?)])", r"\1", t).replace("( ", "(")


def _spot_title(frag: str) -> str:
    """A paragraph anchor's title: its bold lead words ("**Hail.** …"), else – bold words that a sentence goes on from, or none –
    the start of its first sentence."""
    frag = _IMG.sub("", frag)
    m = _LEAD.match(frag)
    if m and not re.match(r"\s*[a-z]", frag[m.end():]):
        t = plain(m.group(2)).rstrip(":.").strip()
        if t:
            return t
    t = plain(frag)
    t = re.split(r"(?<=[.:!?]) ", t, maxsplit=1)[0].rstrip(":.").strip()
    t = t[2:] if t.startswith("- ") else t
    return t if len(t) <= 70 else t[:67].rsplit(" ", 1)[0] + " …"


def sections(body: str, function_names: dict | None = None) -> list:
    """Every anchor of the built page body (pictures still as files: ``src="img/x.png"``) as an entry: a heading's
    (``l`` 2, 3, 4; its text runs to the next heading) or a paragraph's (``l`` 5, title = its bold lead words; its text
    runs to the next anchor). An anchor
    with nothing before the next one is only an ``alias`` of that one (found as that one)."""
    names = function_names or {}
    marks = list(_ANCHOR.finditer(body))
    raw = []
    heads = [n for n, m in enumerate(marks) if _HEADING.match(body, m.end())] + [len(marks)]
    for n, m in enumerate(marks):
        end = marks[n + 1].start() if n + 1 < len(marks) else len(body)
        frag = body[m.end():end]
        h = _HEADING.match(frag)
        if h:                                    # a heading's text runs on over its paragraph anchors
            nxt = next(k for k in heads if k > n)
            frag = body[m.end():marks[nxt].start() if nxt < len(marks) else len(body)]
            raw.append([m.group(1), int(h.group(1)), plain(h.group(2)), frag[h.end():]])
        else:
            raw.append([m.group(1), SPOT, "", frag])
    alias = {}
    for n in range(len(raw) - 2, -1, -1):          # stacked anchors: the first one is the next one's section
        if raw[n][1] == SPOT and not raw[n][3].strip():
            alias[raw[n][0]] = alias.get(raw[n + 1][0], raw[n + 1][0])
    out, chapter, h3, h4 = [], "", "", ""
    for anchor, level, title, frag in raw:
        if anchor in alias:
            out.append({"id": anchor, "alias": alias[anchor]})     # in the index, never a row of its own
            continue
        if level == SPOT and not title:
            title = _spot_title(frag)
        if level == 2:
            chapter, h3, h4 = title, "", ""
        elif level == 3:
            h3, h4 = title, ""
        elif level == 4:
            h4 = title
        parents = {2: [], 3: [chapter], 4: [chapter, h3], SPOT: [chapter, h3, h4]}[level]
        pic = re.search(r'<img\b[^>]*?\bsrc="([^"]+)"', frag)
        img = pic.group(1) if pic and not pic.group(1).startswith("data:") else ""
        out.append({"id": anchor, "l": level, "t": title, "p": " › ".join(x for x in parents if x),
                    "k": " · ".join(names.get(anchor, [])), "o": "", "x": plain(frag), "img": img})
    return out


def function_names(functions) -> dict:
    """{guide anchor: [titles of the functions it explains]} – titles only, never ids (no internal names shown)."""
    out = {}
    for f in functions:
        if f.guide:
            for name in (f.title, f.short):
                if name and name not in out.setdefault(f.guide, []):
                    out[f.guide].append(name)
    return out


INDEX_ID = "fr-index"


def page_index_block(entries: list) -> str:
    data = json.dumps(entries, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/json" id="{INDEX_ID}">{data}</script>'


def read_page_index(page: str) -> list:
    """The entries the built guide carries (for the app's search, task 0537c)."""
    m = re.search(rf'<script type="application/json" id="{INDEX_ID}">(.*?)</script>', page, re.S)
    return json.loads(m.group(1).replace("<\\/", "</")) if m else []


# ---------------------------------------------------------------------------------------------------- the search

@dataclass
class Result:
    id: str
    title: str
    path: str
    line: str                      # one line of the section's text round the first typed word
    img: str                       # its first picture ("" = none)
    score: int
    typo: bool = False             # found only with a typo of a typed word
    partial: bool = False          # does not hold every typed word
    close: list = field(default_factory=list)      # typo: the words it was close to
    marked: list = field(default_factory=list)     # the entry's words that matched (to mark in the line)


def name(title: str) -> str:
    """A title's name: what stands before its first ": " or " – " ("Clash check: parts that …" → "Clash check")."""
    return re.split(r": | – ", title, maxsplit=1)[0]


def cover(title_words: list, typed: list) -> int:
    """``COVER`` points for a title whose words were all typed, a share of them for a share."""
    if not title_words:
        return 0
    hit = sum(1 for w in title_words if any(w == t or w == bare(t) or (len(t) >= START_MIN and w.startswith(t))
                                            for t in typed))
    return COVER * hit // len(title_words)


def rarity(found: int, size: int) -> int:
    """A typed word that few entries hold counts more: x3 in at most 1/12 of them, x2 in at most 1/4."""
    return 3 if found * 12 <= size else 2 if found * 4 <= size else 1


class Search:
    """The entries made searchable once (a word list per field and one map of every word)."""

    def __init__(self, entries: list):
        self.entries = entries
        self.post = {}                           # word -> {entry number: [t, k, o, x] counts}
        self.title_words = []
        for i, e in enumerate(entries):
            if "alias" in e:
                self.title_words.append(([], []))
                continue
            for f_n, f in enumerate(FIELDS):
                for w in words(e.get(f, "")):
                    self.post.setdefault(w, {}).setdefault(i, [0, 0, 0, 0])[f_n] += 1
            self.title_words.append((sorted(set(words(e["t"]))), sorted(set(words(name(e["t"]))))))
        self.vocab = sorted(self.post)
        self.size = sum(1 for e in entries if "alias" not in e)
        self.phrases = {}                        # an own words' line, every word kept → its entries
        for i, e in enumerate(entries):
            for t in ("" if "alias" in e else e.get("o", "")).split(","):
                k = phrase(t)
                if " " in k:                     # one word is found by the tiers already
                    self.phrases.setdefault(k, set()).add(i)

    def _matches(self, q: str, typos: bool) -> dict:
        """{entry: (points, matched words, typo words)} for one typed word."""
        got = {}
        cands = [(q, SAME)] if q in self.post else []
        if bare(q) != q and bare(q) in self.post:         # move = mov(ing / ed), task 0710
            cands.append((bare(q), SAME))
        if len(q) >= START_MIN:
            cands += [(w, START) for w in self.vocab if w != q and w.startswith(q)]
        if typos and len(q) >= TYPO_MIN:
            cands += [(w, TYPO) for w in self.vocab if len(w) >= TYPO_MIN and near(q, w)]
        for w, tier in cands:
            for i, c in self.post[w].items():
                g = got.setdefault(i, [0, 0, [], []])          # best points, text count, words, typo words
                g[0] = max(g[0], max(WEIGHT[f] * tier for n, f in enumerate(FIELDS) if c[n]))
                if tier != TYPO:
                    g[1] += c[3]
                g[2].append(w)
                if tier == TYPO:
                    g[3].append(w)
        rare = rarity(len(got), self.size)
        return {i: (rare * (best + min(text, TEXT_CAP)), ws, ty) for i, (best, text, ws, ty) in got.items()}

    def _score(self, qs: list, typos: bool, need=None, typed: str = "") -> list:
        """[(score, entry, words matched, typo words, needed typed words matched)] of every entry with at least one
        word; ``typed`` = the whole text typed (its own words' line, ``PHRASE``)."""
        need = qs if need is None else need
        whole = self.phrases.get(phrase(typed), ())
        per = [self._matches(q, typos) for q in qs]
        found = {}
        for qn, m in enumerate(per):
            for i, (pts, ws, ty) in m.items():
                s = found.setdefault(i, [0, [], [], 0, []])
                s[0] += pts
                s[1] += ws
                s[2] += [w for w in ty if w not in s[2]]
                s[3] += 1 if qs[qn] in need else 0
                s[4].append(qs[qn])
        out = []
        for i, (pts, ws, ty, n, typed) in found.items():
            pts += max(cover(tw, typed) for tw in self.title_words[i])
            pts += LEVEL[self.entries[i]["l"]] + (PHRASE if i in whole else 0)
            out.append((pts, i, ws, ty, n))
        return out

    def find(self, text: str, limit: int = LIMIT) -> list:
        qs = []
        for q in words(text):
            if q not in qs:
                qs.append(q)
        if not qs or len("".join(_WORD.findall(norm(text)))) < MIN_LETTERS:
            return []
        need = [q for q in qs if len(self._matches(q, False)) * COMMON <= self.size] or qs

        def order(rows):
            return sorted(rows, key=lambda r: (-r[0], r[1]))

        exact = order([r for r in self._score(qs, False, need, text) if r[4] == len(need)])
        rows = [(r, False, False) for r in exact]
        if len(exact) < TYPO_GATE:
            seen = {r[1] for r in exact}
            more = order([r for r in self._score(qs, True, need, text) if r[4] == len(need) and r[1] not in seen])
            rows += [(r, True, False) for r in more]
        if not rows:
            part = sorted(self._score(qs, True, need, text), key=lambda r: (-r[4], -r[0], r[1]))
            rows = [(r, bool(r[3]), True) for r in part]
        return [self._result(r, typo, partial) for r, typo, partial in rows[:limit]]

    def _result(self, r, typo: bool, partial: bool) -> Result:
        pts, i, ws, ty, _n = r
        e = self.entries[i]
        marked = sorted(set(ws))
        return Result(id=e["id"], title=e["t"], path=e["p"], line=snippet(e["x"], marked), img=e.get("img", ""),
                      score=pts, typo=typo, partial=partial, close=sorted(ty) if typo else [], marked=marked)


def find(entries: list, text: str, limit: int = LIMIT) -> list:
    return Search(entries).find(text, limit)


_RAW = re.compile(r"[A-Za-z0-9À-ɏ]+(?:-[A-Za-z0-9À-ɏ]+)*")


@functools.lru_cache(maxsize=65536)
def _token_words(token: str) -> tuple:
    """``words`` of one word of a text, kept (task 0537c: the app searches while you type; a line costs the same
    words again and again – 45 ms a search before)."""
    return tuple(words(token))
BEFORE, LENGTH = 60, 170


def snippet(text: str, marked) -> str:
    """One line of the text round the first word that matched (``…`` where it was cut)."""
    marked = set(marked)
    at = 0
    for m in _RAW.finditer(text):
        if any(w in marked for w in _token_words(m.group(0))):
            at = m.start()
            break
    a = max(0, at - BEFORE)
    if a:
        sp = text.find(" ", a)                 # start at a whole word
        a = sp + 1 if 0 <= sp < at else a
    end = a + LENGTH
    if end < len(text):
        sp = text.rfind(" ", a, end)
        end = sp if sp > at else end
    return ("… " if a else "") + text[a:end] + (" …" if end < len(text) else "")
