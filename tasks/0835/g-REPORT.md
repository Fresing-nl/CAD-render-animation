# 0835g – Looks from words: whole names, "not" words – report (22 Dec 2026)

**Model:** Opus · used at a low effort setting; enough, no circles. One subagent (Sonnet) wrote the 60 sentences without seeing the code.

**Changed** (`core/look_words.py`, `blender/ops_looks_words.py`, guide 3 Looks + Import, tests)
1. Words side by side are one name first ("boom cover", "wheel nuts", "cover of the boom"); a cover in a sub-assembly called
   BOOM counts too. No part has them all: taken apart, and said. A word like "left" or "upper" alone then picks nothing.
2. Words that leave out, in three languages, before or after the part, in lists over commas ("everything except the boom, the
   covers and the motor grey"), and "op … na". They hold for their own piece; ", except the boom" for the piece before it;
   "don't paint / leave the boom" for the whole text unless a narrower or later piece names the part. An unclear one
   paints nothing and asks. An unknown word beside "everything" does too.
3. The last word of a name says what the part is. No part left then: "motors: no part is called that (MOTOR GUARD is something else
   – write its whole name)". Ends that are no compound (ADJUSTABLE, AUTOMATISCH) do not count.
4. "All parts" = everything; "/", "&", "+" between words = "and"; Dutch "wit" (white) was missing – found by the 60 sentences.
5. The list under the line and the message after an import have "Left out: boom: 1 part left as it is".

**Tested:** the reviewer's `words.py` (every fault of findings 10, 11, 23 and "all parts blue" gone); 60 sentences
(`tests/data/look_sentences.json`, 20 per language) + 36 exact cases of my own; `tests/test_look_words.py` 117 green, 84 of
them red on the old code. Time for 11,000 parts on the web machine: 4.2 s, before 3.7 s.
Of the sentences' expected parts I changed one thing: "everything" does not take WHEEL NUT and PIN OF CYLINDER (26 entries). My brief
had only named the ISO bolt; the app has always counted nuts and pins as fasteners. The guide now says so.

**Behaviour to know:** "covers" no longer paints guards (a guard is a guard); "boom" no longer paints a BOOM BRACKET or a
BOOM FRAME; "frame" still paints a boom and a pedestal (the app knows them as welded frames).

**Open**
- No preview in the import window: the list needs the parts, and the window opens before the file is read – not small. The
  message after the import says what was left out or not understood.
- "nuts black" also paints the bolts (all fasteners are one word); "dark green" is still plain green, with "dark" said as
  not understood. Both older.
- Not looked at in the real app by eye: only the extra "Left out" line in the existing list is new on screen.

