"""The axle sets (task 0883a). Every number is read from Volvo Trucks' model range sheets, 25 Dec 2026:
``https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/<sheet>_gbr_eng.pdf`` – wheelbases, frame behind the last axle, own weight on the
front and the rear axles, gross weight "by design". Distances between axles follow from the same sheets: overall length less wheelbase less
the frame behind = the front + 1.37 m a further rear axle; two steered axles stand 1.995 m apart (from the "theoretical wheelbase").

Task 0896b: the sets with more driven axles, and four axles with a fifth wheel (``tasks/0896/REF-axles.md`` has every number and link). They have the
weight 0: to be chosen, not drawn at random. 8 x 6: Volvo's sheet does not say which of the two front axles is driven; here it is the second,
behind the gearbox. 8 x 8: weights and wheelbase of a Mercedes Arocs, gross weight of a MAN TGS, from search results – their sheets could not
be opened. 10 x 8: built to order only, no sheet: the 8 x 8 with the third rear axle of the 10 x 4 (an estimate).
"""
from __future__ import annotations

from ..truck_frame import Axles

D, TAG = (0.0, True, False, True, False), -1.37                       # the first driven axle; the next one behind it

MODULES = (
    Axles("4x2", "4 x 2", weight=9, wheelbase=(3.4, 6.7), tractor=(3.5, 3.95), overhang=(.795, .56, 3.75), kerb=(4.66, 1.95), rated=21.0, source="fm42r3a, fm42r3l, fm42t3a, fm42te"),
    Axles("4x4", "4 x 4", weight=1, front_driven=True, wheelbase=(3.7, 4.9), tractor=(3.7, 3.8), overhang=(.80, .56, 2.7), kerb=(5.23, 2.25), rated=21.0, source="fmx44r3l, fmx44t3l"),
    Axles("6x2", "6 x 2, trailing axle", weight=5, rear=(D, (TAG, False, False, False, True)), wheelbase=(3.5, 6.0), tractor=(3.0, 3.9), overhang=(.825, .56, 3.33), kerb=(4.66, 3.09), rated=27.0, source="fm62rt3a, fm62tt3a"),
    Axles("6x2_steered", "6 x 2, steered trailing axle", weight=4, rear=(D, (TAG, False, True, False, True)), wheelbase=(3.5, 6.0), tractor=(3.0, 3.9), overhang=(.825, .56, 3.33), kerb=(4.66, 3.19), rated=27.0, source="fm62rt3a (TA-HYSB2)"),
    Axles("6x2_pusher", "6 x 2, lifting axle in front", weight=2, rear=((-TAG, False, True, False, True), D), wheelbase=(3.8, 5.6), tractor=(3.8, 4.1), overhang=(.795, .85, 3.3), kerb=(4.70, 2.80), rated=24.0, source="fm62rp3a, fm62tp3a"),
    Axles("6x4", "6 x 4", weight=5, rear=(D, (TAG, True, False, True, False)), wheelbase=(3.4, 5.6), tractor=(3.0, 3.9), overhang=(.825, .70, 3.23), kerb=(4.80, 3.52), rated=29.0, source="fm64r3a, fmx64r3l, fm64t3a"),
    Axles("6x6", "6 x 6", weight=.5, front_driven=True, rear=(D, (TAG, True, False, True, False)), wheelbase=(3.6, 4.6), overhang=(.825, .56, 2.53), kerb=(5.40, 3.95), rated=29.0, source="fmx66r3l"),
    Axles("8x2", "8 x 2", weight=1, front=(0.0, -1.995), rear=(D, (TAG, False, False, False, True)), wheelbase=(5.1, 6.0), overhang=(.825, .56, 3.33), kerb=(6.71, 2.32), rated=35.0, source="fm82rf3a"),
    Axles("8x4", "8 x 4, two steered axles", weight=4, front=(0.0, -1.995), rear=(D, (TAG, True, False, True, False)), wheelbase=(5.1, 6.2), short=4.25, overhang=(.715, .56, 3.33), kerb=(6.81, 2.73), rated=37.0, tractor=(4.3, 4.3), source="fmx84rf3l, fh84rf6l; with a fifth wheel fh84tf6ha (Australia)"),
    Axles("8x4_three", "8 x 4, three axles at the rear", weight=2, rear=(D, (TAG, True, False, True, False), (2 * TAG, False, True, False, True)), wheelbase=(3.7, 5.2), overhang=(.845, .55, 2.25), kerb=(4.97, 4.73), rated=36.0, source="fmx84rt3a, fm84rte"),
    Axles("10x4", "10 x 4", weight=1, front=(0.0, -1.995), rear=(D, (TAG, True, False, True, False), (2 * TAG, False, True, False, True)), wheelbase=(4.3, 6.0), overhang=(.845, .62, 2.7), kerb=(7.02, 4.10), rated=43.0, source="fmx104rft3a"),
    Axles("8x4_pusher", "8 x 4, lifting axle in front", weight=0, rear=((-TAG, False, True, False, True), D, (TAG, True, False, True, False)), wheelbase=(3.6, 5.6), tractor=(3.6, 3.9), overhang=(.825, .70, 3.23), kerb=(5.33, 4.55), rated=36.0, source="fh84tp3a"),
    Axles("8x6", "8 x 6", weight=0, front=(0.0, -1.995), front_driven=(False, True), rear=(D, (TAG, True, False, True, False)), wheelbase=(4.6, 5.6), overhang=(.825, .56, 3.225), kerb=(7.68, 3.36), rated=37.0, source="fmx86rf3l"),
    Axles("8x8", "8 x 8", weight=0, front=(0.0, -1.995), front_driven=True, rear=(D, (TAG, True, False, True, False)), wheelbase=(4.45, 5.6), overhang=(.825, .56, 3.0), kerb=(8.25, 4.36), rated=41.0, source="Mercedes-Benz Arocs 4148 AK 8x8/4, MAN TGS 41 8x8 (search results)"),
    Axles("10x8", "10 x 8", weight=0, front=(0.0, -1.995), front_driven=True, rear=(D, (TAG, True, False, True, False), (2 * TAG, False, True, False, True)), wheelbase=(4.45, 5.6), overhang=(.845, .62, 2.7), kerb=(8.45, 5.75), rated=43.0, source="estimate"),
)
