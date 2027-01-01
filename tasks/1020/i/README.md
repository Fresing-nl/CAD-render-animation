# 1020i – The seams

**For the owner's picture check** · [Progress](PROGRESS.md) · [Task and report](../../1020-the-generated-world-made-really-well.md#1020i--the-seams)

The left picture is the original. The right picture uses the same camera after the change. Open either picture for a larger view.
The first row of each pair is at eye height and the second is 10 m up.

## Street onto bridge

Follow the white lines and the worn asphalt. The black band across the road has gone. Steel edges hold a narrow flexible joint. The rails continue down into the verge.

| Before | After |
| --- | --- |
| ![Street onto bridge, eye height, before](before-bridge-eye.jpg) | ![Street onto bridge, eye height, after](after-bridge-eye.jpg) |
| ![Street onto bridge, 10 m, before](before-bridge-10m.jpg) | ![Street onto bridge, 10 m, after](after-bridge-10m.jpg) |

## Under the deck

Look between the wing walls for the stone slope and drain. The covered ground is dry gravel. The lower road keeps its own level.

| Before | After |
| --- | --- |
| ![Under the deck, eye height, before](before-bank-eye.jpg) | ![Under the deck, eye height, after](after-bank-eye.jpg) |
| ![Under the deck, 10 m, before](before-bank-10m.jpg) | ![Under the deck, 10 m, after](after-bank-10m.jpg) |

## Street into tunnel

The lines, crown and road surface go through the opening. The dark end still stands for the tunnel beyond the mouth.

| Before | After |
| --- | --- |
| ![Street into tunnel, eye height, before](before-tunnel-eye.jpg) | ![Street into tunnel, eye height, after](after-tunnel-eye.jpg) |
| ![Street into tunnel, 10 m, before](before-tunnel-10m.jpg) | ![Street into tunnel, 10 m, after](after-tunnel-10m.jpg) |

## Quay into bank

At the open end the wall turns back into the bank. Two adjoining walls share the end.

| Before | After |
| --- | --- |
| ![Quay into bank, eye height, before](before-quay-eye.jpg) | ![Quay into bank, eye height, after](after-quay-eye.jpg) |
| ![Quay into bank, 10 m, before](before-quay-10m.jpg) | ![Quay into bank, 10 m, after](after-quay-10m.jpg) |

## Planks onto quay

The planks meet the bevel at the top. The yellow kerb stops on either side of the landing.

| Before | After |
| --- | --- |
| ![Planks onto quay, eye height, before](before-jetty-eye.jpg) | ![Planks onto quay, eye height, after](after-jetty-eye.jpg) |
| ![Planks onto quay, 10 m, before](before-jetty-10m.jpg) | ![Planks onto quay, 10 m, after](after-jetty-10m.jpg) |

## Retaining wall

Look along the low side of the bank. The footing goes below the lower ground and the top follows the higher side.

| Before | After |
| --- | --- |
| ![Retaining wall, eye height, before](before-wall-eye.jpg) | ![Retaining wall, eye height, after](after-wall-eye.jpg) |
| ![Retaining wall, 10 m, before](before-wall-10m.jpg) | ![Retaining wall, 10 m, after](after-wall-10m.jpg) |

## Paving into grass

A narrow strip of gravel replaces part of the grass beside the paved yard. This is paint on the same ground.

| Before | After |
| --- | --- |
| ![Paving into grass, eye height, before](before-yard-eye.jpg) | ![Paving into grass, eye height, after](after-yard-eye.jpg) |
| ![Paving into grass, 10 m, before](before-yard-10m.jpg) | ![Paving into grass, 10 m, after](after-yard-10m.jpg) |

## Ground beyond the square

Follow the track beyond the square. The first 25 cm carry the last slope and paint. The ground further out gradually takes over. The longer routes belong to 1020h.

| Before | After |
| --- | --- |
| ![Ground beyond the square, eye height, before](before-edge-eye.jpg) | ![Ground beyond the square, eye height, after](after-edge-eye.jpg) |
| ![Ground beyond the square, 10 m, before](before-edge-10m.jpg) | ![Ground beyond the square, 10 m, after](after-edge-10m.jpg) |

## How the pictures were made

These are invented places in Blender 5.2.3, rendered with Cycles. The structures and street ribbons use the app's meshes and materials. The ground shows its actual paint weights in a simple palette. A small stone texture shows the gravel in the yard. Water is a level sheet. The sky, lighting and surroundings are simplified to keep the joins visible. Both bank pictures use the same extra light under the deck.

Run [views.py](views.py) from the root of each checkout with the project's bpy Python. Use the script from this branch in both cases. The original checkout is `a62dacbaf`. The output folder is the first argument. For one group add `bridge`, `bank`, `tunnel`, `quay`, `yard` or `edge`. The quay group includes the jetty and the yard group includes the wall.
