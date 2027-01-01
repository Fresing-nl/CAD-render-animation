# 0924 – `main` green again: the documentation checks know manifold3d

**Who:** lead (claim path, red `main`) · **Status:** done · **Branch:** `task/0924-main-green-again`

## Goal

`main` is green again, so the merge train takes the finished tasks that have waited since 26 Dec 20:21.

## Background

Run 51995048644 (0.2.693) failed in "Build the Windows installer zip" > Documentation checks: a docs / catch-up run loads the app without
`manifold3d`, which `core/vehicles/kit.py` imports at its top since 0915. The app itself has it. 0861c's session found and mended it on its
branch (c772b695b, green there); the same line is brought to `main` here on its own. 0861c's merge sees the same line on both sides.

## Report

**What changed:** one line in `.github/workflows/tests.yml`: the step installs `manifold3d` in the version of `tools/requirements-dev.txt`.
**For the lead:** the fix stood on a branch for a day because its task was not queued. A session that finds the fix for a red `main` should land it at once.
