# 1021 – An AI that looks at the generated world and improves it

**Started by:** owner, 30 Dec 2026: "Connect AI to it and have it look at the results and edit it using the Fresing tools. It will look at the generated results and edit the world, maybe place different material on a building to make it fit the actual real building, other objects and such."
**Goes on from:** 0774 and 0780 (the helper's tools and their cards: built), 0776 – 0779 (review), 0781 and 0782 (the link to the user's own AI app), 1020 (the world without AI, and its check).

## How it works, in one picture

**look → compare → propose → check → look again.** The AI gets small pictures from good places and a list of what stands there; beside it, when there is one, a photo of the real place. It answers only with the app's own tools: "this house: brick, dark red, roof slate, three storeys". **The app** does the work, checks it (1020a), shows before and after. The user takes all, some, or none.

## Decided by the lead (the owner may still change it)

1. **It edits, it does not generate.** No picture or shape made by an AI goes into the world; only pieces, looks and numbers the app has. So everything stays editable, sharp at any distance and Fresing's own.
2. **Edits are a layer of their own** over the made place, one row each: which piece (a name that lasts), what, from, to, why, how sure, which run. Make the place again: they are laid on again; what no longer fits is named. One run can be taken back whole.
3. **Two ways, his choice for each run** (0774's levels): every step on a card, or "stops when in doubt". A limit for rounds, changes and pictures, shown before it starts.
4. **The project's AI level holds:** No AI · Text only · Text and pictures. Looking needs pictures. A customer's model is never in the picture without that level: a tick "hide my model" is on from the start.
5. **No key in the app:** the user's own AI app through 0781 / 0782. **Until that is there, the workbench** (c): a worker chat plays the AI on a project file and hands back a list of edits that the app opens as cards.
6. **What the real place looks like** comes only from sources whose terms allow it: the user's own photos, the photo from above (0863f), open pictures with a free licence. **Not** street pictures of map services whose terms forbid it; p reads the terms.
7. An AI's word is a guess: each edit says "seen on photo", "from above", "usual here". Never told as measured.

| Part | What | Model · effort | Starts when |
| --- | --- | --- | --- |
| **p** | Tried by hand first: what an AI sees, what it changes well, where it is wrong; sources of photos and their terms (findings only) | GPT-6.3 Astra · High | **now** |
| **a** | The edits as a layer, and the world's tools (no Blender) | Opus · High | **now**, from 0863c's finished branch |
| **b** | In Blender: the tools on the open place, the looking, cards on the map | Opus · High | a; 0863d, f, 0820c, 1015a on `main` |
| **c** | The workbench, and the proof with a real model on five places | Opus · High | b, 1020a |
| **d** | The page "Improve with AI" in the app | Opus · High | c; 0781 on `main` |

---

# 1021p – Tried by hand first (findings only)

**Who:** second AI · no code changed, no branch · **File:** `tasks/1021/REF-ai-eye.md`, to `main` with `[skip ci]` early and again as it grows
You are the AI this is about. Take 0863c's branch in a detached copy, make six invented places (`tools/make_test_places.py`), take pictures.
1. **Look:** from which places, how many pictures, how large, with which list beside them, do you see the most for the least? Try 1, 4, 9 and 16 pictures of 512 and 1,024 pixels; from above, from the street, a row of fronts taken flat. What do you miss, what do you see that is not there?
2. **Compare:** make one place twice, the second time with 30 known differences (storeys, roof, wall, colour, windows, trees, fences, things). The first plays "generated", the pictures of the second play "the real photo". Find and name the differences **as edits**. How many right, wrong, missed, by kind and by picture? Three places, all rows shown.
3. **Improve without a photo:** 20 edits for each of the six places that make it look more real. Do them by hand through the app's functions, look again, and say honestly which helped. **Another agent that does not know which is which** picks the better picture of each pair.
4. **When to stop:** does round 2, 3, 4 still help, or does it turn in circles?
5. **The words of the tools:** a list of 15 – 25 tools with name, arguments and the sentence a model reads, from what you needed and used. 0750 found that these sentences steer the model more than anything else.
6. **Photos of real places:** which sources may be shown to an AI and used to change a model that is sold as a picture? User's photos, national photo from above, Mapillary, KartaView, Wikimedia Commons, Google and Apple street pictures, city archives. **Read each one's terms at the source;** opened or not opened; yes, no, or "ask". Faces and number plates.
7. Pictures, words and rounds for one village: the size of it, for a user on a Claude or ChatGPT plan. Measured or guess.

# 1021a – The edits as a layer, and the world's tools

**Who:** worker · **Status:** open – can start · **Branch:** the session's, from 0863c's finished branch `claude/exciting-shannon-ssw60e`
**Area:** new `core/world_edits.py`, new `core/world_tools.py`, tests, `tasks/1021/WORLD-API.md`. Pure Python; no version (`--no-version`). **Not:** `helper_tools.py` beyond the one line with which it finds the new tools; `make_place.py`, `place_fit.py`, `real_*.py` (five tasks work there): what you need there goes as a list into the note for b.

**First, within the first third: `WORLD-API.md` on `main` (`[skip ci]`).**
1. **Names that last:** every house, street, tree group, fence, yard and thing of a place gets a name from what it is and where it lies (map number, else outline and place), the same after "Make again", after a reload and when its neighbour is deleted. Two that are alike and near: told apart, or said that it cannot be done.
2. **The layer:** rows as in "Decided" 2; to data and back; laid over a place in a fixed order; what the user changed by hand **always wins** over an AI's row; taken back by run, by kind, one by one; a row whose piece is gone or has changed is kept aside and named.
3. **What can be edited** (the first lot): of a building – style and kind (1018's names, `tasks/1018/BUILDING-API.md`; until they are in: 0863c's plain houses), storeys, roof kind and pitch, wall and roof look with colour, window rhythm, shop front, age and care; of the ground – kind, wear; of a street – surface, markings, things along it; plants – kind, height, density, take one away; things – put, move, turn, take away; fences and hedges; **an area made again with another number.** Not: heights of the ground, the way of a street, water: later.
4. **The tools** in 0774's form (`READ`, `TRY`, `CHANGE`; strict arguments; proposals): what is this place · what stands near a point, along a street, in a picture's view · one building in words with sure / guess · which styles, looks and things there are and fit here · look (place, direction, size; the picture itself is b's) · what the world check says (1020a's list; an empty stand-in until it is there) · the changes of point 3 · **the same change for many** ("all houses of this street") as one proposal · what became of it · take back. Names and sentences from 1021p's file when it is there.
5. **Guarded:** every change goes through the place's own rules (nothing in a street, a door that can be reached). Refused with a sentence and what would fit. At most so many changes a call; nonsense, unknown names, 10,000 rows, endless loops.
6. **The list as a file** (`.frworld`, plain text): the workbench's way back; checked as if from a stranger.

**An independent tester** (a subagent that did not write it): places made again with changed maps, 5,000 rows by chance, a hostile list.
**Done when:** note, tests · the names stay for 0863a's six places under 200 small changes of the map · 1,000 edits laid over 1 km² of town in under 1 s · one green `[full run]`, report, queue.

# 1021b, c, d

Briefed by the lead when they can start. **c's proof:** a real model improves five invented places from a list of known differences and from nothing; an agent that knows nothing picks the better of each pair; the owner sees before and after on one page, with what it cost in pictures and minutes.

# 1021e – No edit is lost, no answer is wrong (31 Dec, lead)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1021e-edits-hold`, from 1021a's finished branch `claude/compassionate-albattani-bcmlvt` with 1015a's (`claude/wizardly-hamilton-edl371`, green) and 1020a's (`task/1020a-world-check`) merged in · **Area:** `core/world_edits.py`, `core/world_draw.py`, `core/world_names.py`, `core/world_tools.py`; in `core/real_place.py`, `core/place_extras.py`, `core/place_crossings.py`, `core/world_check.py` only the lines named; tests, `tasks/1021/WORLD-API.md` · no button. Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
From `tasks/1007/l/REVIEW-2nd.md`, faults **2, 3, 4, 8**. Each repeated first, a test each that fails before.
1. **A house that was turned by hand is seen** (its real outline, whatever corner it starts at), so that no AI run lays its own over it. What the notes cannot hold (ground colours, gardens, paint) is said as "kept only by the question", never as nothing changed.
2. **"Take the hedge away" takes it away:** the map's number goes along until the piece is built; "done" is said after the place is finished, not before.
3. **A marking chosen by hand or by an accepted card stays** when the country's defaults come after it, or the card says beforehand why it cannot.
4. **The check's answer can be read by the AI:** plain fields, each row with the piece that can be edited or "cannot be edited".
5. The same way round for all kinds of the first lot: lay, write, finish, read back, compare: a table of kind by kind, right or said.
One `[full run]`, `--no-version`, "READY FOR THE LEAD: 1021e". Lands after 1021a, 1015a and 1020a. **1021b waits for it.**

---

## Reports

### 1021a – the base (30 Dec 2026)

**What there is now.** Pure Python, no button in the app yet (that is 1021b); no version.
- **Names that last** (`core/world_names.py`): every house, street, wood, fence, yard and tree has a name; where it lies counts more than the map's
  number, so neighbours that get each other's numbers keep their names.
- **The layer** (`core/world_edits.py`): one row per change – what, from, to, why, how sure, which run. What the user did always wins. Taken back by run,
  by kind or one by one; a row that no longer fits is kept aside with its reason.
- **On the place** (`core/world_draw.py`): what 0863c's plain houses can show is written into them; the rest waits in the layer and is counted (styles, year,
  care: for 1018c).
