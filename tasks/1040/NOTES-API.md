# Film notes for the next Review tasks (1040a)

Use the active Blender scene. Everything stays on this PC. Client view has no access to notes.
The calls below take place on the main thread, outside drawing.

* `blender.review_notes.add(scene, text, *, end=None, part=None, source="me", ...)` returns a new note id.
  Start at the current frame. The optional end is an absolute frame. Source can also be
  `colleague`, `app:<rule>` (RV6) or `ai:<model>` (RV8). The writer is always taken from 0776.
* `blender.review_notes.read(scene)` returns this scene's notes. Each has id, text, scene, source,
  w (writer id), by (display name), t (UTC), at (original seconds and the two ends), links
  (0776 links), decisions, state, what, who and reason. A picture is addressed only by the local note id.
* `blender.review_notes.change(scene, note_id, action, *, who="", reason="", index=0)` takes
  fix (who = me, ai, a colleague's name or empty), later, ignore, start, fixed, close, reopen,
  keep or drop (index in links). A proposed fix in RV8 is a **separate** 0780 run with
  `helper="note:" + note_id`. The Changes list shows the proposal first. Since 1041e, Accept
  records the fix and its change IDs after the card succeeds. Do not send a second fixed answer.
  A fix that no longer stands stops counting until the user restores it. No words on a note become commands.
* RV5 can exchange plain text through `core.review_notes.dumps(notes)` and
  `loads(data)` (bytes of UTF-8 JSON, 2 MB, 500 notes). Only text, author, stamp and seconds cross
  that boundary. The reader returns checked rows. No project change, path, picture, link, status,
  command or permission comes from a file. Page intake, deduplication and the page itself belong to RV5.
* Persistence uses 0776's `review_things.store` and its append-only note, links, answer and state
  events. The first note line owns its words. Only the writer or project owner can set aside or
  close a note. Other requests stay visible. A name match alone never authorizes a write.
