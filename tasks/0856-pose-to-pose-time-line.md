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

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/quirky-pascal-qd7u54`
**Area:** new `core/key_states.py`, new `blender/key_states.py`, `tests/test_key_states.py`, `tasks/0856/KEYS-API.md`; one small declaration per file in `blender/steps/`. **Not:** panels, bars, `props.py`

1. **No new saved field.** A state at time t is an ordinary step whose end is t; the move into it starts at the state before on the same track. Tracks: motion, camera, one per exploded view; marks have none.
2. `drop(scene, animation, thing, t)`, `move`, `remove` with the three write rules of FINDINGS section 3; Fill and Own time; the same state twice is a hold. Each call is one undo step for its button.
3. **Every step kind says itself** what it is: a state, something that plays, or a mark, and on which track. Today's kinds: all in `blender/steps/`, with the newest (Drive, screens, camera path). A kind that says nothing is refused in words, never guessed.
4. A step that starts "after" or "with" another one: say what a drop beside it does; no silent change of a step that was not touched.
5. The numbers of the prototype on the test crane (poses at 3, 6, 8 and 10 s) hold exactly after Build.
6. A drop costs at most 5 ms of its own at 25,000 parts.

**An independent tester** (a subagent that did not write it): random drops, moves and removals; after each, Build and compare the joints with the poses.
**Done when:** the prototype's checks are tests · 1,000 random edits leave no overlap on a track and no lost state · the note for b, c, e and g.

### Report 0856a (23 Dec 2026)

**What there is now:** a pose, a camera, an exploded view … can be put on the time line at a moment, moved and removed by
one call each; the steps round it follow the rules. Nothing in the app uses it yet, so there is no version. The
hand-over note for b – g: `tasks/0856/KEYS-API.md`.
- `core/key_states.py` (the rules in whole frames, no Blender), `blender/key_states.py` (`drop`, `move`, `remove`, their
  previews, `keys` for the bars). **No new saved field.**
- All 19 step kinds say themselves what they are (`Kind.time_line`), the Drive step of 0846c too: `main` was merged once to
  have it. A kind that says nothing is refused in words.
- Steps "after" / "with" another one: a step the edit does not change stays where it stood; when its rule would have moved
  it, the rule becomes the typed time, and the result says so.

**Tested** (4-core web machine): `tests/test_key_states.py`, 27 tests – the prototype's poses at 3, 6, 8 and 10 s after a
Build, 1,500 random series on the rules alone, 1,000 random edits on real steps with Builds in between (18 other seeds by
hand), a real program, a sequence, a drive.
**Measured** (same machine, 25,036 objects): a drop 1.4 – 2.6 ms of its own (longest 2.8), a move 2.3, a remove 1.9, a
preview 0.8.

**The independent tester** (one subagent, did not write it): ~1,450 random edits on the crane, each with a Build, gave no
wrong state; 54 edits undone and redone in the real Blender. It found 13 faults, 12 of them in this task's code:
a cut typed between two frames lost the move after it; a step "to the end" ran over a later state; an exploded view kept a
wrong From % when dragged off a pose; a program's length was read from the wrong place and its end lay between two frames;
a replaced key kept old settings; a wrong setting left half a step behind; the only step of a built film removed did not
mark the Build as changed; a list was read after Blender may have moved it; a stop that is not there was accepted; the
preview said less than the drop; states lost on parts that two tracks share, without a word. Put right, most with a test
of their own; where only the parts could tell (two views on one part, a pose with parts moved by hand), it is now
**said**, not prevented. Its own scripts were run again afterwards: 8 random series (440 edits), no wrong state.

**Open:**
- Back to CAD that lasts less than 5 frames right after an Assembly sequence arrives one frame late: Build sends the parts
  back one after another. Older than this task, in `animation.py` / the sequence, not touched.
- A pose and an exploded view at 0 – 0.04 s cannot both be reached: for 0856g a saved scene at the film's start is the start
  scene, not keys.
- A camera cut, or a rule that changes, costs Blender one update of the whole scene after the call (0.14 – 0.18 s at 25,000
  parts), as the + button does today.
- Two lead motions at one moment replace each other: there is one motion track.
- Not tested: Move cylinder and Lift height, Weather and Vessel at work in random edits with a Build.

**GitHub:** one `[full run]`, green at the first try (run 51314773150: 18.1 min, 181 jobs).
**Model:** Opus · effort High – right: the rules are short, the cases between two frames and between tracks are not.
