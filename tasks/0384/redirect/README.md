# The redirect page on the owner's user site (task 0385)

`smholte/smholte.github.io` (the owner's personal GitHub Pages site, not moved – it belongs to his personal account,
not the organization) carries `CAD-render-animation/index.html` and the root `404.html` from this folder (step 9 of
the transfer-day list, `tasks/0384-github-org-move.md`). They forward anyone who still has an old
`smholte.github.io/<project>/…` link to the same page under `https://fresing-nl.github.io/<project>/…`.

## How long it stays

**At least 12 months from the move (1 Dec 2026), until Fresing Render has a custom domain** (`render.fresing.nl` –
owner + lead decide, 0384's open points). Search engines and old bookmarks take a while to catch up, and a few
places outside this repository may still link the old address (the lead post to the other leads, task 0384 step 12,
asked them to update their own pins, but a page the owner does not control – a forum post, a saved bookmark – will
not). Keep it until:
- a custom domain is live (then the redirect can point there instead, or the whole thing can be dropped once the
  old links have had a few months under the new address too), or
- 12 months have passed with no sign that anyone still hits the old address (`smholte.github.io`'s own visit count,
  if the owner looks at it, says this – nothing in this repository can check it).

Nothing here deletes the redirect by itself; it is the owner's user site, so only he can take `index.html` /
`404.html` down (or the lead reminds him when the time above has passed).

## What it forwards

`404.html`'s `MOVED` list is `["CAD-render-animation", "toolbox-format"]` – the two project sites that had a page under
`smholte.github.io/<name>/` **and** moved to the organization. `index.html` forwards only
`CAD-render-animation/…` itself (the `404.html` entry for it is for paths the project's own repository's Pages job,
now at `fresing-nl.github.io/CAD-render-animation/`, does not serve some other way – it normally will not be hit).

**House Planner** (`smholte.github.io/house-planner/`) is not in `MOVED` and must not be added: its repository
(`smholte/house-planner`) was not moved (CLAUDE.md: "House Planner stays on `smholte`"), so its Pages site still
answers directly under the owner's user site. Adding it to `MOVED` would send a working address into a loop
(`smholte.github.io/house-planner/404.html` would redirect to itself, since `smholte.github.io` is both the
redirecting site and the one that already serves that page).

**Fresing Viewer** (`Fresing-nl/Fresing-viewer`) does **not** need an entry yet: like the other repositories moved
in task 0384, it has no published GitHub Pages site today (`tests/test_site.py`'s `smholte.github.io/viewer/` is only
a sample URL a test uses to check the tool-switcher code, never a real link on the landing page – task 0385 changed
that fixture to `fresing-nl.github.io/viewer/`, the organization's address, so it no longer suggests an old one).
If Fresing Viewer gets a Pages site later under the owner's user site (`smholte.github.io/<name>/`) before moving to
the organization, add that name to `MOVED` then; if it is set up straight on `Fresing-nl` (or on `fresing.nl`), no
redirect is ever needed for it.

## If the owner wants to change something on `smholte.github.io`

No change is needed for this task. If a repository that still serves its own page from `smholte.github.io/<name>/`
(only House Planner today) later moves to the organization too, add that `<name>` to the `MOVED` array in
`404.html` (and, if its old address needs a non-404 redirect, e.g. its landing page itself, a copy of `index.html`
with `NEW` pointed at the new address, same as `CAD-render-animation/index.html`).
