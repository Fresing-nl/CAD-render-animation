# 0471 – Web set-up: a stalled download fails and retries instead of hanging; quicker from nothing

**Who:** worker · **Status:** open – can start · **Branch:** `task/0471-web-setup-no-hang`
**Started by:** lead, 2 Dec 2026 morning (owner 00:53, after new sessions sat 4–7 min in "Running setup script" and
the first 0469 session hung there 2.5 h) · **Model:** Sonnet · effort Medium
**Area:** `tools/web_setup.sh`, `tests/test_web_setup.py`, CLAUDE.md **section 4 only** ("Setting up a fresh chat
machine"), CHANGELOG (a line under the next heading, no version of its own).
**Not:** `tools/ci_groups.py` (`web_setup.sh` stays a full-run file), `tools/requirements-dev.txt` (no version
changes), `.github/workflows/`, the installer, any app code, CLAUDE.md outside section 4.

**Running beside it now (2 Dec morning):** 0470 (CI 60 slots) changes CLAUDE.md sections 2 and 5 – different lines,
no overlap. No other open branch changes `tools/web_setup.sh`, `tests/test_web_setup.py` or CLAUDE.md section 4.
**0459, 0449, 0409, 0445, 0448, 0435, 0424, 0469, 0470** wait for or hold the version claim – yours raises no
version, but you still claim (`--claim --no-version`) like everyone.

## Why

1 Dec 21:5x the environment "CAD-render-animation" was pointed at the moved repository. The stored set-up (CLAUDE.md 4:
kept ~7 days, only when the script ends within 5 minutes) was gone, so 5 sessions started at once each downloaded
~0.8 GB (Blender, `bpy`, the OpenCascade wheels) through the same proxy. They sat 4–7 min in "Running setup script";
the first 0469 session hung there for 2.5 h. `tools/web_setup.sh` has no time limits: `curl --retry 3` only retries a
failed connection, never a download that stalls; `pip` waits as long as its defaults allow; nothing caps a part.
The parts also run one after another (apt → venv → Blender → wheels ≈ 2.5 min from nothing), close to the 5-minute
storing limit, so one slow part means the set-up is not stored and the next session pays again.

## Do

1. **Downloads that stall fail and retry.** Every `curl` gets `--connect-timeout` (e.g. 15 s), `--speed-limit` +
   `--speed-time` (e.g. below 100 kB/s for 20 s = stalled) and a retry that also covers that stall (`--retry 3
   --retry-all-errors` or a small loop; resume with `-C -` where it is safe – the sha256 check stays the judge). Pick
   the numbers from your measurements; say them in the report. Put the download in one small function (`fetch url
   file`) so the test below can call it.
2. **pip never waits forever:** `--timeout` (e.g. 30 s) and `--retries` (e.g. 5) on `pip install` and `pip download`,
   `--progress-bar off`. `apt-get` gets `-o Acquire::http::Timeout=20 -o Acquire::Retries=3`.
3. **Each part has an outer limit** (`timeout` from coreutils, e.g. 4–6 min per part): a hang becomes `[FAIL] <part>
   (… s) – timed out` with its log's last lines, never a session stuck for hours. The exit code stays as today (1 when
   a part failed). A partly unpacked Blender or half-made venv must not look "already there" next time (unpack into a
   temporary folder, move into place at the end; a venv counts only when its pinned check passes – as today).
4. **In parallel:** start the Blender download + check + unpack in the background at the start (it needs neither apt
   nor the venv), run apt → venv → wheels beside it (wheels need the venv's pip; or use `python3 -m pip download` if
   that lets them run beside the venv – measure), `wait`, then print the part lines **in a fixed order**, one per part
   as today, and "ready in N s". Aim: from nothing ~1.5 min instead of ~2.5, well under the 5-minute storing limit.
   The "everything is there" path stays ~0 s.
5. **Tests** (`tests/test_web_setup.py`, Linux with bash only – skip elsewhere): the existing version checks stay;
   add (a) every `curl` call in the script carries the connect / speed limits and a retry, every `pip` call
   `--timeout` + `--retries`, every part runs under a time limit; (b) **a real stall:** a local Python HTTP server
   (127.0.0.1, a free port) that sends a few kB and then stops sending – the script's `fetch` (sourced without running
   the whole script: guard the main part with `if [[ "${BASH_SOURCE[0]}" == "$0" ]]`) fails within its limits instead
   of hanging. Let the limits be shortened by environment variables only for the test (e.g. `FR_SETUP_STALL_S=2`) so
   the test takes < 30 s; (c) a server that stalls once and then serves the whole file → `fetch` succeeds (the retry
   works).
6. **Measure on your web machine** (move `~/venv`, `~/blender-5.2.3`, `~/linux-wheels` aside and put them back after):
   from nothing before / after, 2 tries each; the "already there" path; the stall test's time. A table in the report.
7. **CLAUDE.md section 4:** the new time from nothing; the limits in one line; and **"When the stored set-up is gone
   (the environment was changed, ~7 days passed, or `tools/web_setup.sh` changed on `main`), start one session first
   and let it reach \"ready\" before starting more – several sessions at once all download ~0.8 GB. More than 15 min
   in \"Running setup script\" = stuck: stop that session and start a new one."** Keep
   `tests/test_web_setup.py`'s CLAUDE.md check passing.

## Done when

- [ ] Points 1–7 done, or a report line saying why not
- [ ] `~/venv/bin/python -m pytest tests/test_web_setup.py -q` green locally; `bash tools/web_setup.sh` run twice
      (from nothing, then "already there") on your machine, output in the report
- [ ] **One `[full run]`** green (`web_setup.sh` is a full-run file); claim with `--claim --no-version`; merged;
      CHANGELOG line; report filled in

**Owner's check (after the merge):** the stored set-up is made again from the new script, so **start ONE new session
in the environment "CAD-render-animation" first** and wait until it has passed "Running setup script" (about 1.5–2
min); then start the others.

## Report (filled in by the chat that did the task)
