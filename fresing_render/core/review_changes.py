"""Review > Changes (1040b). Fold the review folder, then compare with a single live read.
Counters belong to a record, not a run. A later write on an old card must keep that card's identity.
"""
from __future__ import annotations

import datetime
import json

from . import review_notes, review_store as store, review_things as things, review_try as tries
from .words import plural


def key(link, field=""):
    return (link["kind"], link.get("in", {}).get("id", ""), link.get("pid") or link.get("id", ""),
            "frame" if field in ("axis", "flip") else field)


def notes(lines):
    """Count a note that would lose a link once, including copies of the same returned page.
    Old pages without a stamp have only the author, words and anchor to go by. Ignore file offsets."""
    found = {}
    for d in lines:
        if d["e"] == "note":
            # Two film notes can have the same words and links at different frames.
            key = d.get("id")
            stamp = key if isinstance(key, str) and review_notes.NOTE_ID.fullmatch(key) else d.get("stamp")
            identity = stamp or json.dumps([d.get(k) for k in ("by", "text", "words", "anchor", "time", "links")],
                                           sort_keys=True)
            found.setdefault(str(identity), d)
    return list(found.values())


def records(lines):
    runs, items = {}, {}
    for d in lines:
        event, rid = d["e"], d["id"]
        if event == "run":
            runs[rid] = d
        elif event == "record":
            if rid in items or not things.is_link(d.get("thing")) or d.get("op") not in ("set", "make"):
                continue
            if d.get("state") not in store.STATES or not all(isinstance(d.get(k), str)
                    for k in ("field", "title", "run", "unit", "why")) or "before" not in d:
                continue
            r = {k: d[k] for k in ("id", "state", "field", "title", "thing", "run", "unit", "why", "op", "before")}
            r.update(when=d.get("t", ""), proposed=d.get("proposed"), written=d.get("proposed"),
                     sort=d.get("sort"), needs=d.get("needs"), checks=d.get("checks"), writer=d.get("w"))
            choices = d.get("candidates")
            if isinstance(choices, list) and len(choices) == 2 and all(
                    isinstance(c, dict) and isinstance(c.get("label"), str) and "value" in c for c in choices):
                r["candidates"] = choices
            items[rid] = r
        elif rid in items:
            r = items[rid]
            if event == "record.set" and d.get("state") in store.STATES:
                # A take-back from another session can change the state, never retarget the original.
                if d["state"] in ("applied", "changed"):
                    if d.get("w") != r["writer"] and r["state"] != "choose":
                        continue
                    if things.is_link(d.get("thing")):
                        previous = r["thing"]
                        if previous["kind"] != d["thing"]["kind"] or (
                                previous.get("id") and previous.get("id") != d["thing"].get("id")):
                            continue
                        r["thing"] = d["thing"]
                    for k in ("written", "before", "written_by", "also", "scope"):
                        if k in d:
                            r[k] = d[k]
                    r["when"] = d.get("t", r["when"])
                if d["state"] == "taken_back" and "restore" in d:
                    r["restore"] = d["restore"]
                r["state"] = d["state"]
            if event in ("record.set", "check") and isinstance(d.get("checks"), list):
                r["checks"] = d["checks"]
    out = []
    for r in items.values():
        run = runs.get(r["run"], {})
        lk = r["thing"]
        r.update(helper=str(run.get("helper", "")), ask=str(run.get("ask", "")) or "Your changes",
                 key=key(lk, r["field"]), name=lk.get("name", ""), kind=lk["kind"])
        r["checks"] = [c for c in r.get("checks") or [] if isinstance(c, dict)] if isinstance(r.get("checks"), list) else []
        r["needs"] = [i for i in r["needs"] if isinstance(i, str)] if isinstance(r.get("needs"), list) else []
        out.append(r)
    return sorted(out, key=lambda r: r["when"])


def compare(items):
    """Newest standing writer wins. Undo lives in the project, not the append-only review folder."""
    newer = {}
    for r in reversed(items):
        state, now = r["state"], r["now"]
        made = r["op"] == "make"
        if r.get("external"):
            status = r["external"]
        elif r.get("trying"):
            status = "being tried"
        elif state in ("proposed", "choose"):
            status = "waiting"
        elif state == "skipped":
            status = "skipped"
        elif r.get("derived"):
            status = "worked out by the app " + r["derived"]
        elif r.get("missing"):
            status = "taken back" if state == "taken_back" else "no longer in the project"
        elif r["key"] in newer:
            status = "taken back" if state == "taken_back" else "replaced by a later change"
            r["newer"] = newer[r["key"]]
        elif made or tries.same(now, r["written"]):
            status = "stands"
        elif state == "taken_back" or tries.same(now, r["before"]):
            status = "taken back"
        else:
            status = "chosen by you"
        if status in ("stands", "chosen by you", "being tried"):
            newer[r["key"]] = r["id"]
        r["status"] = status
    return items


def groups(items, by_thing=False):
    """Newest group first, original order inside it."""
    grouped = {}
    for r in reversed(items):
        k = r["key"][:3] if by_thing and r["key"][2] else (r["kind"], r["name"]) if by_thing else r["run"] or r["id"]
        grouped.setdefault(k, []).append(r)
    out = []
    for group in grouped.values():
        last = group[0]
        title = last["name"] if by_thing else last["ask"]
        if last["helper"].startswith("app:find"):
            title = "Find joints" if not by_thing else title
        noun = "joint" if all(r["kind"] == "joint" and r["op"] == "make" for r in group) else "change"
        out.append((title, plural(len(group), noun), group[::-1]))
    return out


def when(text):
    try:
        dt = datetime.datetime.fromisoformat(text).astimezone()
    except (ValueError, OverflowError, OSError):
        return "this session"
    days = (datetime.date.today() - dt.date()).days
    return {0: "today", 1: "yesterday"}.get(days, dt.strftime("%d %b %Y")) + dt.strftime(" %H:%M")
