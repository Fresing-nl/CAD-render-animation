# 1044a – A changed model keeps its motion

## Design

The worker owns the branch, the model update, its checks and the guide. Match picked geometry in the part's own coordinates, then carry its axis through the new CAD placement. Check doubtful matches in the update report. Reuse the report for the other motion checks and actions.

An independent tester owns only scratch probes outside the checkout. Change a generic assembly in unexpected ways and check actual motion and warnings through the update. No edits to the branch.
