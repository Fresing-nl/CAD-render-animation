# A garden on each side of the house

Forty invented Dutch addresses, twenty on each side of the road. Each has a front and a back garden. One call to [street](../../../fresing_render/core/garden_life.py) plans all 80 gardens and the container yard at the east end. The cameras are 1.65 m above the ground. All four views use the same scene.

## Along the fronts

The path leads from the glazed door to the gate. Each pair of neighbours has one dividing fence.

![Looking along the front gardens](street.jpg)

## From a back door

![Looking down the garden towards the back gate](garden.jpg)

## From a rear gate

![Looking back at the house](back.jpg)

## At the end of the road

![The container yard](yard.jpg)

## How to repeat it

From the repository root with Blender 5.2.3 as a Python module, run
`~/venv/bin/python tasks/1015_page/g/street.py`. Add `--plan` to skip drawing. The script prints placement counts and times.

- Planning took 1.65 s and building the scene took 55.85 s. The four CPU renders took 248, 194, 224 and 122 s in the order shown, with tests running alongside them. The first includes a short pause for timing the planner separately.
- The planner placed 538 garden objects and 26 yard groups before stacking. It returned 164 distinct fence runs, including 80 with gates.
- The [script](street.py) supplies the plots, openings, road, flat ground, trees and repeated picture walls from 1015c. It builds the garden and yard batches with their respective Blender readers and draws the barriers with 1015f at Normal. The household, objects and boundaries come from the plan.
- These are layout checks on level ground. The walls are scenery for the check. The house generator and the app controls are separate work.
