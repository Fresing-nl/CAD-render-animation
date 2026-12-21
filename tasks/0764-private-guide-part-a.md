# 0764 – The guide to the owner's private demo project, part A

**Who:** worker · **Private vessel: yes** · **Status:** done (21 Dec 2026) · **Branch:** in the private repository
**Started by:** lead, 16 Dec 2026 (owner 22:58) · **Model:** Opus · effort High

**The brief is in the private repository:** `Fresing-nl/fresing-render-vessel`, `tasks/0764-ship-guide-machines-and-cables.md`. The same rules as 0757: here only the report in numbers and the
TASKS.md row, each push `[skip ci]`; gaps in the app in general words.

## Report (filled in by the chat that did the task)

Done 21 Dec 2026, in the private repository only (numbers here; names, shapes and pictures stay there).

- **Made:** chapters 1 – 10 of the private ship guide (start and import, looks, the ship's own joints, five chapters of
  machines and cables, lead motions) – 10 offline files, 189 real-app pictures of public **0.2.604** with numbered marks
  (all retaken on 0.2.604 on 21 Dec; first made on 0.2.595), each file 1.2 – 6.0 MB. Every page now shows the app
  version of its own pictures.
- **Followed:** every chapter by an agent that did not write it, by real clicks in the app; the faults it found
  corrected (wrong views for small round faces, a click landing on a bracket, where a search lists the wrong row first,
  a sign to type without its minus, Shift- not Ctrl-click, a step moved to the chapter that has what it needs).
  Times a careful first-time user needs: 10 – 15, 45 – 60, 40 – 55, 75 – 90, 45 – 75, 35 – 45, 85 – 100, 65 – 75,
  60 – 90 and 25 – 35 min – about 8 – 11 hours for the ten.
- **Compared with the kit:** the project after chapter 10 has 317 joints, all in the kit's project with the same kind
  and limits; 6 follow another joint of the same motion; cables 11 = 11, drums 7 = 7, the long cable's 204 contacts =
  204; 7 lead motions identical (0 differences). One wire matches the kit only with 0.2.600's new tick (used).
- **Runs:** none – every push in the private repository `[skip ci]` (guide only); here one `[skip ci]` push.

**App gaps for the lead (general words; each may become a task):**
1. Pressing + for a new lead motion sometimes stops the app (Blender exits; the backtrace ends in the lead slider's
   getter on a freed lead motion): 2 of 2 times right after a lead motion that runs other lead motions, once at the 5th
   without one, not in 3 repeats. The guide says save before each +.
2. Once a lead motion has a stop, its strip in the window loses its ruler numbers and bar names (a drawing error at every
   draw: the stops loop reuses the palette's variable name).
3. In the lead motions window: a lead motion of lead motions is counted in "joints"; "at each one's own pace" beside the
   seconds is not explained; the picker offers the lead motion itself; Return closes the window and the next key goes to
   the 3D view (Space played the animation); the top bar's menu often needs a second click after a window closed.
4. A drum wire read from its far end couples its lower sheave with a negative ratio and says it "turns the other way …
   left as it is"; typing the ratio at a pose other than 0 adds an offset.
5. "Use this set-up on…" names the copies of identical parts "… (PART) (2)" (not by place) and gives all of them the
   source's ratio, also to those at another radius (33 rollers: 10 needed another ratio).
6. Clean-up's header keeps its old count after Restore all until the project is opened again.
7. A click on a drum's flange or on its wound wire quietly makes a wrong drum.
8. A level wind already following one drum is offered to another and moved without a word.
9. A cylinder whose barrel pin sits in plain cheeks (no hole) cannot be told which part holds it (set by hand); Barrel
   pin writes no message, so the old one stays.
10. A joint made on a part that is posed away shows "rests on … but does not move with it" for parts it only lay among
    in the CAD; its button would put them on it.
11. Long names are cut in the joint list; small round faces are found from one direction only.

