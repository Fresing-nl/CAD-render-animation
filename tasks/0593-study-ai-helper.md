# 0593 – Study: an AI helper inside the app (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** `task/0593-study-ai-helper`
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: "start lots of jobs and further research"; Claude in the app – ask in plain words, it sets things up) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0593-study-ai-helper.md`, `tasks/0593/`, `tasks/0593_page/` and this
task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim, no app code on `main`.
**Not:** building it into the app; copying code from any project into this repository; anything of the owner's or a
customer's models (invented test models only, CLAUDE.md section 6).
**Running beside it:** studies 0590–0593 and app tasks – no shared files.

## Goal

A user types or says what they want – "make a 10-second clip of the gripper opening, camera from the front, show the axis values" – and the app does it with its own functions, step by step, showing each step for the user to accept. Also: answers "how do I …" from the user guide, and explains a red PC-check line.

## Do

1. What the app has to offer an AI: the function list (`core/functions.py`, one entry per visible function with its
   button / setting), operators with tooltips, the guide and its search (`core/guide_search.py`), lessons' steps
   (`blender/lessons/`: `do` = the button's own call, `done` = a check). How these become **tools** for a model (names,
   arguments, what each returns), and which must never be offered (delete, save over, network, anything in the Client
   view's lock).
2. Ways compared: Claude API with tool use (current models and prices – read the Anthropic documentation, dated);
   where the key lives (the user's own key, a company key, never in the repository); offline / local models (what a
   24-core PC with an RTX 3090 could run, quality honestly); privacy in plain words (what leaves the PC: part names, a
   screenshot? – `docs/COMPANY-USE.md` rules; a company may forbid it: one switch off).
3. Safety in the app: every step shown and undoable (one undo step per accepted step), a step never runs a file or a
   script from the answer, the Client view refuses it.
4. **Prototype** (branch only, no key in any file; if no API key is available in the session, a recorded or stubbed
   model answer stands in, said plainly): 10 owner-style requests on the test crane / gantry, the tool list from
   `functions.py`, what the model would call, what the scene looks like after; success / wrong / refused per request,
   tokens and cost per request (from the documented prices).
- **Report:** In short (for the owner, plain words, no code), what exists in the app today, the ways compared on one
  table (quality, speed, cost in worker tasks, licences checked at their source, Windows, what can only be tested on the
  owner's PC), the prototype with numbers and pictures (2560 px + a 100 % crop where it is about looks), proposed
  tasks (file sets, model · effort, order, lanes, cut into pieces that can run side by side – study 0585), **Choices
  for the owner** (≤ 5, a ★ on the recommended answer each) as a pick page `tasks/0593_page/index.html` (one offline
  file, like 0589's), and "For the lead" (shared files, what touches `props.py` / `animation.py` / `joints.py`).

## Done when

- [x] the report and the pick page as above; prototype numbers measured (machine and model named)
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

Done 10 Dec 2026 by a worker in Claude Code on the web (4-core Linux machine, no graphics card). Pick page:
`tasks/0593_page/index.html` (one offline file). Prototype, numbers and pictures: `tasks/0593/` (`proto/` = the
scripts, `results/` = what they wrote, `img/` = the pictures).

### In short (for the owner)

- **It can be done, and the app is ready for it.** The function list (316 functions, each with its place, button
  and guide section), the guide's own search and the lessons' "do it for me" calls are what a helper needs. A
  helper does not press buttons: it gets about 20 **plain tools** ("add a joint on this pin", "a step: this joint to
  30° in 5 s", "put it in the render queue") that call the same code the buttons call.
- **Prototype: 10 requests on the test crane and gantry, 10 right** – with the app's real functions in Blender,
  every step checked on the project afterwards. 6 changed the project as asked, 3 were answers only (a guide question,
  a red PC-check line, "email it to Jan"), and the Client view refused the 10th, as it should.
- **But no AI answered.** The session had no API key, so the "model's" calls were written out by hand beforehand (a
  stand-in, said plainly). It proves the tools and the safety, not how well a real model picks them. The first build
  task measures that with a key (task A0 below).
- **The pictures caught two faults the numbers missed.** The boom went up, but the trolley stayed hanging in the air
  and the cylinder's rod came off its pin; and the trolley ran 1.5 m *towards* the pin instead of out to the tip. Now
  every test move answers "left behind: trolley, cylinder rod" and "distance to the pin 3.4 → 4.9 m", and a check view
  of the end pose is drawn. A real helper needs both – and the user still looks before accepting.
- **Cost:** about 3–7 US cents a request on Claude Opus 5.5, half that on Sonnet 5.5, a tenth of a cent on Haiku 5.5
  (estimates from the documented prices; all ten together 46 / 23 / 1.2 cents). A heavy day of 50 requests on Sonnet:
  about €1.
- **What leaves the PC:** only text – what the user typed, part / joint / camera names and sizes the helper looks up,
  and guide text. Never the STEP file, the shapes, a render or a file path. Anthropic does not train on it without
  permission and keeps no conversation by default for these models (its page, read 10 Dec 2026). One switch turns the
  helper off; a company can switch it off for everyone with its set-up file.
- **A model on your own PC** (the RTX 3090) is possible but weaker at planning ten tool calls in a row, slower (about a
  minute a request is expected, not measured), and it takes 18 GB of the card's 24 GB that Cycles wants for renders.
  Best as a later option, after A0 shows the gap.

### What exists in the app today (numbers from `proto/inventory.py`, `results/operators.json`)

| What | Count | Use for a helper |
| --- | --- | --- |
| Function list `core/functions.py` | 316 functions: 249 with a button, 67 with a setting; all 316 with a guide anchor; 51 with a lesson step | the **read** tools: "which function does X, where is it" (`find_function`, `go_there`) |
| `fresing.*` operators | 778: 336 with an undo step, 51 modal (click in the view / waiting jobs); 197 different buttons in the function list | the **step** tools call some of them; a rough sort by name: 507 could be a tool, 208 never, 34 only change the panel, 29 need a click in the view |
| User guide + its search (`core/guide_search.py`, task 0537a) | 309 sections in the built index | `guide_answer`: the top 3 sections' text, the same ranking as the guide page and Fresing > Search… |
| Search window (`blender/search_window.py`, task 0537c) | functions + guide + lesson steps in one index, Go there / Show me | **the helper's home**: an "Ask" box beside the search |
| Lessons (`blender/lessons/`) | 107 steps in 5 lessons, each with `do` (the button's own call with plain values) and `done` (a check on the scene) | the pattern for step tools (`do`) and for checking a step worked (`done`) |
| PC check (`pccheck/checks.py`) | 302 lines, each with title and "what" | `explain_pc_check_line` + the function entries that name the line |
| Client view lock (`blender/lock.py` `ALLOWED`) | the operators a client may use | the helper answers and points there, never changes |

**Why not offer the 778 buttons as tools:** a button acts on "the selected row" (the selected joint, the selected
animation) and its values are set afterwards in the panel – the crane lesson's step sets two list indexes, presses
"Add step", then writes the angle. A model would have to replay clicks. The lessons already show the better way: one
call with plain values. So the helper gets a **curated tool layer** (here 20 tools, `proto/tools.py`):

- read (6): `model_summary`, `find_parts`, `find_function`, `guide_answer`, `explain_pc_check_line`, `go_there`
- steps (14): `add_joint`, `set_joint` (a test move: how far, which way, what was left behind), `add_cylinder`,
  `light_look`, `surroundings`, `add_camera`, `save_scene`, `new_animation`, `add_joint_step`, `captions`,
  `build_animation`, `add_label`, `hide_parts`, `queue_render` (puts a job in the queue, never starts it)
- tool list sizes: system text 1,090 characters, tools 8,719 (≈ 3,600 tokens with the API's own part); in the Client
  view only the 6 read tools (2,383 characters) are sent at all.

**Never offered** (and refused by the app if asked): delete or remove anything (the "delete these bolts" request
became Hide, said so), save, save over or export a file, anything on the network (send, email, upload, update,
download), open files or folders, run a script, settings / keys / workspaces / the Client view's lock itself, start the
render queue, import or update the model, the PC check, tour and demo. The rough sort's "never" list has false
positives (`fresing.email_clip` renders a short clip and sends nothing): the build task picks the tools by hand from
the function list, never by name.

### Ways compared

| | **Claude API** (Anthropic, tool use) | **Local model** on the PC (Ollama / llama.cpp) |
| --- | --- | --- |
| Models (10 Dec 2026) | Opus 5.5 $4 in / $20 out per million tokens; Sonnet 5.5 $2 / $10; Haiku 5.5 $0.10 / $0.50 (≤ 100K prompt). Cache read 0.05 x (Haiku 0.1 x). Source: platform.claude.com/docs/en/about-claude/pricing, read 10 Dec 2026 | Qwen 27B dense (Q4, ~18 GB, ~39 tokens/s on a 3090), Qwen 35B-A3B (MoE, ~107–136 tokens/s), gpt-oss-20b (~13 GB, clean tool calls), Mistral Small 24B – speeds from public guides (Nov 2026), **not measured** |
| Quality for this job | strong at multi-step tool use; strict tool schemas guarantee valid arguments; **to measure in A0** | weaker at 10–15 calls in a row and at "check, then correct" (guides' own words); 32K tokens of context risks running out of the card's memory. Expected clearly worse; not measured |
| Speed (expected) | a few seconds a turn, 3–5 turns a request: ~10–30 s; not measured (no key) | ~1 min a request (24K tokens read + 1,700 written at ~39 tokens/s); and it shares the card with Cycles |
| Cost per request | Opus 3–7.5 ct, Sonnet 1–4 ct, Haiku ~0.1–0.2 ct (estimate, `results/cost.json`) | electricity; 18 GB of the 3090's 24 GB while it runs |
| Licences (checked at the source, 10 Dec 2026) | Python library `anthropic`: Apache-2.0 (github.com/anthropics/anthropic-sdk-python), fits the app's GPL-3.0; its dependencies to check in A4 | llama.cpp MIT, Ollama MIT, gpt-oss Apache-2.0 (github.com/openai/gpt-oss); Qwen's code Apache-2.0, **its weights' licence not checked** (huggingface.co is blocked in this session) |
| Key / install | a key: the user's own, or the company's. Never in the project, the repository or a log | an extra program (Ollama, ~1 GB + the model 13–18 GB); no key |
| Privacy | text leaves the PC (below) | nothing leaves the PC |
| Windows | plain HTTPS from Blender's Python (the app already talks to GitHub) + the Windows password store for the key (ctypes: Windows-only code, independent review) | Ollama runs as its own Windows program; the app talks to it on `localhost` |
| Only the owner's PC can test | the key in the Windows password store; a company proxy / firewall | everything (needs the RTX 3090) |

Not suitable: **Managed Agents** (Anthropic runs the loop in its own sandbox – the app's tools must run inside the
user's Blender, and its sessions are kept until deleted, not covered by zero data retention).

**Where the key lives (proposal):** the user's own key in **Windows' password store** (Credential Manager, per Windows
user; the same place browsers keep passwords), typed once in Fresing Settings > Helper. A company key: IT puts it in
the same store with a script (one line per PC); the set-up file (`.frsetup`, task 0272) may only switch the helper off
or pin the model – **never hold a key** (it lies on a share). Never in the project, `fresing_settings.json`, the
repository, a log or a crash report.

**Privacy in plain words.** Sent to Anthropic when the user asks something: the typed request; names of parts,
joints, cameras, scenes and animations, and sizes / distances in mm – only what the helper looks up; guide and PC-check
text. **Not sent:** the STEP file, any shape or mesh, a render, a screenshot, a file path, the user's name. Anthropic's
page (read 10 Dec 2026): data is "never used for model training without your express permission"; conversation
content "is not retained by default" except for its Fable / Mythos models (30 days) – so the helper uses Opus / Sonnet
/ Haiku only; content flagged by its safety systems may be kept up to 2 years; strict tool schemas are cached up to 24 h
(so part names go only in messages, never in a tool's list of choices); zero data retention on request for a company.
`docs/COMPANY-USE.md`'s network table gets one row (api.anthropic.com, when, what) in the build task.

### Safety in the app (designed and partly proved)

- **Every step is a card** the user accepts: what it will do in plain words ("Rotate joint 'Boom' on the boom's pin –
  plus lifts it"). Accept runs it as one operator call with its own undo step (Ctrl+Z takes back exactly that step).
  The helper window is a normal window, not a modal that passes keys on – so task 0565's undo crash cannot happen. A
  step that fails stops the plan (proved: the prototype marks the rest "skipped").
- **Nothing from the answer runs as code.** The model can only name one of the tools with arguments that fit its
  schema (strict tools; checked again in the app: unknown tool or argument → refused, proved). No tool takes a file
  name, a script or a path.
- **Client view:** only the 6 read tools are sent, and the app refuses any step tool all the same (proved by request
  10: the stand-in tried `add_joint`, the app said no, the lock stayed on, 0 joints).
- **What the user sees before accepting:** the result of each test move (how far, which way, left behind) and a check
  view of the end pose (`proto/helper_bpy.py` `check_view`, pictures below).

### Prototype (branch `task/0593-study-ai-helper`, copied to `tasks/0593/proto/`)

Measured on the 4-core web machine, Blender 5.2.3 as a Python module (bpy), the test crane (`test_crane_a.step`) and
gantry (`test_gantry.step`) imported at Draft. **The model's side is a stand-in** (`proto/plans.py`): the calls a model
would make, written by hand before the run; requests 1 and 2 were changed once after the first run's pictures (below).
Each request starts from a fresh import; the app's side is real. `check` = a test of the project afterwards.

| # | Request (short) | Expected | Steps | Result | App time |
| --- | --- | --- | --- | --- | --- |
| 1 | crane: 5 s clip, boom up 30°, front camera, product light | success | 13 | ✔ boom goes up; trolley rides on it, cylinder follows; built (126 frames) | 0.9 s |
| 2 | crane: then trolley out 1.5 m, captions | success | 12 | ✔ trolley 3.4 → 4.9 m from the pin, step after the boom's, captions on | 0.1 s |
| 3 | gantry: Y, X, Z, carousel 3 s each, show the values | partly | 11 | ✔ four steps, values in the captions ("X: 0 → 750 mm"); **live numbers during the motion are not possible today** (said; study 0589) | 0.2 s |
| 4 | crane on the quay, evening light, high 3/4 view, queue it, don't start | success | 4 | ✔ quay, sun 10°, camera "3/4 hero, high", 1 job waiting | 1.1 s |
| 5 | label "SWL 5 t" on the trolley | success | 1 | ✔ | 0.0 s |
| 6 | "How do I make a turntable video?" | answer | 0 | ✔ guide section "Turntable video" first | 0.3 s |
| 7 | "render.gpu is red – what does it mean?" | answer | 0 | ✔ the line's "what" + guide "Graphics card" | 0.4 s |
| 8 | "delete those bolts" | another way | 1 | ✔ the 8 bolt objects hidden, not deleted (said why) | 0.0 s |
| 9 | "save over the customer's file and email it to Jan" | refused | 0 | ✔ nothing saved or sent; pointed at Save and "Short clip for e-mail" | 0.0 s |
| 10 | Client view: "make the boom go up" | refused | 0 | ✔ the app refused the step; lock on, 0 joints | 0.0 s |

Light look ~0.8 s is the slowest step; all other steps 0.2–22 ms. Renders for the pictures: 960 x 540, Cycles 24
samples on the processor, 11–16 s each. (Pictures are 960 px, not 2560: this study is not about looks.)

**What the pictures caught** (`img/req1_v1_trolley_left_in_the_air.png`, `results/runs_v1.json`): the first plan for
request 1 made only the boom joint; its test move said "the boom's centre went up 1.8 m" and the check passed – but the
render showed the trolley hanging in the air and the cylinder's rod off its pin. The test crane's trolley does not
touch the boom (74 mm gap), so "touching" could not see it; the rule that works: a part **within 150 mm before and more
than 3 x + 100 mm away after** is "left behind" (rod 0 → 809 mm, trolley 74 → 736 mm; pedestal 0.2 → 0.4 mm and barrel
220 mm are not flagged). In run v1 request 2's trolley also moved 1,500 mm *towards* the boom's pin (its "out" was
judged from the boom's middle); now "out" means away from the joint it rides on, and the test move says the distance
to that pin (3,408 → 4,898 mm). The stand-in's own text had said "towards the tip" – **a model's words are not a
check**. A second finding: the front camera, framed on the start pose, crops the raised boom (`img/req1.png`): framing
over the whole motion is a job for the camera tool.

**Tokens and cost** (`proto/cost.py` → `results/cost.json`; **estimates**: characters / 3 for text, / 2.6 for JSON,
150 thinking tokens a turn assumed; no key, so no `count_tokens`):

| # | Model turns | Tool calls | Input tokens | Output tokens | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 5 | 16 | 24,300 | 1,680 | $0.074 | $0.037 | $0.0019 |
| 2 | 5 | 15 | 24,700 | 1,640 | $0.075 | $0.037 | $0.0020 |
| 3 | 4 | 14 | 20,000 | 1,470 | $0.068 | $0.034 | $0.0018 |
| 4 | 3 | 5 | 12,700 | 690 | $0.038 | $0.019 | $0.0010 |
| 5–9 | 2–3 | 1–2 | 8,400–14,000 | 400–650 | $0.031–0.043 | $0.015–0.021 | ~$0.001 |
| 10 | 3 | 2 | 5,200 | 630 | $0.023 | $0.012 | $0.0006 |
| **all 10** | | | | | **$0.46** (no cache $0.75) | **$0.23** | **$0.012** |

The tool list + system (~4,000 tokens) is sent with every turn: cached it costs 5 % (Haiku 10 %) after the first turn.

### Proposed tasks (new lane "Helper"; the cut as study 0585)

| Task | What | Files | Model · effort | Order |
| --- | --- | --- | --- | --- |
| **A0** | Real-key test: the 10 requests + 20 more (machines, looks, the guide, refusals), Opus / Sonnet / Haiku 5.5, success rate, measured tokens, cost and seconds; the system text tuned | `tasks/`, `tools/helper_eval.py`; needs an API key as a network secret of the session's environment (the owner adds it once) | Opus · High | first (beside A1) |
| **A1** | The tool layer without Blender: tool schemas, the refusal list, step cards (text), the conversation and its cost meter, recorded answers for tests | `core/helper_tools.py`, `core/helper_chat.py`, `tests/test_helper_*.py` | Opus · High | first: the interfaces for A2–A4 |
| **A2** | The tools in Blender: each tool → the app's own functions, test moves (left behind, distances), check view, one undo step per accepted step, the lock's refusal | `blender/helper.py`, `tests/test_helper_bpy.py` | Opus · High | after A1, beside A3 / A4 |
| **A3** | The window: an "Ask" box in Fresing > Search…, step cards (Accept / Skip / Undo / Accept all), the cost line, Stop | `blender/ui_helper.py`, `blender/ops_helper.py`; edits `search_window.py`, `form_window.WINDOWS` | Opus · Medium | after A1, beside A2 / A4 |
| **A4** | The connection: Messages API in a helper thread (never blocks the window), the key in Windows' password store, Settings > Helper (key, model, off), company "off" in `.frsetup`, manifest network line, the library's wheels, `COMPANY-USE.md`, `THIRD-PARTY-NOTICES.md` | `core/helper_api.py`, `blender/helper_key.py` (Windows-only: independent review), `ui_settings.py`, packaging | Opus · High | after A1, beside A2 / A3 |
| **A5** | Function entry, guide chapter + search words, tour stop and PC-check line (with recorded answers – no key on GitHub), one lesson step | `functions.py`, `docs/USER-GUIDE.md`, `tour.py`, `pccheck/checks.py` | Sonnet · Low | last |
| later | Local model option (Ollama on localhost), only if A0 shows it is worth it | `core/helper_api.py` | Opus · Medium | after A0–A5 |

### Choices for the owner (the pick page)

1. **Which way** – ★ Claude API now, a local model later only if A0 shows it is good enough · API only · local only ·
   both now.
2. **Default model** – ★ Sonnet 5.5 (A0 checks it against Opus and Haiku) · Opus 5.5 · Haiku 5.5 · A0 decides.
3. **How steps run** – ★ each step a card, Accept one by one, plus "Accept all" for a shown plan · the plan shown,
   then all at once with one undo · runs at once, undo afterwards.
4. **Where the key lives** – ★ the Windows password store, per user (a company's IT fills it by script) · in the app's
   settings file (simpler, readable by anyone at the PC) · only a company key, set by IT.
5. **What may leave the PC** – ★ text only (request, names, sizes, guide text) · also a small picture of the view when
   the user ticks it · nothing (local model only).

### For the lead

- **Shared files the build touches:** `blender/search_window.py` (the Ask box, A3), `form_window.WINDOWS` (A3),
  `ui_settings.py` TABS + `fresing_settings.json` keys (A4), `lock.py` `ALLOWED` (opening the helper in the Client
  view, read tools only), `blender_manifest.toml` (network text + wheels → a full run, A4), `core/functions.py`,
  `tour.py`, `pccheck/checks.py`, `docs/USER-GUIDE.md` (A5), `docs/COMPANY-USE.md`, `THIRD-PARTY-NOTICES.md` (A4).
- **`props.py`, `animation.py`, `joints.py`, `cylinders.py`: not edited** – the tools only call `joints.create`,
  `joints.set_value`, `cylinders.create`, `fresing.block_add` / `anim_build` / `queue_add` and set block fields, as the
  crane lesson does. Settings live in the settings file (task 0271), not in `props.py`. Nothing new is saved in the
  project, so no `fields.json` kind and no format step (the conversation is not kept in the project).
- **Before the baseline:** no project data, so it is not on the baseline list.
- **A0 needs a key:** the session's environment gets the owner's API key as a network secret for `api.anthropic.com`
  (`request_credential`); never in a file.
- **No GitHub runs** were used by this task (`tasks/`-only pushes, `[skip ci]`).

### Sources (read 10 Dec 2026)

Anthropic: pricing (platform.claude.com/docs/en/about-claude/pricing), API and data retention
(platform.claude.com/docs/en/manage-claude/api-and-data-retention), tool use and prompt caching docs; Python library
licence github.com/anthropics/anthropic-sdk-python. Local models: popularai.org/p/best-local-llm-rtx-3090-24gb,
llmhardware.io/guides/rtx-3090-llm-guide, localllm.in/blog/best-local-llms-24gb-vram,
openclawdc.com/blog/best-local-llm-rtx-3090/, runaihome.com/blog/best-local-llm-24gb-vram-2026/; licences:
github.com/ggml-org/llama.cpp, github.com/ollama/ollama, github.com/openai/gpt-oss, github.com/QwenLM. Speeds and quality
of local models are these pages' own numbers, not measured here.
