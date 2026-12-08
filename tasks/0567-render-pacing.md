# 0567 – The graphics-card limiter for the app's renders: load, temperature, quiet hours, what happens at the end

**Who:** worker · **Status:** waits – after **0551a** has merged (the queue's files); the Settings section only after
**0481a** has merged (build the rest first) · **Branch:** your own (`task/0567-render-pacing` or the session's)
**Started by:** lead, 7 Dec 2026 19:4x (owner 7 Dec 18:5x; box: all four parts of the site render kit's limiter;
**19:3x: "the quiet time is pretty important, that way I can render over night"**; "yes, push") · **Model:** Opus ·
effort High
**Area:** new `fresing_render/core/render_pace.py` (the rules – no Blender, pytest), the queue's frame loop
(`blender/queue.py` `run_job` ~l. 1747 and the still / animation renders it calls, `queue_runner.py` – after 0551a), the
question before a render (`blender/estimate.py` `before` – one row), a per-job value in the queue (a new key in the
job's dict, never a project field), the queue panel's job row (`ui_motion.py` `FRESING_UL_queue` / `FRESING_PT_queue` –
after 0551a), a Settings section (after 0481a; drawn by a function in your own module, one call in `ui_settings.py`),
`site/render_kit/kit_run.py` (uses the same rules), tests, the guide, the function list, the PC check.
**Not:** Blender's own render settings (samples, tiles), the card's clocks or fans (read-only: `nvidia-smi` queries
only, never a setting, no admin rights), the Time test (0559 / 0566 – their two frames run at full speed, say so).

## What the owner wants

The site render kit (task 0144) already has a limiter he likes. **The app's own renders get the same four parts:**
1. **Load %** (40–100): after each frame the card rests, so it works about that share of the time (after a frame of t
   s it waits t × (100 / load − 1) s).
2. **Max temperature** (70–85 °C, or off): above it the render waits until the card is 3 °C cooler (`nvidia-smi`,
   read every ~10 s; no NVIDIA card or no `nvidia-smi` = the guard is off, said once in words, never an error).
3. **Quiet hours** (e.g. 22:00–07:00) with **their own load and max temperature** – **the part he cares about most: he
   wants to render over night** with the card quieter and cooler, and full speed during the day if he chooses. The
   limits switch by themselves at the hours' start and end, also in the middle of a film. Hours that cross midnight
   work.
4. **When the queue is done:** nothing / sleep / shut down.

Where it is chosen: **a standard in Settings** (per user, kept over a restart), **a choice row at each render's
start** (the question before a picture / film / queue start: "Graphics card: My standard · Full speed · …"), and **a
value per queue item** (a job keeps what it was given; the queue row shows it in short, e.g. "70 % · 80 °C · quiet").

## Facts (lead, 7 Dec 19:4x – check, don't trust)

- `site/render_kit/kit_run.py`: `DEFAULT_STANDARD` (load, max_temp, quiet_on, quiet_start / end, quiet_load,
  quiet_max_temp, when_done), `clean`, `in_quiet`, `limits_at`, `wall_seconds` (the expected time with the pauses),
  `read_gpu` / `parse_gpu`, `Pacer` (clock, sleep and gpu injected – tested in `tests/test_kit_window.py`); the standard
  file is `%LOCALAPPDATA%\Fresing Render\site_kit.json` (`standard_path`). `kit_window.ps1` has the same time loop.
- The queue renders in a background Blender started by `queue._launch` (`queue_runner.py`), which may start later
  (0515's delayed start: "Waits for the start at 22:00", the app closes) – **the night queue is exactly where quiet hours
  matter.** `queue.run_job` ~l. 1747 renders frame by frame (`frame_set`, `render.render(write_still=True)` ~l. 1855);
  the films' encoding is CPU work (no pause).
- Settings live in `<config>/fresing_settings.json` (`blender/settings_store.py`, `core/settings_file.py`) – or keep
  this in one small own file (CLAUDE.md lesson: 0545's strip width, 0557's text size). A background queue Blender reads
  no settings file unless told: **the job carries its own limits** (the runner never needs the Settings).

## The work

1. **One set of rules** in `core/render_pace.py`: move (not copy) `clean`, `in_quiet`, `limits_at`, `wall_seconds`,
   `parse_gpu` and the `Pacer` there; `kit_run.py` imports it if the kit can (it runs with the app installed – check
   how it finds the package) or a test keeps the two identical – say which and why. `tests/test_kit_window.py` still
   passes; new `tests/test_render_pace.py`: quiet hours across midnight, a film that crosses 22:00 and 07:00, load
   40 / 100, temperature waits (fake clock and fake `nvidia-smi`), no card.
2. **The queue paces each job** with the limits it carries: the pause after every rendered frame, the temperature
   wait before the next one, quiet hours by the PC's clock; the job's status line says when it rests and why ("resting
   – quiet hours, 60 %" / "waiting for the card to cool: 83 °C"), so the queue panel and its progress show it. Stop
   works during a rest at once. Stills and the Picture render: the temperature guard before the start; a single frame
   gets no pause after it.
3. **When the queue is done:** sleep or shut down only after **the whole queue** (not after one job), only when no
   other Fresing job runs, with a **cancellable warning** first (Windows' own `shutdown /s /t 120 /c "…"` notice, which
   `shutdown /a` and the app's Cancel undo; sleep after the same 2 min wait) and never a forced close (`/f`) – an app
   with unsaved work keeps Windows from shutting down. Linux / the tests: nothing happens, a log line says what would.
4. **Where it is chosen:** the Settings section "Graphics card while rendering" (load, max °C, quiet hours with their
   own load / °C, when the queue is done – all with tooltips; the standard **Full speed, no quiet hours, nothing**, so
   nothing changes until he sets it); the row in the question before a render; the job's value in the queue row (and
   a way to change a waiting job's value). A job made before this version renders at full speed.
5. **The expected time counts the pauses:** every estimate that says how long a render / the queue takes uses
   `wall_seconds` with the job's limits and its start time (a night queue starting at 22:00 counts the quiet hours).
6. Every visible change: tooltips, the guide (a section "Rendering over night: a quieter graphics card", anchor
   `render-pace`), the function list (`render.pace` since=), the tour stop (the Settings section), **PC check
   `render.pace`** (a fake `nvidia-smi` and a fake clock: a 3-frame job at 50 % rests ~as long as it renders, quiet
   hours switch the limits, the temperature wait ends at 3 °C cooler – the only way to test it without a card). Nothing
   stored in projects (CLAUDE.md 6).

## Tests

pytest above + the queue's pacing with a fake renderer (frames of known length) – the job's wall time against
`wall_seconds`; a real-app check of the Settings section and the question's row (after 0481a). Lane runs; **one
`[full run]`** green; version claim; merged; released.

## Done when

- [ ] one set of rules in `core/render_pace.py`, the kit uses it (or a test keeps them equal), its tests pass
- [ ] the queue rests, waits for the card's temperature and follows quiet hours, frame by frame, with words in its status
- [ ] sleep / shut down after the whole queue with a cancellable 2-minute warning
- [ ] the standard in Settings, the row before a render, the value per queue job; old jobs run at full speed
- [ ] every time estimate counts the pauses
- [ ] guide, tooltips, function list, tour stop, PC check `render.pace`
- [ ] report with an **"Owner's check"** (≤ 5 steps on his RTX 3090: set quiet hours 22:00–07:00 at 60 % / 75 °C; queue
      a short film for 22:00 with "Shut down when done"; next morning: the queue's log shows the rests, the PC is off)
- [ ] TASKS.md: this row done

**Running beside it (lead 7 Dec 19:4x – check `git branch -r` and `tasks/MERGING.md` first):**
- **0551a** (`claude/trusting-johnson-f2mnq8`) is in `queue.py`, `core/queue_store.py`, `queue_runner.py`,
  `ops_queue_pc.py`, `ui_motion.py`'s queue panel – this task starts after it has merged.
- **0481a** (side-panel look, running) and the Settings chain behind it – your Settings call after 0481a has merged.
- `estimate.py` / `core/estimate.py`: 0559 (running) adds the Time test's helpers, 0566 waits for it – add your own
  functions, whoever merges later merges `main`.
- `site/render_kit/`: no running branch.
