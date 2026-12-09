# 0582 – Landing page: the "Free · open source (GPL-3.0)" item leaves the strip under the top; "· Free" leaves the download line

**Who:** worker · **Status:** open – can start · **Branch:** your own (`task/0582-site-strip-item` or the session's)
**Started by:** lead, 9 Dec 2026 (owner's wish, 15:34) · **Model:** Sonnet · effort Low
**Area:** `site/index.html` (the `<section class="spec">` list, ~l. 42–49; the `needs` line ~l. 34), `site/pages/install.html`
(its `needs` line ~l. 15), `site/style.css` only if three items look wrong, `tests/test_site.py`.
**Not:** the footer's licence paragraph on every page (`site/index.html` ~l. 93, `site/layout.html` ~l. 30,
`site/how-it-works/index.html` ~l. 109 – they stay, and `test_site.py` checks them), the install page's first sentence
("Free for Windows 10 and 11. No admin rights needed." – the owner was not asked about it), `LICENSE`, the app,
`site/media/media.json`, any other page.

## The owner's words (9 Dec 15:34)

With a screenshot of the start page's strip under the top (STEP IN · CYCLES · WINDOWS 10 / 11 · FREE open source
(GPL-3.0)): "* Free open source (GPL-3.0) ---- This text should be removed." Lead's box 15:4x: "· Free" at the end of the line under
the Download button → **remove it too**.

## The work

1. Remove the fourth `<li>` of the strip: `<li><b>Free</b> open source (<a href="{{repo_url}}/blob/main/LICENSE">GPL-3.0</a>)</li>`.
   The other three items stay as they are, same order and words.
2. Remove " · Free" at the end of the `needs` line under the Download button – on the start page **and** the same line on
   `site/pages/install.html`. Both then read "Windows 10 or 11 · NVIDIA graphics card recommended · No admin rights needed".
3. Look at the built page (`python3 tools/build_site.py`, then the start page headless at **1280 px and 390 px**, and at
   2560 px – the owner's screen): the three items spread across the row as the four did; on a phone they stack. Only if
   it looks off (a big gap, one item alone on a line at 1280 px), adjust `.spec-in` in `site/style.css` – say what and
   why in the report. Put the before / after pictures (1280 px) in the report folder `tasks/0582/`.
4. A test in `tests/test_site.py`: the built start page's strip (`class="spec"` section) has three items and no
   "open source" / "GPL-3.0" text in it; no built page's `needs` line ends with "Free"; the footer's licence line is
   still on every page (the existing check).
5. **Site-only push:** this is a `docs` run (CLAUDE.md section 5) – no app version, no release, no CHANGELOG line. Push to
   `main` after `tests/test_site.py` passes locally and the branch's run is green; then check that the **Landing page**
   run for your commit is green and that https://fresing-nl.github.io/CAD-render-animation/ shows three items (WebFetch
   or a headless look; GitHub Pages can lag a few minutes).

## Done when

- The live start page's strip shows STEP IN · CYCLES · WINDOWS 10 / 11 only; the line under the Download button (start
  page and install page) ends with "No admin rights needed"; the footer licence line unchanged.
- `tests/test_site.py` passes with the new test; docs run + Landing page run green.
- Report filled in (what changed, the pictures, the Landing page run id); row moved to Done.

## Report

**Done 9 Dec 2026, commit d4b5931 on main (fast-forward of the branch's green run 48329362496, mode docs/lane; main run = reuse, green).**
- Strip: fourth item removed; three items (STEP in · Cycles · Windows 10 / 11). "· Free" off the `needs` line on the start page and install page. Footer licence lines untouched.
- Looked at 1280 / 390 / 2560 px: the three items spread across the row, stack on 390 px. No change to `style.css`. Pictures: `tasks/0582/before-*.png`, `after-*.png`.
- Test `test_strip_has_three_items_and_no_licence_line` in `tests/test_site.py`; `test_site.py` 35 passed locally.
- Landing page run for d4b5931: 48330206246, success. **Not seen live:** this session's proxy blocks fresing-nl.github.io (403), so the published page was not fetched. Please look at the start page once.
- Runs: 1 branch run, green first time.
