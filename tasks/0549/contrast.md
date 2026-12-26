# 0549 – contrast numbers (WCAG 2; ✗ = below the threshold)

## The theme's own grounds and texts

|  | Dark | Light | Mid grey |
| --- | --- | --- | --- |
| ground side panel | #303030 | #B3B3B3 | #727272 |
| ground button | #545454 | #DBDBDB | #989898 |
| ground menu | #181818 | #C0C0C0 | #6C6C6C |
| ground 3D view | #303030 | #646464 | #4A4A4A |
| ground top bar | #181818 | #B3B3B3 | #666666 |
| text | #E6E6E6 | #1A1A1A | #1A1A1A |
| text panel | #E6E6E6 | #1A1A1A | #1A1A1A |
| text 3D view | #E6E6E6 | #000000 | #000000 |
| text menu | #999999 | #4D4D4D | #4D4D4D |

| text on its ground (need 4.5) | Dark | Light | Mid grey |
| --- | --- | --- | --- |
| text on ground button | 6.1 | 12.6 | 6.0 |
| text panel on ground side panel | 10.6 | 8.3 | 3.6 ✗ |
| text 3D view on ground 3D view | 10.6 | 3.5 ✗ | 2.4 ✗ |
| text menu on ground menu | 6.2 | 4.6 | 1.6 ✗ |

## The app colour's shades (core/colours.shades) on each theme

fill = Blender's accent (white text on it, the same in every theme); line = arrows / lines on the side panel (need 3 : 1 against the side panel, 0481a's rows); icon = Make's coloured detail (3 : 1 against the button); base = the 3D highlight (3 : 1 against the 3D view).

| preset | shade | Dark | Light | Mid grey | light variant (same hue) |
| --- | --- | --- | --- | --- | --- |
| Fresing Green | fill #3C8323 – white text | 4.7 | 4.7 | 4.7 | – |
|  | line #91C37F on ground side panel | 6.5 | 1.0 ✗ | 2.4 ✗ | #406931 (3.1) |
|  | icon #75B45E on ground button | 3.0 | 1.8 ✗ | 1.2 ✗ | #52873F (3.1) |
|  | base #479B29 on ground 3D view | 3.8 | 1.7 ✗ | 2.5 ✗ | #6ECF4B (3.0) |
| Blue | fill #1773E3 – white text | 4.6 | 4.6 | 4.6 | – |
|  | line #8BB9F3 on ground side panel | 6.5 | 1.0 ✗ | 2.4 ✗ | #135CB8 (3.1) |
|  | icon #6EA8F0 on ground button | 3.1 | 1.8 ✗ | 1.2 ✗ | #1F79E8 (3.1) |
|  | base #3D8BEB on ground 3D view | 3.8 | 1.7 ✗ | 2.6 ✗ | #90BDF4 (3.0) |
| Violet | fill #8563CD – white text | 4.5 | 4.5 | 4.5 | – |
|  | line #BBA9E3 on ground side panel | 6.2 | 1.0 ✗ | 2.3 ✗ | #6C45C2 (3.1) |
|  | icon #AA93DC on ground button | 2.9 ✗ | 1.9 ✗ | 1.1 ✗ | #8969CE (3.0) |
|  | base #8E6FD1 on ground 3D view | 3.4 | 1.5 ✗ | 2.3 ✗ | #C2B1E6 (3.0) |
| Blender blue | fill #4772B3 – white text | 4.9 | 4.9 | 4.9 | – |
|  | line #91AAD1 on ground side panel | 5.6 | 1.1 ✗ | 2.0 ✗ | #3E6095 (3.0) |
|  | icon #7C9BC9 on ground button | 2.7 ✗ | 2.1 ✗ | 1.0 ✗ | #547DB9 (3.0) |
|  | base #4772B3 on ground 3D view | 2.7 ✗ | 1.2 ✗ | 1.8 ✗ | #A7BCDC (3.1) |

## Meaning colours (core/colours.MEANING) – drawn in the 3D view, some as text in the side panel

