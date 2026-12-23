# 0856 – Put things on the time line, pose to pose (0856a – g)

**From:** study 0601 (`tasks/0601/FINDINGS.md`: section 3 the rules, section 7 the pieces K1 – D4). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** a button first, the drag on top · one list "Add to the animation" in the left panel · states arrive at the drop, things that play start there · the move fills the gap · snaps to half seconds, bar ends and the playhead · a drop on a key replaces it · a key stops at its neighbours · real speed per joint and the motion "Machine" are built · "Add at the playhead" in other windows, the drag out of them later · a "More rows" button · a saved scene's states arrive together.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0856/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (K1) | Key states, the rules | Opus · High | **now** |
| **b** (D1) | The list, Add at the playhead, Add here ▸ | Opus · Medium | a |
| **c** (K2) | Keys on the bars | Opus · High | a |
| **d** (D2) | Drag from the list with the ghost bar | Opus · High | b, c |
| **e** (K3) | Real speed, "Machine", "From the state before" | Opus · High | a |
| **f** (D3) | More rows | Sonnet · Medium | d |
| **g** (D4) | More kinds: saved scene, visibility, labels, picture cards, music | Opus · Medium | a |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0856a – Key states, the rules

**Who:** worker · **Model:** Opus · effort High · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/key_states.py`, new `blender/key_states.py`, `tests/test_key_states.py`, `tasks/0856/KEYS-API.md`; one small declaration per file in `blender/steps/`. **Not:** panels, bars, `props.py`

1. **No new saved field.** A state at time t is an ordinary step whose end is t; the move into it starts at the state before on the same track. Tracks: motion, camera, one per exploded view; marks have none.
2. `drop(scene, animation, thing, t)`, `move`, `remove` with the three write rules of FINDINGS section 3; Fill and Own time; the same state twice is a hold. Each call is one undo step for its button.
3. **Every step kind says itself** what it is: a state, something that plays, or a mark, and on which track. Today's kinds: all in `blender/steps/`, with the newest (Drive, screens, camera path). A kind that says nothing is refused in words, never guessed.
4. A step that starts "after" or "with" another one: say what a drop beside it does; no silent change of a step that was not touched.
5. The numbers of the prototype on the test crane (poses at 3, 6, 8 and 10 s) hold exactly after Build.
6. A drop costs at most 5 ms of its own at 25,000 parts.

**An independent tester** (a subagent that did not write it): random drops, moves and removals; after each, Build and compare the joints with the poses.
**Done when:** the prototype's checks are tests · 1,000 random edits leave no overlap on a track and no lost state · the note for b, c, e and g.