- **Rules** (`core/world_rules.py`) and **21 tools** for an AI (`core/world_tools.py`), limits per run, and the list as a file (`.frworld`), read as if from a
  stranger.
- For b: `tasks/1021/WORLD-API.md` (section 7: what it needs in files that were not this task's).

**Measured on the 4-core test machine.**
- Names: 0863a's six places, 200 small changes of the map each: every house, wood, fence and tree kept its name; of the streets at most 2 may be lost by
  the test's own limit.
- 1,000 changes over 1 km² of invented town (1,060 houses left standing, 1,837 things set along the streets): laid in 0.72 s the first time, 0.06 s
  again. Written into the place in about 3.5 s.
- Things along all 71 streets, all kinds at once (over 700 rows): 3.4 s; it was 51 s before the limits.

**The independent tester** (a Claude subagent that did not write the code) found 16 faults while all 76 of my own tests passed. The worst: an AI could move or
take away what the user had put; cards accepted in another order moved the wrong thing; changes went to the neighbour when map numbers were swapped; one
bad value in a list stopped the tools for good. All 16 are mended, with tests in `tests/test_world_breaker.py`; its own scripts were run again afterwards.

**Left open.**
- The names 1021p was to give: only its first finding was on `main`, and it is in the note (section 7, 6).
- "What the world check says" answers that there is none yet, until 1020a.
- Windows, outlines and new houses the user makes in the tabs have no row; `hand_notes` names them and b must ask before it makes those houses again.
- A thing of an AI that the user turned or moved stays where the user left it, also inside a house: the user's word stands.
- Not tried: a file with 10,000 real rows (it is refused above 5,000), anything in Blender.

**Runs.** One `[full run]` (52812797892), green. "Linux - test suite 45 + packaged self-test" was stopped at its 19-minute limit the first time, after all
its 1,301 tests had passed; run again once, green in 17 minutes. None of this task's tests are in it: `test_train_frame.py` is far longer than planned (task
1027). Queued when 0863c is on `main`.
**Model.** Opus · High was right: the names and the order of the layer took most of the thinking.