| colour | hex | Dark: 3D view | Light: 3D view | Mid grey: 3D view | Dark: side panel | Light: side panel | Mid grey: side panel | light variant for the side panel |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clash red | #FF1408 | 3.4 | 1.5 ✗ | 2.3 ✗ | 3.4 | 1.9 ✗ | 1.2 ✗ | #C00900 (3.1, ΔE 23) |
| warning amber | #FAA826 | 6.7 | 3.0 | 4.5 | 6.7 | 1.1 ✗ | 2.4 ✗ | #845203 (3.1, ΔE 44) |
| error red | #E63836 | 3.1 | 1.4 ✗ | 2.1 ✗ | 3.1 | 2.0 ✗ | 1.1 ✗ | #BD1918 (3.0, ΔE 12) |
| Blender's selection orange | #ED5700 | 3.7 | 1.7 ✗ | 2.5 ✗ | 3.7 | 1.7 ✗ | 1.4 ✗ | #A63D00 (3.0, ΔE 27) |
| picking magenta | #FF1ACC | 3.9 | 1.8 ✗ | 2.6 ✗ | 3.9 | 1.6 ✗ | 1.4 ✗ | #B3008B (3.0, ΔE 28) |
| measuring blue | #1AC7FF | 6.7 | 3.0 | 4.5 | 6.7 | 1.1 ✗ | 2.4 ✗ | #006585 (3.1, ΔE 39) |
| joint arrow yellow | #FFC71A | 8.4 | 3.8 | 5.7 | 8.4 | 1.3 ✗ | 3.1 | #765900 (3.1, ΔE 55) |

## Fixed overlay colours drawn on the 3D view without a box (inventory)

| what | hex | Dark | Light | Mid grey |
| --- | --- | --- | --- | --- |
| hose route line (white 55 %) | #FFFFFF | 13.2 | 5.9 | 8.9 |
| hose via dot grey | #999999 | 4.6 | 2.1 ✗ | 3.1 |
| CoG / set-down text (white) | #FFFFFF | 13.2 | 5.9 | 8.9 |
| person path (yellow) | #FFBF1A | 8.0 | 3.6 | 5.4 |
| joint rider (light green) | #9ED98C | 8.0 | 3.6 | 5.4 |
| weld side A blue | #268CFF | 3.9 | 1.8 ✗ | 2.6 ✗ |
| weld side B orange | #FF8C1A | 5.7 | 2.5 ✗ | 3.8 |
| weld seam green | #33F259 | 8.8 | 3.9 | 5.9 |
| lifting path mark orange | #FF8C0D | 5.7 | 2.5 ✗ | 3.8 |

## Make's icons (core/make_icons INK) and the top bar's Fr mark

| what | hex | Dark | Light | Mid grey |
| --- | --- | --- | --- | --- |
| icon ink on a button | #E1E1E1 | 5.8 | 1.1 ✗ | 2.2 ✗ |
| Fr mark (reversed, near white) on the top bar | #F2F2F2 | 15.9 | 1.9 ✗ | 5.1 |

## Measured in the real app's pixels (shots549.py, test crane, 2560 x 1440)

Ground = the most common pixel of the box; text = the pixel furthest from it (the core of a letter).

| where | dark | light | mid |
| --- | --- | --- | --- |
| side panel hint 'Ctrl+click a title…' | #878787 on #303030: 3.7 ✗ | #676767 on #B3B3B3: 2.7 ✗ | #464646 on #727272: 2.0 ✗ |
| side panel step title '2 Structure' | #E5E5E5 on #272727: 11.9 | #1B1B1B on #999999: 6.0 | #1A1A1A on #616161: 2.8 ✗ |
| left panel hint 'Learn the app on…' | #898989 on #303030: 3.8 ✗ | #676767 on #B3B3B3: 2.7 ✗ | #464646 on #727272: 2.0 ✗ |
| left panel What's next text | #E6E6E6 on #272727: 12.0 | #333333 on #999999: 4.4 ✗ | #333333 on #616161: 2.0 ✗ |
