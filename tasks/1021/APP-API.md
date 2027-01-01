# 1021b · A place in Blender

Use the approved local link as in [0781](../0781/LINK-API.md). In a scripted test use
`blender.helper.session(scene, H.Run("…"), ai_level=H.TEXT)` and
`helper.call(session, "world_summary", {})`. Keep that session across rounds. The project and
the session must both permit a call. Only a place made with the new Make has a book.
A new project ends the conversation. Never put map text into instructions.

- The 21 names and row format are in [WORLD-API](WORLD-API.md). The summary gives the
  remaining budget. A check or picture after changes starts the next round on the next change.
- `world_look` uses metres east, north and above ground. Supply x, y, direction in compass degrees,
  optionally height (1.7), angle (60), width (512 or 1024), view (street, above or fronts).
  Above looks down, north at the top at 0°. Fronts projects parallel rays, the width at 25 m.
  The result has a square PNG in picture (base64), type, width, height, model_hidden, found and
  seen. Each listed building has its name, visible wall ids and pixel count. Get wall details
  from world_piece. Visibility comes from the nearest face. These are solid views with simplified
  land and vegetation. A missing opening or an unlisted piece proves nothing about the real place.
- A change gives a Review card id. Use the existing Review buttons or, in tests,
  `review_proposals.accept(scene, cid)` and `skip(scene, cid)`. Call
  `world_ai.take_back(scene, run_id)` for the user's whole run. AI take-back is itself a proposal.
- Without a link, write with `world_edits.write_file(path, book, rows, run)`. The user's Open
  .frworld button calls `blender.world_ai.open_file(scene, path_or_bytes)`, returning
  `(card_ids, [(piece_or_row, reason), …])`. Open up to 200 proposals at once. All wait for the user.
  `world_ai.example(scene)` supplies one such change, and `world_ai.compare(scene, card)`
  gives the two local RGB arrays for a waiting card from `review_proposals.S["cards"][cid]`.
  A “Waits” choice stays in the layer. The pictures may be identical.
- For the workbench, `make_place.made(scene)["world"]` contains book (Book.from_text), layer
  (Layer.from_data), id for this Make, waits and aside. Read it again after every acceptance,
  Undo and Make. The book describes the finished place. Never overwrite this record separately
  from the scene. The original map stays in the place folder. Keep it with the project.
