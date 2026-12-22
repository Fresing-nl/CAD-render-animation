"""A STEP file made smaller without changing what is in it (task 0807b).

OpenCascade writes every point, direction and vector once per use and every number with 17 digits. Here equal ones are
written once, numbers are rounded far below OpenCascade's own tolerance (a point to 1e-9 mm, a direction to 1e-14)
and the entities are numbered again: the same solids, faces, names and colours in about two thirds of the bytes. Plain
text work on what OpenCascade writes (one entity after the other, ``#12 = NAME(…);``, long ones over several lines); a file that looks
different is left as it is."""

from __future__ import annotations

import re

# entities that are nothing but their numbers and references: two that read the same are the same (not the placements,
# AXIS2_PLACEMENT_3D: an assembly tells its components apart by them)
SHARED = ("CARTESIAN_POINT", "DIRECTION", "VECTOR", "LINE")
_ENTITY = re.compile(r"#(\d+)\s*=\s*(.*)", re.S)
_REF = re.compile(r"#(\d+)")
_REAL = re.compile(r"-?\d+\.\d*(?:E[-+]?\d+)?")
_TEXT = re.compile(r"'(?:[^']|'')*'")


def number(text: str, digits: int) -> str:
    """A real number as STEP wants it (a point in it), rounded to ``digits`` decimals, as short as it goes."""
    v = round(float(text), digits)
    if v == 0.0:
        return "0."
    s = repr(v)
    if "e" in s:
        m, e = s.split("e")
        return f"{m if '.' in m else m + '.'}E{int(e)}"
    return s[:-1] if s.endswith(".0") else s


def _split(data: str) -> list:
    """The entities' texts (a ";" inside a name does not end one)."""
    out, at, quoted = [], 0, False
    for m in re.finditer(r"['; ]", data):
        ch = m.group()
        if ch == "'":
            quoted = not quoted
        elif ch == ";" and not quoted:
            out.append(data[at:m.start()].strip())
            at = m.end()
    if data[at:].strip():
        raise ValueError("text after the last entity")
    return [e for e in out if e]


def compact(text: str) -> str:
    """The same file, shorter. ValueError when it does not look like OpenCascade's."""
    a = text.index("DATA;") + len("DATA;")
    b = text.rindex("ENDSEC;")
    rows, order = {}, []
    for e in _split(text[a:b]):
        m = _ENTITY.fullmatch(e)
        if m is None:
            raise ValueError(f"not an entity: {e[:60]}")
        body = m.group(2)
        k = body.find("(")
        name = body[:k].strip()
        if name in SHARED:
            body = "".join(body.split())                            # (they hold no names, only empty texts)
            digits = 14 if name == "DIRECTION" else 9
            body = _REAL.sub(lambda q: number(q.group(), digits), body)
        else:
            parts, at = [], 0                                       # line breaks away, names untouched
            for q in _TEXT.finditer(body):
                parts += ["".join(body[at:q.start()].split()), q.group().replace("\n", "")]
                at = q.end()
            body = "".join(parts) + "".join(body[at:].split())
        n = int(m.group(1))
        rows[n] = (name, body)
        order.append(n)
    # equal ones become one: round after round, as a line is equal only once its point and its vector are
    same: dict = {}

    def final(n):
        while n in same:
            n = same[n]
        return n
    while True:
        seen, hit = {}, 0
        for n in order:
            if n in same:
                continue
            name, body = rows[n]
            if name not in SHARED:
                continue
            body = _REF.sub(lambda q: f"#{final(int(q.group(1)))}", body)
            rows[n] = (name, body)
            first = seen.setdefault(body, n)
            if first != n:
                same[n] = first
                hit += 1
        if not hit:
            break
    left = [n for n in order if n not in same]
    new = {n: i + 1 for i, n in enumerate(left)}

    def renumber(body):
        parts, at = [], 0
        for q in _TEXT.finditer(body):
            parts += [_REF.sub(lambda r: f"#{new[final(int(r.group(1)))]}", body[at:q.start()]), q.group()]
            at = q.end()
        return "".join(parts) + _REF.sub(lambda r: f"#{new[final(int(r.group(1)))]}", body[at:])
    lines = [f"#{new[n]}={renumber(rows[n][1])};" for n in left]
    return text[:a] + "\n" + "\n".join(lines) + "\n" + text[b:]


def compact_file(path: str) -> None:
    """``compact`` on a file, in place; a file it cannot read stays as it was."""
    with open(path, encoding="latin-1", newline="") as fh:
        text = fh.read()
    try:
        short = compact(text)
    except (ValueError, KeyError):
        return
    with open(path, "w", encoding="latin-1", newline="") as fh:
        fh.write(short)
