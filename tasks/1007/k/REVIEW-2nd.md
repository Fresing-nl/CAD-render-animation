# 1007k – The sea, all of it together

Second AI · 30 Dec 2026 · first reading, combined scene checks to follow.

## Do they merge?

Yes for the app. In a detached copy of main `224de922d`, take 0838d round 2 `0c3dd821c`, 0862e `1aa7a35e9`, 0890f round 2 `869d90880`, then 0864a `4a8c4a3db`. The last is already an ancestor of 0890f. No hand edit to a line of app code. Two list clashes to settle.

- `TASKS.md:878` on main. Merge 0838d. The branch still says “open – can start”, main says “round 2 built (30 Dec), waits for his look”. Keep main's 0838d row.
- `tests/data/tour_dump_0585d3.json:4934` onwards in the attempted 0890f merge. The list with the harbour stop and the list with the ship and water's edge stops both number the later stops. Keep all the stops and regenerate in their combined order (the train's settle step). For example `ship_float_on` must survive before `vessel_work`. Choosing either whole list loses coverage.
