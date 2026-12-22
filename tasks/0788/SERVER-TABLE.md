# 0788 – what a server does with 20, 50 and 90 requests a day

A simulation, not a measurement on such a machine: three days of requests, spread over the hours as the runs of 11 – 21 Dec were;
each request = one real run of those days (its tests, their processor time on GitHub, what was really red). Speed of a core: from
the same tests on GitHub's EPYC 7763 against its other processors; the desktop kind from the owner's PC (131 pieces in 77 min).
**± 30 % until a day on a real machine** (the report's plan). More than 24 busy hours a day = it cannot keep up.

**A** = a full run only in the merge train, tasks get nothing · **B** = one full run a task, one more when red, + the train ·
**new** = every request is answered: only the tests that can have changed, likely red ones first, + a full run in the train.
"16c" = 16 cores; "2x32c" = two processors of 32. Two numbers = half of the requests within · 9 of 10 within.

| Machine | Requests a day | Way | Full answer | First real red | Train | Hours busy a day |
| --- | ---: | --- | --- | --- | --- | ---: |
| EPYC 16c | 20 | A | – | – | 105 min · 3 h | 9.6 |
| EPYC 16c | 20 | B | 5 h · 7 h | 5 h · 7 h | 108 min · 131 min | 19.3 |
| EPYC 16c | 20 | new | 4 h · 8 h | 2 min · 148 min | 109 min · 135 min | 20.3 |
| EPYC 16c | 50 | A | – | – | 4 h · 6 h | 18.2 |
| EPYC 16c | 50 | B | cannot keep up | cannot keep up | 4 h · 8 h | 57.3 |
| EPYC 16c | 50 | new | cannot keep up | 34 min · 14 h | 115 min · 5 h | 51.6 |
| EPYC 16c | 90 | A | – | – | cannot keep up | 40.9 |
| EPYC 16c | 90 | B | cannot keep up | cannot keep up | cannot keep up | 115.2 |
| EPYC 16c | 90 | new | cannot keep up | cannot keep up | cannot keep up | 114.0 |
| fast 16c (9950X) | 20 | A | – | – | 51 min · 59 min | 4.6 |
| fast 16c (9950X) | 20 | B | 54 min · 162 min | 69 min · 135 min | 51 min · 62 min | 9.3 |
| fast 16c (9950X) | 20 | new | 49 min · 127 min | < 1 min · 66 min | 52 min · 61 min | 9.7 |
| fast 16c (9950X) | 50 | A | – | – | 55 min · 127 min | 8.7 |
| fast 16c (9950X) | 50 | B | cannot keep up | cannot keep up | 65 min · 103 min | 27.5 |
| fast 16c (9950X) | 50 | new | 4 h · 10 h | 4 min · 143 min | 53 min · 127 min | 24.7 |
| fast 16c (9950X) | 90 | A | – | – | 4 h · 8 h | 19.6 |
| fast 16c (9950X) | 90 | B | cannot keep up | cannot keep up | 69 min · 144 min | 55.3 |
| fast 16c (9950X) | 90 | new | cannot keep up | cannot keep up | 125 min · 5 h | 54.7 |
| EPYC 24c | 20 | A | – | – | 69 min · 84 min | 6.4 |
| EPYC 24c | 20 | B | 137 min · 4 h | 146 min · 3 h | 70 min · 86 min | 12.7 |
| EPYC 24c | 20 | new | 87 min · 4 h | 2 min · 96 min | 72 min · 87 min | 13.2 |
| EPYC 24c | 50 | A | – | – | 106 min · 3 h | 12.0 |
| EPYC 24c | 50 | B | cannot keep up | cannot keep up | 130 min · 4 h | 37.8 |
| EPYC 24c | 50 | new | cannot keep up | 7 min · 5 h | 73 min · 3 h | 33.9 |
| EPYC 24c | 90 | A | – | – | cannot keep up | 26.9 |
| EPYC 24c | 90 | B | cannot keep up | cannot keep up | 148 min · 5 h | 75.9 |
| EPYC 24c | 90 | new | cannot keep up | cannot keep up | 4 h · 10 h | 74.8 |
| EPYC 32c | 20 | A | – | – | 53 min · 62 min | 4.9 |
| EPYC 32c | 20 | B | 61 min · 169 min | 49 min · 142 min | 54 min · 67 min | 9.8 |
| EPYC 32c | 20 | new | 52 min · 147 min | 2 min · 70 min | 55 min · 66 min | 10.1 |
| EPYC 32c | 50 | A | – | – | 58 min · 133 min | 9.2 |
| EPYC 32c | 50 | B | cannot keep up | cannot keep up | 72 min · 114 min | 29.0 |
| EPYC 32c | 50 | new | 5 h · 11 h | 6 min · 157 min | 56 min · 134 min | 26.0 |
| EPYC 32c | 90 | A | – | – | 5 h · 9 h | 20.7 |
| EPYC 32c | 90 | B | cannot keep up | cannot keep up | 74 min · 157 min | 58.3 |
| EPYC 32c | 90 | new | cannot keep up | cannot keep up | 132 min · 5 h | 57.5 |
| EPYC 2x24c | 20 | A | – | – | 34 min · 37 min | 3.2 |
| EPYC 2x24c | 20 | B | 34 min · 103 min | 24 min · 83 min | 35 min · 44 min | 6.4 |
| EPYC 2x24c | 20 | new | 33 min · 72 min | 1 min · 15 min | 36 min · 41 min | 6.5 |
| EPYC 2x24c | 50 | A | – | – | 34 min · 77 min | 6.0 |
| EPYC 2x24c | 50 | B | 171 min · 8 h | 3 h · 8 h | 41 min · 73 min | 19.0 |
| EPYC 2x24c | 50 | new | 81 min · 4 h | 3 min · 69 min | 38 min · 78 min | 16.9 |
| EPYC 2x24c | 90 | A | – | – | 75 min · 3 h | 13.5 |
| EPYC 2x24c | 90 | B | cannot keep up | cannot keep up | 38 min · 67 min | 38.2 |
| EPYC 2x24c | 90 | new | cannot keep up | 125 min · 8 h | 66 min · 107 min | 37.6 |
| EPYC 48c | 20 | A | – | – | 37 min · 40 min | 3.4 |
| EPYC 48c | 20 | B | 37 min · 111 min | 26 min · 90 min | 37 min · 47 min | 6.8 |
| EPYC 48c | 20 | new | 35 min · 80 min | 1 min · 16 min | 39 min · 44 min | 6.9 |
| EPYC 48c | 50 | A | – | – | 37 min · 84 min | 6.4 |
| EPYC 48c | 50 | B | 3 h · 9 h | 4 h · 9 h | 41 min · 76 min | 20.3 |
| EPYC 48c | 50 | new | 101 min · 6 h | 3 min · 86 min | 41 min · 86 min | 18.0 |
| EPYC 48c | 90 | A | – | – | 90 min · 4 h | 14.4 |
| EPYC 48c | 90 | B | cannot keep up | cannot keep up | 40 min · 77 min | 40.7 |
| EPYC 48c | 90 | new | cannot keep up | 158 min · 9 h | 73 min · 132 min | 40.1 |
| EPYC 64c | 20 | A | – | – | 29 min · 29 min | 2.7 |
| EPYC 64c | 20 | B | 29 min · 82 min | 20 min · 65 min | 32 min · 39 min | 5.3 |
| EPYC 64c | 20 | new | 25 min · 57 min | 1 min · 15 min | 31 min · 34 min | 5.3 |
| EPYC 64c | 50 | A | – | – | 29 min · 61 min | 5.0 |
| EPYC 64c | 50 | B | 116 min · 6 h | 161 min · 6 h | 33 min · 59 min | 15.9 |
| EPYC 64c | 50 | new | 56 min · 161 min | 2 min · 35 min | 33 min · 62 min | 14.0 |
| EPYC 64c | 90 | A | – | – | 48 min · 94 min | 11.3 |
| EPYC 64c | 90 | B | cannot keep up | cannot keep up | 32 min · 49 min | 31.9 |
| EPYC 64c | 90 | new | cannot keep up | 71 min · 5 h | 34 min · 82 min | 31.4 |
| EPYC 2x32c | 20 | A | – | – | 26 min · 26 min | 2.5 |
| EPYC 2x32c | 20 | B | 26 min · 73 min | 18 min · 57 min | 30 min · 34 min | 4.9 |
| EPYC 2x32c | 20 | new | 23 min · 52 min | < 1 min · 14 min | 29 min · 31 min | 4.9 |
| EPYC 2x32c | 50 | A | – | – | 26 min · 54 min | 4.6 |
| EPYC 2x32c | 50 | B | 94 min · 5 h | 130 min · 5 h | 30 min · 53 min | 14.6 |
| EPYC 2x32c | 50 | new | 48 min · 142 min | 2 min · 30 min | 30 min · 53 min | 12.8 |
| EPYC 2x32c | 90 | A | – | – | 38 min · 79 min | 10.4 |
| EPYC 2x32c | 90 | B | cannot keep up | cannot keep up | 30 min · 43 min | 29.4 |
| EPYC 2x32c | 90 | new | cannot keep up | 22 min · 4 h | 31 min · 72 min | 28.9 |
| EPYC 2x64c | 20 | A | – | – | 15 min · 15 min | 1.3 |
| EPYC 2x64c | 20 | B | 15 min · 33 min | 9 min · 19 min | 15 min · 19 min | 2.7 |
| EPYC 2x64c | 20 | new | 14 min · 27 min | < 1 min · 10 min | 18 min · 19 min | 2.5 |
| EPYC 2x64c | 50 | A | – | – | 15 min · 22 min | 2.5 |
| EPYC 2x64c | 50 | B | 29 min · 76 min | 28 min · 59 min | 17 min · 30 min | 7.9 |
| EPYC 2x64c | 50 | new | 18 min · 45 min | 1 min · 10 min | 17 min · 20 min | 6.6 |
| EPYC 2x64c | 90 | A | – | – | 15 min · 26 min | 5.7 |
| EPYC 2x64c | 90 | B | 48 min · 97 min | 34 min · 75 min | 18 min · 22 min | 16.0 |
| EPYC 2x64c | 90 | new | 57 min · 163 min | 2 min · 44 min | 18 min · 32 min | 15.4 |

**One request on an idle machine** (minutes)

| Machine | Full run | New way: half within | average | 9 of 10 within |
| --- | ---: | ---: | ---: | ---: |
| PC 9900X 12c | 68 | 43 | 39 | 64 |
| fast 16c (9950X) | 51 | 33 | 30 | 49 |
| EPYC 16c | 105 | 68 | 61 | 100 |
| EPYC 24c | 69 | 45 | 41 | 67 |
| EPYC 2x24c | 34 | 25 | 23 | 35 |
| EPYC 32c | 53 | 36 | 32 | 51 |
| EPYC 48c | 37 | 26 | 24 | 38 |
| EPYC 64c | 29 | 22 | 20 | 30 |
| EPYC 64c low | 22 | 18 | 16 | 24 |
| EPYC 64c high | 38 | 28 | 26 | 39 |
| EPYC 7002 64c | 34 | 26 | 24 | 36 |
| EPYC 2x32c | 26 | 20 | 19 | 28 |
| EPYC 2x64c | 15 | 13 | 13 | 18 |

"64c low / high" = the same machine with the most hopeful and the most careful guess of its speed (the careful one follows a public benchmark).
