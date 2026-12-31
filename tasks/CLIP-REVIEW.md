# Clip reviews by the second AI

**Owner, 28 Dec 2026:** the second AI also looks at the video clips, next to him. **Its review is advice: only the owner gives the OK.** `AGENTS.md` holds as well (reviewer, no code); this file adds one kind of file it may write.

**Order (owner, 28 Dec, 21:3x: "Can we use ChatGPT first?"):** the worker puts the clip in the **private repository** (below) → this review → the lead checks its points on the pictures and writes the right ones for the worker → the worker mends → the owner looks once, at the end.

## Clips are private (owner, 28 Dec 2026)

**A clip that waits for a look never goes into this public repository, not on a branch either.** It goes to **`Fresing-nl/fresing-render-clips`**: `NNNN/clip.mp4`, straight to its `main`, the same name each round (its `README.md`).
- **Worker:** attach that repository with push access (`add_repo`), push only your task's folder. Cannot reach it: show the clip in your chat and say so in the line "WAITING FOR YOU:". A clip still on your branch: `git rm` it in your next push.
- **Second AI:** the review goes beside the clip there (`NNNN/CLIP-2nd.md`), not here.
- Pictures of invented vehicles, ships and buildings in `tasks/NNNN_page/` stay as they are. Pictures of a machine that digs and lays cable: private too.

## How

1. The owner names the task and the clip ("review the clip of task NNNN"). Read the task's brief: what the clip has to show, and the owner's remarks on an earlier round.
2. The clip lies in the private repository, folder `NNNN`, or he attaches it. Watch it whole. Then **step through it picture by picture** (`ffmpeg` to stills, contact sheets with the frame number on them): watching alone misses
   short events and fast motion. Take every picture where something moves, touches, starts or stops, larger where it matters.
3. Look for:
   - parts going through each other or through the ground, cables and hoses cutting through things, a load or a wheel in the air or sunk in
   - jumps, flicker, things that appear, vanish or change length; wheels, chains and drums that turn too fast, too slowly or the wrong way for the speed
   - a machine that could not work like that: nothing holds a part, a cable bent too tightly, water, sand or a load that does not behave as it should
   - the camera: the important thing hidden, cut off or too small; what is dull, dark, plastic or plainly computer-made
   - what the brief asks for and the clip does not show
4. No guesses as facts: say "seen in frames 41 – 47" or "I think, not sure". A sharp edge that comes from a small, quick test picture is no fault: these clips are drafts in low resolution.

## The file

`NNNN/CLIP-2nd.md` in the private repository, pushed alone to its `main`. A second round adds a part at the top, it does not replace the first.

```
# Clip of task NNNN – <name> (second AI, <model>, <date>)
**File:** <path>, branch and commit, length, how it was looked at (watched / every picture / every nth)
**In one line:** nothing found / small points / look at this before you say OK

| Time | Pictures | What is wrong | How sure |
## What the brief asks for and I did not see
## What looks good
## What I could not judge
```

At most ten rows, the worst first, plain words. The lead passes on to the worker what he finds confirmed on the pictures.
