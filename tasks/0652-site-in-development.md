# 0652 – Website and README: "in development", no download button, no "free"

**Who:** worker · **Status:** done (11 Dec 2026) · **Branch:** `task/0652-site-in-development`
**Started by:** lead, 11 Dec 2026 00:4x (owner 00:34: a stranger starred the repository; 00:36: "update the github page
that it is work in progress, and remove the part saying it's free – we are planning to licence certain parts"; picks
00:4x: **remove the download button**, **facts only** for the licence) · **Model:** Sonnet · effort Medium
**Area:** `site/` (every page and the shared layout), `tools/build_site.py` and `tests/test_site.py` where they expect
the download, `README.md`. Not app code, not `docs/`, no version.

## Goal

Anyone who finds the public page (https://fresing-nl.github.io/CAD-render-animation/) or the repository sees at once
that Fresing Render is **in development and not released yet**, finds **no download button**, and reads **nothing that
says it is free**. The licence of the code is still named as a plain fact.

## Background

- The owner plans to charge companies (free for private use, schools, non-profits) and to put Fresing's assets under
  their own licence; whether the code stays GPL is still being studied (privately). **None of this goes on the page** –
  only the line in point 3 below. No prices, no "free for private use", no study content.
- The code **is** GPL-3.0-or-later today (`LICENSE`). Never write that it is not, and do not touch `LICENSE`, source
  file headers, `fresing_render/licenses/`, the installer's licence text or `THIRD-PARTY-NOTICES.md` – those are legal
  texts. "Blender, the free and open-source 3D software" (`site/pages/what.html`) is about Blender: keep it.
- Places found by the lead (search again yourself, `grep -rni "free" site README.md`, skip "free area" etc. in the
  page code and `site/media/`): `site/index.html` meta description ("Free for Windows"), the facts strip
  ("Free · open source (GPL-3.0)"), the footer in `site/layout.html`, `site/index.html`, `site/how-it-works/index.html`
  ("free software under the GNU General Public License…"), `site/pages/install.html` ("Free for Windows 10 and 11"),
  `README.md` line 7 ("Free and open source") and the licence section (~line 86, "free software").
- Download buttons: `site/index.html` (hero), `site/how-it-works/index.html`, `site/pages/install.html`, the
  "Download and install" card on the home page, README "Website and download". `tools/build_site.py` fills
  `{{download_url}}`; `tests/test_site.py::test_page_has_version_date_and_download` expects it.
- The owner's own updates do **not** use the page: the in-app update and the installers come from GitHub Releases
  (check with `grep -rn "github.io" fresing_render installer tools` that nothing in the app reads the page; if
  something does, keep that working and say so in the report).

## What to do

1. **A banner on every page**, at the top, plain and calm (the site's own colours, no red): **"In development – not
   released yet."** with a short second line **"Licensing and pricing will be announced at release."** Put it in the
   shared layout so every page gets it; check the home page and "How it works" carry it too if they do not use the
   layout.
2. **No download anywhere on the site:** remove the hero button, the "How it works" button and the install page's
   button; the home page's "Download and install" card goes. The install page itself: either removed from the site
   (with its link) or reduced to the banner's message – pick the smaller change and say which. Remove the version /
   date / size line under the old button unless it still reads well on its own ("Current development version 0.2.NN"
   is fine, without a link). Keep `download_url()` in `build_site.py` if anything else uses it; otherwise remove it
   and its template value.
3. **No "free" about Fresing Render:** meta description → e.g. "Fresing Render turns large STEP assemblies – machines,
   CNC mills, offshore equipment – into photo-real pictures and videos. In development, made by Fresing."; facts
   strip → drop "Free", keep "Source code: GPL-3.0-or-later" (linked to `LICENSE` as now); footer → "The source code
   is published under the GNU General Public License, version 3 or later (GPL-3.0-or-later). Licensing and pricing
   will be announced at release." (licence name linked as now, "Source code on GitHub" link kept).
4. **README.md:** top paragraph: drop "Free and open source", add one line "**In development – not released yet.**
   Licensing and pricing will be announced at release."; "Website and download" → "Website"; licence section: "The
   source code is published under **GPL-3.0-or-later**, © 2026 Fresing – see `LICENSE`." and keep the no-warranty
   text as it is.
5. **Tests:** change `tests/test_site.py` to check the new facts: the banner on every built page, no
   `releases/download` link and no "Download for Windows" on any built page, no "Free for" / "free software" /
   "Free ·" in the built pages (Blender's line allowed), the licence link still there. Run `tests/test_site.py` and the
   site build locally.
6. **Look at it:** build the site and take one picture of the home page at 1440 px and one at 390 px (phone), cropped
   to the top half; check the banner does not cover the menu or the hero.
7. Merge path: a site + README change runs the docs / site checks; no version, so `--claim --no-version`
   (CLAUDE.md section 2). After merging, check that the Pages workflow published and the live page shows the banner.

## Done when

- [ ] Banner on every page of the built site; no download button or link to a release asset anywhere on the site
- [ ] No "free" about Fresing Render on the site or in README; GPL-3.0-or-later still named and linked
- [ ] `tests/test_site.py` updated and passing; site build 0 problems; GitHub run green
- [ ] Two pictures (1440 px, 390 px) checked
- [ ] Live page checked after Pages published
- [ ] Report below filled in

## Not in this task

The app itself (`fresing_render/`, the in-app About / guide texts, `COMPANY-USE.md`), `docs/`, `LICENSE` and every
legal text, the installer, GitHub Releases (they stay as they are – the owner's updates come from there), the
repository's GitHub "About" box (it says only "CAD render/animation app"), any wording about prices or the licence
study.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, Sonnet, 11 Dec 2026

**What changed:** A banner ("In development – not released yet." + "Licensing and pricing will be announced at release.")
sits under the top bar of the home page, "How it works" and every sub-page (`BANNER` in `tools/build_site.py`, `{{banner}}`
in the three templates, `.banner` in `style.css`). All download buttons are gone (hero, How it works) and the install page
is removed from the site with its menu link and home-page card (smaller change than reducing it); the home page says
"Current development version 0.2.NN" without a link. `download_url()` removed (nothing else used it). Meta description and
footer reworded as the brief says; the strip already had no "Free" (task 0582). README: "Free and open source" out, the
in-development line in, "Website", licence section reworded. Nothing in the app reads the page (only the installer's
HelpLink and a URL constant); GitHub Releases are untouched.

**Tested and measured** (2-core web machine): `tests/test_site.py` 35 passed (new test: banner, no release link / "Download
for Windows", no "Free for / free software / Free ·", licence link); site build 0 problems; pictures of the home page at
1440 px and 390 px looked at – banner under the menu, hero not covered. GitHub run 48674949162 (docs mode) green. 1 run.

**Open points / follow-up tasks:** (1) The user guide page (built from `docs/USER-GUIDE.md`, out of scope) still says
"free software under the GPL" – the lead should brief a docs task. (2) The full-screen 3D viewer pages (`model/<id>/`)
have no banner (they are players, not site pages). (3) The in-app About / `docs/COMPANY-USE.md` also say "free
software" (not in this task).

**Merge path note:** my `--claim --no-version` took over 0600's lapsed claim, but task 0585d3 also held one (0.2.452) that
`ci_status.py` could not read ("0585d3" is not a number; fixed by task 0654). On the owner's word I waited until `main`
had 0.2.452, merged `main` once (docs-mode run 48682201476 green), `--check` OK, fast-forwarded `main` to f31e894,
`--unclaim`. The Pages workflow for f31e894 succeeded; **I could not look at the live page** (this session's proxy refuses
fresing-nl.github.io) – the lead or owner should open it once and confirm the banner and no download button.