### 1021e – No edit is lost when the AI improves a place (31 Dec 2026)

**Branch** `task/1021e-edits-hold` · no version. Based on 1021a `ab603d89d`, with 1015a `4519fe790` and 1020a `fd4dd76d1`.
The brief specified GPT-6.3 Astra · High. High suits the risk of losing work. This Codex session identifies itself as GPT-6 and cannot verify the picker label or effort. No subagents.

**Before** · Six failures in `f61686eec` reproduced 1007l findings 2, 3, 4 and 8. The 30° turn went unseen, the hedge and fence both returned, the Dutch pass dropped both centre lines, and the check failed JSON encoding.

**After** · The real outline is compared from either end and any corner. Changes without a row are marked “kept only by the question”. Unresolved notes block cards and replay when passed to the core. Map ids follow clipped spans, explicit lines survive fitting, and only the finished place can confirm a row. Check results give editable names or “cannot be edited”. The [kind-by-kind table and calling order](1021/WORLD-API.md#what-the-finished-place-keeps-1021e) cover all first-lot fields.

**Local Linux checks** · 489 distinct tests passed. The world suite passed 173, then the focused file passed all 17 including two added cases. Place parts, extras and real place passed 314, including the Dutch garden test rerun with its local server allowed. An early roof verification error was fixed and retested. The offline checks of task rows, counts, groups, functions, compatibility and next-version entries passed. The list tool regenerated unrelated crane animation keys differently locally. Kept the tested 1015a file unchanged.

| Made place after book reload | Findings sent as JSON | Editable references including both ends | Different pieces opened |
| --- | ---: | ---: | ---: |
| Village | 11 | 12 | 12 |
| Port | 13 | 13 | 7 |
| Industrial | 18 | 18 | 10 |
| River | 12 | 19 | 14 |
| Coast | 2 | 2 | 1 |
| Farmland | 0 | 0 | 0 |

All 64 references in 56 findings opened with `world_piece`. No false hand notes after reloading the six books. Separate tests covered a read-only bollard and two possible owners.

**For the lead** · One final `[full run]` push. GitHub Actions status is unavailable in this Git-only environment. Check the verdict before queueing after the three prerequisites. No queue or merge into main here. 1021b must pass Blender-only warnings such as face colours to `hand_notes`, keep the old place until answered and pass the unresolved list to both entry points. No button or saved-project change here.
