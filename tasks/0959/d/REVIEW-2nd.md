# Review 0959d – 0943, keeping the user's files (second AI, GPT-6, 29 Dec 2026)

**Verdict – faults, follow-up needed.** On main at `49b8977d9`, a stopped pack swap followed by one failed folder read lost a project silently. Linux stand-ins, review in progress.

## Faults

1. **Recovery deletes a folder it failed to read.** In `fresing_render/core/assets_install.py:390–396,405,420,488–490,514–520,575–576`, stop after both pack moves, before copying. Leave `Fresing Assets.old/Work/drawing.blend` beside the new current pack. Run `swap` with `os.scandir` raising `PermissionError` only on the second scan of Work. The first walk records no errors. The second supplies the file names but discards its errors. Cleanup then succeeds. I got state `none`, an empty message and no drawing anywhere in the install tree.

## What I could not check

The denied read was simulated. I could not test Windows sharing modes here.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Keep the source pack if any scan fails | fresing_render/core/assets_install.py, tests/test_assets_install.py | S |
