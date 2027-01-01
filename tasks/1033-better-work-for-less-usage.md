# 1033 – Better work for less usage: how we work, what skills can do (findings and try-outs)

**Started by:** owner, 31 Dec 2026: "a research task into how we can improve our work an quality and usage. For example using ai skills or make our own."
**Two readings side by side, a file each.** No app code, no change to `CLAUDE.md`, `AGENTS.md`, `.github/`, nothing installed for good. Pushes to `main`: only your own files in `tasks/1033/` and your row, `[skip ci]`.

**What a skill is here:** a folder with a `SKILL.md` (name, one line when to use it, then the way to do it, scripts and lists beside it) that a chat opens only when it needs it. Claude Code reads them from `.claude/skills/`, the second AI's Codex from `.agents/skills/` in the repository (its own guide, 31 Dec); find out whether one set of files can serve both.

# 1033a – How we work, and where the usage goes

**Who:** worker · **Model:** Opus · effort Medium · **Status:** can start · **Writes:** `tasks/1033/a/FINDINGS.md`, `tasks/1033/a/skills/`, page for the owner

1. **Measure first, from what GitHub knows** (28 – 31 December, at least 60 finished tasks): runs per task, how many red, and why (own fault · a list or stored picture not written again · another task's fault · a machine or a clock); times sent back by the train and by which files; rounds until his OK; hours from "built" to "on `main`"; tasks that only joined other tasks. A table, the five largest losses on top. What each chat used cannot be read from GitHub: say so, and take from the reports what they say about model and effort.
2. **What every chat reads before it starts:** size of `CLAUDE.md`, `TASKS.md` (800 kB), `SECOND-AI.md`, answers files, task files with ten parts; what a chat of each kind really needs. Which parts of `CLAUDE.md` can become a skill that is opened when needed; what must stay because everybody needs it. Name the size before and after.
3. **Skills we could make ourselves,** each with what it saves by the table of 1: start and finish a task (branch, the one full run, report, queue) · a merge that git stopped, with the lists that are written again · a page for the owner · a red run read and mended in one go · a brief written by the lead · what was learned (`notes.py`). Fewer than eight; one that saves nothing by the table is left out.
4. **Skills and plugins of others** for code review, tests, Blender, documents: which are worth a try, who makes them, licence, what they may do on a machine. **Read every file before you name it; install none.** One made by a stranger with scripts that reach the network is refused.
5. **Two skills written and tried,** the two that save the most: one small real job each (an old finished task done again on a branch that is never merged) with and without the skill, by two fresh subagents, same model and effort. Compare: right or not, runs, files read, tokens when the session shows them. No difference is a result too.
6. **Other ways to save,** with a number where there is one: fewer and larger tasks, one chat for a line of tasks, when a chat grows too long, which kinds of work go to which model, what hooks could check before a push so that no run is red for a list, tests that never found a fault.
7. **A page** (`tasks/OWNER-PAGES.md`), at most ten proposals: what it changes for him, what it saves (measured / expected), what it costs; he ticks. "WAITING FOR YOU:".

# 1033b – How things get to look real

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Status:** can start · **Branch for try-outs:** `task/1033b-look-real` (never merged) · **Writes:** `tasks/1033/b/FINDINGS.md`, `tasks/1033/b/skill/`

He sent three picture pages back in two days with the same words: too plain, toys, simple models (1017m, 1015c, the first houses).
1. **Why:** take ten things of 1017m / 1017s and 1015c and name for each what gives it away, beside a photo. Sort: outline · thickness and edge radius · missing parts · how parts are joined · surface · writing · wear · light and camera. The lead's own finding: **every thing is put together from boxes, tubes and turned shapes** (`cab_things_list/_draw.py`, `core/garden_things/base.py` `Draw`); no brief can make a glove or a bag out of those. Check it: true or not?
2. **What good makers do** (furniture, products, props for film): from which drawings and photos they start, in which order they build, what makes an edge, a weld, a seam, a cast part look right, how much geometry a thing at 30 cm has. Sources read, links.
3. **What Blender 5.2 gives a script** that we do not use: subdivision with creases, bevel by weight, cloth simulation with sewing and pressure, sculpt and displacement, tubes along curves, boolean with a clean result, baking the fine shape onto a light one, matching a camera to a photo, outline over photo. Each tried once on a small thing, with time and size.
4. **Ways from outside:** libraries with a licence that lets Fresing sell the picture and ship the file, scanned things, programs that make a shape from pictures: quality, licence **read at its source**, may Fresing own the result? He wants the app's assets to be Fresing's own. No upload of anything of his.
5. **A checklist and a skill out of it** (`SKILL.md` and at most three small scripts: set the camera as in the photo, lay the outline over, put render and photo side by side without names): one that both AIs can use.
6. **Read 1001c** (one piling rig made in three ways: our code, ChatGPT, Claude 3D Builds; its page and report): what does it say about the way of building?
7. Tried on one thing: the CB radio with its hand microphone, before and after. The large try-out is 1034.
"READY FOR THE LEAD: 1033b".
