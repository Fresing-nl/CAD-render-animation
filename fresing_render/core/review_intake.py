"""Checked page data. Never copy a writer, command, path, status or link from a file."""
import datetime
import hashlib
import json
import os
import re
import tempfile
from collections import Counter
from pathlib import Path

from . import review_notes as N
from . import review_store as S

LIMIT = 2_000_000
HEX = re.compile("[0-9a-f]{64}")
FIELDS = {"text", "by", "stamp", "t0", "t1"}


def digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise S.Refused("A field is repeated in the notes file")
    return result


def _check(row, page):
    if not isinstance(row, dict):
        raise S.Refused("Expected a note")
    allowed = FIELDS | {"when", "part", "arrow"} if page else FIELDS
    if row.keys() - allowed:
        raise S.Refused("Only words, times, a part name and an arrow can come from the page")
    basic = {k: row[k] for k in FIELDS if k in row}
    basic.setdefault("stamp", "")
    N.loads(json.dumps([basic]).encode())
    if not basic["by"] or len(basic["by"]) > 200:
        raise S.Refused("Check the writer’s name")
    # Numbers with a different spelling must still match in unstamped files.
    for field in ("t0", "t1"):
        basic[field] = float(basic[field]) or 0.0
    if not page:
        return basic
    if basic["stamp"] and not HEX.fullmatch(basic["stamp"]):
        raise S.Refused("The note’s stamp is incomplete")
    when = row.get("when")
    if not isinstance(when, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z", when):
        raise S.Refused("Check the date on the note")
    try:
        datetime.datetime.fromisoformat(when)
    except ValueError as exc:
        raise S.Refused("Check the date on the note") from exc
    basic["when"] = when
    if "part" in row:
        if not N._words(row["part"], 200):
            raise S.Refused("Check the part name")
        basic["part"] = row["part"]
    if "arrow" in row:
        a = row["arrow"]
        if not isinstance(a, list) or len(a) != 4 or not all(N._seconds(v) and v <= 1 for v in a):
            raise S.Refused("The arrow must be inside the picture")
        basic["arrow"] = a
    return basic


def read(data):
    if len(data) > LIMIT:
        raise S.Refused("The notes file is larger than 2 MB")
    try:
        doc = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique)
    except (ValueError, RecursionError) as exc:
        raise S.Refused("Cannot read the notes file. Ask for a complete copy.") from exc
    page = isinstance(doc, dict)
    film, rows = "", doc
    if page:
        if (set(doc) != {"version", "film", "notes"} or type(doc["version"]) is not int or doc["version"] != 1
                or not isinstance(doc["film"], str) or not HEX.fullmatch(doc["film"])):
            raise S.Refused("Unknown film notes format")
        film, rows = doc["film"], doc["notes"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 500:
        raise S.Refused("Choose a file with 1 to 500 notes")
    seen, checked, refused = Counter(), [], Counter()
    for raw in rows:
        try:
            row = _check(raw, page)
        except S.Refused as exc:
            refused[str(exc)] += 1
            continue
        stamp = row["stamp"]
        content = digest([film, row])
        identity = stamp or content
        # Repeated ids *within* a single file are separate notes. A later save
        # of that list gets the same occurrence numbers, even after reformatting.
        ordinal = seen[identity]
        seen[identity] += 1
        session = stamp[:32] if page and stamp else identity
        writer = "x-" + digest([session, row["by"], film])[:16]
        key = digest([identity, ordinal])
        checked.append((key, dict(row, w=writer, id=f"n-{writer}-{key[:12]}", checksum=content)))
    if not checked:
        raise S.Refused(next(iter(refused)))
    return film, checked, refused


def directory(store):
    path = Path(store.folder) / "in"
    if S._is_link(store.folder) or S._is_link(path) or (path.exists() and not path.is_dir()):
        raise S.Refused("Cannot take in notes. The folder ‘in’ is not a normal folder.")
    path.mkdir(exist_ok=True)
    return path


def put(folder, key, row, make):
    """One immutable receipt per note. The same file can arrive at two desks at once."""
    path = folder / (key + S.NOTES_SUFFIX)

    def existing():
        if S._is_link(path) or not path.is_file():
            raise S.Refused("The place for this note is not a normal file")
        lines = S.read_lines(str(path), S.NOTES_ONLY, row["w"])
        if len(lines) == 1 and lines[0].get("checksum") == row["checksum"]:
            return "already here"
        return "changed or incomplete, original kept"

    if os.path.lexists(path):
        return existing()
    body = make(row)
    line = dict(body, e="note", v=S.FORMAT, n=1, source="colleague", w=row["w"], by=row["by"],
                id=row["id"], text=row["text"], checksum=row["checksum"], t=row.get("when", S.now()))
    if not N._valid(line):
        raise S.Refused("Cannot place this note. Save the project and try again.")
    payload = (json.dumps(line, ensure_ascii=False, allow_nan=False) + "\n").encode()
    if len(payload) > S.MAX_LINE:
        raise S.Refused("Too many links on this note")
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        name = tmp.name
    try:
        with open(name, "wb") as handle:
            handle.write(payload)
        S._place_new(name, str(path))
        status = existing()
        return "taken in" if status == "already here" else status
    finally:
        os.unlink(name)


def replies(notes, key):
    selected = next((n for n in notes if n["id"] == key and n["w"].startswith("x-")), None)
    if not selected:
        raise S.Refused("Open a note from a file first")
    rows = []
    for n in notes:
        if n["w"] != selected["w"]:
            continue
        state = n["state"]
        answer = {"later": "Kept for later", "closed": "Fixed", "look again": "Fixed, look again",
                  "ignored": "Not done"}.get(state, "Not done yet")
        if n["reason"]:
            answer += " — " + n["reason"]
        row = dict(text=n["text"], t0=n["at"]["t0"], answer=answer)
        if n.get("arrow"):
            row["arrow"] = n["arrow"]
        rows.append(row)
    return json.dumps(dict(film=selected.get("page_film", ""), answers=rows), ensure_ascii=False).encode()
