# Task 0800: why it was queued with `--as-merged` (belongs to the report in `tasks/0800-ground-edges.md`)

The queue's check named five rows of `tests/data/compat/fields.json` (`fr_hidden`, `fr_id`, `fr_tz0`, `fr_waterline_z`,
`fr_ws_key`) whose list of files differs from both sides of the branch's merge of `main`. Nothing is lost: every row of both
sides is there, with its kind. The list was recorded again from the merged code (`tools/compat_fields.py --record`), which
found files that `main`'s list did not have yet (`review_proposals.py`, `bodies.py`, `web3d_size.py`; `weather_look.py` is
this task's). Recorded once more before queueing: no difference.
