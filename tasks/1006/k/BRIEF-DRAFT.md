# Fixed parts in the render copy · draft – lead review

**Status** Held for evidence and owner decisions. Start from main.
Never merge prep/1006k-one-piece.

## Goal

Reduce the wait between film frames without changing a pixel, the
editable project, a subsequent job or the result of stopping a render.

## Background

Read DESIGN.md and the 0997e and 0997f trials. Work out the cost from
the unmodified render copy. Count the price of grouping even when the
job has only one frame left.

## Done when

- [ ] A job with no proof for a part leaves it alone.
- [ ] Compare decoded pictures, frame by frame, and test that a known
      bad change is detected.
- [ ] Prove the original project and a retry are unchanged on success,
      cancellation and failure.
- [ ] Report first frame, following frames and peak memory separately
      on CPU and the owner's graphics card.

## Not in this task

Editing, Build acceleration, saved groups and new project settings.

## Proposed ownership

First freeze the proof and planning API. Then split by owner into
reference collection, block creation, picture comparisons and timing.
Only the final integration owner touches the shared queue files. No
piece may enable grouping by default on the strength of the grid alone.
