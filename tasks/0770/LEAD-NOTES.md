# 0770 – the owner's two runs, read by the lead (22 Dec 2026)

Files: `results/main-pc.json` (21 Dec 22:31, no card) and `results/main-pc-gpu.json` (22 Dec 07:45, `--gpu`). PC name and user name taken out. Both on commit 0883ffb44, 131 pieces, 6 at a time, Ryzen 9 9900X (12 cores / 24 threads), RTX 3090, WSL2; Ubuntu had 41 GB in the first run and 29 GB in the second.

| | Without the card | With the card |
| --- | --- | --- |
| Wall time | **77 min** | 65 min, not usable |
| Passed | **113 of 131** | 72 of 131 |
| Processor-hours | 22.3 | 17.7 (many pieces stopped early) |
| Peak memory · disk | 23.1 GB · 9.7 GB | 21.5 GB · 10.5 GB |

- **The first run is good for sizing.** A piece that fails there still ran nearly its whole work, except r17 (stopped at its first check).
- **The card saves no time.** The 14 real-app pieces (PC check and Heavy) that passed in both runs: 30.8 → 30.5 min. The tests render small pictures; the card was 0 – 23 % busy.

## Why pieces failed

**With the card: one cause for all 52 real-app pieces.** `--gpu` keeps `WAYLAND_DISPLAY`, so Blender opened on the Windows desktop (WSLg) instead of a virtual screen. There its window was refused ("xdg_surface buffer (3840 x 2160) does not match the configured maximized state (3840 x 2088)", "EGL_BAD_MATCH") and the program ended with 255 or 139. Not a fault of the app. **Repair:** with `--gpu` too, run under Xvfb without `WAYLAND_DISPLAY`; CUDA / OptiX needs no screen. EEVEE on the card then needs its own answer, or stays out.

**Without the card, 18 pieces:**

| Pieces | Cause | Whose |
| --- | --- | --- |
| 4, 16, 17 and the "skipped" ones 5, 9, 10, 12, 14 | no Node.js in Ubuntu | set-up (`--setup` must install it) |
| r17 | no `xdotool` | set-up |
| r42 | "no free display for Xvfb": several pieces start screens at once, `ci_update_test.start_xvfb` looks only at 91 – 119 | the tool |
| 47 | expects "skipped", got "OK": the PC has a card although `NO_GPU` is set | the test |
| 44, 48 | made-up jobs dated 18 Nov are older than 30 days | repaired on `main` by 0791 |
| 20, 21, 58, r51, r57 | time limits, 6 pieces side by side (e.g. 104 s against 95 s; 10.2 ms against 2 ms) | the machine's load; see 0791's and 0745's way to write them |

(The causes of 47, 20, 21, 58, r51 and r57 are read from the logs, not repeated.)

## Next

1. Repair `local_run.py` (screen, Node.js, `xdotool`, display numbers) with small tests.
2. `local_sizing.py` on the first file says 74 min at 24 threads, 114 at 16, 152 at 12 and no gain from more than 32 GB with 6 – 8 pieces at once. Check it against 77 measured, then write sections 2 and 3 of `SIZING.md` with study 0788's result (only tests that can have changed: about half the processor-hours) and 0789's price lists.
3. The owner runs `--gpu` again only if the page needs it. Then give him one command.

## Corrections from the logs (worker, 22 Dec 2026)

- **Both runs rendered on the RTX 3090.** `FRESING_SELFTEST_NO_GPU` changes only what the app says when Cycles finds *no* card. "The card saves no time"
  compared the card with itself. It is also why piece 47 got "OK" instead of "skipped".
- **r42 was not short of display numbers.** In WSL2 `/tmp/.X11-unix` is read-only, so an Xvfb has no socket file; the tool waited 5 s for it at every number
  (133 s in all) and gave up. Made again on the web machine with a read-only folder.
- The tests "no longer skipped with the card" were those that need Node.js, which was there in the second run. Piece 4 failed again there for
  another reason: a download was refused ("certificate verify failed") – the Python taken from Blender does not find Ubuntu's certificates.
