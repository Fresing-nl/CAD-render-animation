# What the second AI (ChatGPT) may do besides one review at a time

**Owner, 28 Dec 2026:** it can do large reviews now, and help build. `AGENTS.md` stays the rule for everything the owner's prompt does not name. **Only a prompt of the owner that says "build task NNNN" makes it a builder, for that task alone.** Read `CLAUDE.md` sections 1, 2, 5 and 6 first, and
`python3 tools/notes.py <file>` for each file you change.

## Model and effort

**Owner, 29 Dec 2026:** the lead names both above every prompt, as for Claude. Names as his model picker shows them; a newer model of the same family takes the place of the older one.

| Kind of work | Model · effort |
| --- | --- |
| Build or review where a wrong result reads as right or loses work: lifting, loads, clash, new sums and geometry, files that are deleted or replaced | GPT-6.3 Astra · High |
| Other fixes from a brief, other reviews, clips | GPT-6.3 Astra · Medium |
| Guide text, tooltips, word lists | GPT-6.2 Sol · Medium |

The same test failing twice for the same reason: one step higher. Extra High, Max and Ultra only when the lead's prompt says so. The report names the model and the effort exactly and says whether it was right; the lead changes the table from that.

## Large reviews (a group of tasks)

- The group and what to look at stand in a task file (first: `tasks/0933-group-reviews.md`). Reviewer only: no code changed.
- One file a group: `tasks/NNNN/<part>/REVIEW-2nd.md`, pushed alone to `main` with `[skip ci]`. Push it early and add to it: what is found is safe when a limit stops you.
- Look first where two tasks changed the same file or are used together; their own tests do not see that.
- Every finding with the shortest way to repeat it and what came out. What you did not prove goes in a list of its own. Known open points of the reports and of earlier `REVIEW-2nd.md` files are no findings.
- Worst first: lost work or a crash · a wrong number that reads as right (lifting above all) · a film that shows something else than the view · slow on big models · words. End with fix rows: title, files, size.

## Building

- **Which tasks:** those whose row says `second AI`. Small, a few files of their own, with a test that fails before. Not: new looks and shapes that need the owner's eye, installer, update, merge and release tools, the saved-project format, anything private.
- **Shapes too, since 30 Dec 2026, evening** (the owner has much ChatGPT usage left): when a note says how a piece is drawn and the brief names your files. Photos first, then the build, then pictures on your branch; an agent that did not draw them compares with the photos. The lead shows them to the owner; nothing is queued before his OK.
- **Branch** `task/NNNN-short-name` from `main`. Never push code to `main`, never queue, never merge, no version number, no CHANGELOG, no change to `CLAUDE.md`, `AGENTS.md`, `.github/` or `tools/merge_train.py`.
- **Start:** set the row to "running (second AI)" with `python3 tools/push_tasks.py TASKS.md -m "TASKS: NNNN running [skip ci]"`. If that push is refused, go on and say so.
- **`[skip ci]` in every commit message until the last push** (30 Dec: 1,000 test pieces were waiting, half of them for pushes in the middle of the work). A push without it starts up to 160 machines. Only the last one, when everything is done, says `[full run]` **and no `[skip ci]` beside it:** with both in one message GitHub starts nothing (1 Jan 2027: five finished tasks had no run for this). Look half a minute later whether the run is there.
- **Pictures the owner can open** (30 Dec: he only got "Couldn't open file" for pictures in a scratch folder). A picture in your chat that lies in `/workspace/scratch` or `/tmp` does not open on his phone. The few worth his look go small (jpg, under 300 kB each) into `tasks/NNNN/<part>/`, are pushed with `[skip ci]`, and stand in the chat as a full `https://github.com/Fresing-nl/CAD-render-animation/blob/<branch>/tasks/…` link. Working pictures only you need: no link in the chat. Nothing private or of a client, ever: this repository is public.
- **The owner must be able to see what you do** (30 Dec: his app folds the work up to "Ran 5 commands"). Keep `tasks/NNNN/<part>/PROGRESS.md` on your branch: plain words, newest on top, three lines at most a step – time, what is done, what is next – with the pictures of that step shown in it (`![what it is](name.jpg)`). Push it with `[skip ci]` after each step worth seeing, at least about every 45 minutes. Give its full GitHub link once at the start of the chat and again in your last message. A question to him says in plain words what each answer changes for the app, and which one you advise.
- **Every prompt works in a new chat** (owner, 31 Dec: many of his ChatGPT chats are called "New chat", he cannot find them). The lead never says "in its old chat": the prompt names the branch, and the task goes on from there. **You go on with a task that has a branch:** fetch it, read its report, `PROGRESS.md` and your part of the newest `tasks/answers/` file, work on the **same branch**. Its newest commit is younger than 45 minutes and not yours: another chat is at work, stop and say so in one line. Begin your first answer with the task's number and name.
- **Finish:** tests of the area green on your machine · guide and What's new (`changes/NNNN.md`) when the user sees a difference · Report in the task file · one push with `[full run]` in the commit message · red because of your change: mend all of it, push once more.
- **Then stop** with "READY FOR THE LEAD:" and the branch. The lead reads the change, then queues it. **Who builds does not review:** the lead or a Claude session checks what the second AI built, the second AI what Claude built.
- A brief that turns out wrong or larger than it says: stop, write why in the report, push.
