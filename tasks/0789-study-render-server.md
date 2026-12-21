# 0789 – Study: a render server – send renders from the work PC, also from another place

**Who:** worker · **Model:** Opus · effort High (jobs and projects leave the PC) · **Status:** running (claude/friendly-euler-1lknrc), beside 0788
**Area:** findings only: `tasks/0789-*.md`, `tasks/0789/`; prototype on its own branch only. No app code on `main`, no workflow changed, nothing bought.

**This repository is public:** nothing in it about the owner's home, network or customers. Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

The user presses Render on his work PC and keeps working; a server renders on its graphics cards and the frames come back by themselves. The same from another place.

## Background (read in the code)

- The queue (`blender/queue.py`) already makes a self-contained folder per run: a copy of the project, `queue.json`, a separate background Blender, `status.json`, a `stop` file. A server could take that folder.
- Today everything stays on one PC. Which outside files a project needs (textures, assets pack, linked files) must be found and sent along.
- Blender's own free render manager Flamenco expects a shared folder with the same path on every machine.
- Memory counts per graphics card: two 24 GB cards do not make 48 GB for one picture. Several cards help most when each renders its own frame.

## Do

1. **Own route against Flamenco:** our queue folder sent to a small receiver on the server, or Flamenco underneath. Compare set-up for the user, use from another place, stop / restart, progress in the app, one lost machine, licence.
2. **Prototype:** "Render on: this PC / the server" in the queue; two Blenders on one machine stand in for two cards, one frame each; frames return while it renders; stop, resume, server switched off half-way.
3. **Same picture:** server and work PC give the same frame (Blender and app version, colour, denoiser, seed). What if versions differ?
4. **Tests and renders on one server:** renders own the graphics cards and always go first; tests use the processor; memory limits so a big render never ends in a crash because of tests.
5. **From another place:** a private network (Tailscale first), no port open to the internet; which plan and rules fit a company with private models; what a 5 GB project costs in upload time; sending only what changed.
6. **Private models:** where they are stored on the server, who can read them, when they are deleted, encryption of the disk. Test jobs must never be able to read them: separate users or containers, and say whether one machine is good enough for that.
7. **The hardware:** one card first with room for three. Power supply, slots, cooling, noise, electricity per hour. RTX 3090 against today's cards per euro and per GB, prices dated. Compare with renting graphics cards by the hour for the few big renders.

## Report

In short · the route recommended · the machine in three steps (start, second card, third card) with rough prices · proposed build tasks · at most 5 choices for the owner.

## Done when

- [ ] prototype renders a short animation of a public test model on "the server" and brings the frames back, also after a stop
- [ ] private models and test jobs shown to be separated, or a plain "not on one machine"
- [ ] hardware page with dated prices
- [ ] report below, this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
