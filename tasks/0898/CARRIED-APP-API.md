# Carried material in the app – what the next tasks read and write (task 0898b)

The numbers: `MATERIAL-API.md` (0898a). The engine is the live ground's (`tasks/0861/APP-API.md`): one timer, one film, one undo.

## Choices (saved) – `scene.fresing.carried`
`parts` (rows: `part`, `uid`, `what`, `kind`, `full` %, `digs`, `gate`, `opens`, `turns`), `level`, `show`. The steps Fill and Empty keep
`carry_uid`, `carry_kind`, `carry_much`, `carry_way`. Nothing that is worked out is saved.

## For 0898d (vehicles at work) and the makers of vehicles
- A vehicle says what it carries with 0898a's text on the mesh (`core/carried_marks.MARK`): kind, inside, lids, drum. It is read before anything is
  guessed. A lid names the part that opens it (`by`): that part's own joint does it, else the step Empty.
- In code: `ops_carried.add(scene, part, kind=, full=, what=, gate=)` → the row (an undo step is the caller's); `ops_carried.look(scene,
  ops_carried.choices(scene, part))` → what was found, nothing taken. `row.digs = True` ticks the part in Live ground too.
- The pattern to copy: `carried_example.set_up_test(scene)`; `result(scene)`, `wrong(got)` = the checks of its film.
- `carried.state(scene)` → `{"in": {name: m3 loose}, "containers", "air", "heaps" (firm m3), "lost" (0), …}` at the picture shown.
- `soil.prepare(scene)` works the whole film out (background, tests); in the window the timer does.

## Rules it keeps
- An inside is found as the model was drawn (`carried._drawn`), "up" = the machine as it stands (`_upright`), so no joint, slope or ship changes it.
- A drum's joint turns it round its own middle, else it is refused in words.
- One picture of a film is the same however one gets there, also when Start is moved. The same film twice: the same to the bit.
- What lies in a part stays when the floor is moved or the live ground goes on; the heaps begin anew then. Another material or Full fills it again.
- New look: `carried_look.LOOKS`, raise its `VERSION`. New node tree of the sheets: raise `carried_draw.VERSION`.

## Not there yet
- Dust (0861c), jets and running water (0898c, 0862c). Concrete that falls on the live ground becomes that ground's soil (0898a).
- A chute without 0898a's text is not a kind of its own: mark it. A grab of two moving shells on a user's model is untried.
