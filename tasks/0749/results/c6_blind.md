# Study 0749, C6 – a real AI looks at stills, blind (16 Dec 2026)

**What was done.** The eight invented clips of `tasks/0749/proto/planted.py` on the test crane (five with one planted
fault, three made by study 0596's rules) were rendered as 6 stills each, 640 × 360, Cycles 12 samples – 48 stills,
about 6 s a still on the 4-core web machine, no graphics card. The clips were renamed Film A … H in a shuffled order
and copied to a folder of their own, without the list of faults. Three fresh agents (real models, started with no
knowledge of the study, told to read only that folder) looked at them:

- **Sonnet – stills + the film's steps in words** (times, joints, targets, limits, labels as words)
- **Haiku – the same**
- **Sonnet – stills only** (the film's length and each still's time, nothing else)

("Sonnet" and "Haiku" are the helper-agent choices of this session; which exact version answered was not checked.)

Each was told: some films may be fine; a false remark counts as much as a missed fault. Labels are not drawn in a
plain render, so the "label too short" fault can only be seen in the words.

| Film (planted) | The app's rules, no AI | Sonnet, stills + words | Haiku, stills + words | Sonnet, stills only |
| --- | --- | --- | --- | --- |
| A – far too fast | found | found ("a guess", from the words) | **missed** | found ("fairly", from the stills' times) |
| B – a wheel left behind | found | found ("sure") | **missed** | found ("sure") |
| C – good | nothing | nothing | nothing | nothing |
| D – a clash on the way | found | found ("fairly") | found ("fairly") | found ("fairly") |
| E – camera cuts the machine off | found | found ("sure") | found ("sure") | found ("sure") |
| F – good | nothing | nothing | **2 remarks that are not faults** | nothing |
| G – good | nothing | nothing | nothing | nothing |
| H – label too short to read | found | found ("fairly", from the words) | **missed** (2 other remarks) | cannot be seen (1 wrong remark: took the X-ray cover for a mistake) |
| **Found / missed** | 5 / 0 | 5 / 0 | 2 / 3 | 4 of the 4 that can be seen / 0 |
| **Wrong remarks on good films** | 0 | 0 | 2 | 0 |
| **Side remarks on faulty films** (true or harmless, not the fault) | 2 (the same clash, twice more) | 3 ("stills 1 and 2 are the same", 2 × "slow") | 3 | 4 (1 of them wrong, film H) |

**What it says – and does not.**
- A good model (Sonnet) found every planted fault a still can show, with no false alarm on the three good films, also
  **without being told what the film was meant to do**. The small model (Haiku) missed 3 of 5 and criticised a good film.
- The app's own rules found all five too – but their limits were tuned on these same clips (see `c_notes.md`
  section 6), and the faults here are big ones. Eight clips of one small machine are a first look, not a score.
- Six stills cannot show: a clash that happens between two stills, a jerk, a label's real place on screen, pace as a
  viewer feels it. The words can show speed and label time exactly – so can the app's rules, for nothing.
- Every model added side remarks ("slow", "the first two stills are the same"). In the app these must come in as
  notes "by the AI" that are one click to ignore – never as a verdict.
- The agents ran inside this session's own subscription; no API key was used and no cost was measured. The cost
  below is worked out from Anthropic's pages.

**What looking costs (worked out, not measured).** Anthropic's vision page: a picture costs
`⌈width / 28⌉ × ⌈height / 28⌉` tokens – 640 × 360 = 299, 1280 × 720 = 1,196, 1920 × 1080 = 2,691 (on the
high-resolution models). Prices per million tokens in / out on Anthropic's pricing page: Haiku 5.5 $0.10 / $0.50,
Sonnet 5.5 $2 / $10, Opus 5.5 $4 / $20, Fable 5.2 $8 / $40 (both pages read 15 Dec 2026:
`platform.claude.com/docs/en/build-with-claude/vision`, `…/about-claude/pricing`). Assumed: 600 tokens of words in and
350 out per clip, 800 in and 200 out once.

| One look at | Picture tokens | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 | Fable 5.2 |
| --- | --- | --- | --- | --- | --- |
| one clip, 6 stills of 640 × 360 | 1,794 | $0.001 | $0.01 | $0.02 | $0.05 |
| a film of 8 clips, 6 stills each, 640 × 360 (this test) | 14,352 | $0.004 | $0.07 | $0.14 | $0.28 |
| the same at 1280 × 720 | 57,408 | $0.008 | $0.16 | $0.31 | $0.62 |
| 8 clips, 12 stills each, 1280 × 720 | 114,816 | $0.014 | $0.27 | $0.54 | $1.08 |
| 8 clips, 12 stills each, 1920 × 1080 | 258,336 | $0.03 | $0.56 | $1.12 | $2.23 |

Rendering the stills costs more time than the look costs money: 48 small stills took about 5 minutes on the 4-core
web machine without a graphics card (an expectation for the owner's PC with its RTX 3090: seconds – not measured).
