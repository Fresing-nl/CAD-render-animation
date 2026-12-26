# 0789 – The machine: three shopping lists, steps, renting

All prices are **euro without VAT**, read on **22 Dec 2026** unless a line says otherwise. Three kinds, marked:
**[read]** = on the shop's own page · **[lead]** = seen by the lead on 22 Dec · **[search]** = only in a search result,
often in dollars (1 € = $1.163, the rate in an eBay price of that day). Not readable from here: Renewtech (robot
check), eBay (refuses), Tweakers (cannot be allowed). Prices move fast this year: read them again on the day of buying.

## What costs what

| Part | Price | Where |
| --- | --- | --- |
| **Processor** EPYC 7443, 24 cores (2.85 – 4.0 GHz) | €420 (62 in stock) · €325 | [Servershop24](https://www.servershop24.de/amd-epyc-7443-cpu/a-136349/) (delivers to NL) · [Creoserver](https://creoserver.com/en/refurbished-server-parts/cpu-processor/amd-epyc-series-448) [read] |
| EPYC 7513, 32 cores (2.6 – 3.65 GHz) | €672 (18) | [Servershop24](https://www.servershop24.de/amd-epyc-7513-cpu/a-133908/) [read] |
| EPYC 7763, 64 cores (2.45 – 3.5 GHz) | €1,519 · €2,195 | renewtech.nl [lead] · [Creoserver](https://creoserver.com/en/refurbished-server-parts/cpu-processor/amd-epyc-series-448) [read] |
| older generation (7002): 7452, 32 cores · 7742, 64 cores | €294 (19) · €875 | [Servershop24](https://www.servershop24.de/amd-epyc-7452-cpu/a-134199/) · [Creoserver](https://creoserver.com/en/refurbished-server-parts/cpu-processor/amd-epyc-series-448) [read] |
| **Memory** DDR4 registered, 16 GB: 2666 · 3200 | €95 · €168 – 180 | [Serverzaak](https://www.serverzaak.nl/default/componenten/ram-geheugen.html) · [Servershop24](https://www.servershop24.de/komponenten/arbeitsspeicher/ddr4/pc4-3200/16gb/) [read] |
| 32 GB: 2666 · 3200 | €240 · €330 – 336 | the same [read] |
| 64 GB: 2666 · 3200 | €441 (314) · €540 | [Servershop24](https://www.servershop24.de/komponenten/arbeitsspeicher/ddr4/pc4-2666/64gb/) [read] · serverzaak.nl [lead] |
| **Board**, two processors: Supermicro H12DSi-N6 | ~€950 ($1,103, from China) | eBay [lead]; no Dutch or German shop had one |
| Board, one processor: ASRock Rack ROMED8-2T · Supermicro H12SSL-i | €1,041 in stock · €568 on demand | [smicro.eu](https://smicro.eu/asrock-romed8-nl-1) · [smicro.eu](https://smicro.eu/supermicro-mbd-h12ssl-i-b-1) [search, no date] |
| **Base set:** case with 11 slots for big boards €157 · power supply 1600 W ~€335 · fast disk 2 TB ~€315 · cooler ~€95 · fans, cables ~€50 | **~€950** | [LDLC](https://www.ldlc.com/en/product/PB00733926.html), others from US prices [search] – the least certain line |

Memory at 2666 works on these boards and costs about half per GB in small modules; it is ~17 % slower to read than
3200 (from the numbers; the effect on our tests is 0788's question). The processor reads eight modules at once: always
fill eight places per processor.

## Graphics cards – the surprise of this study

Blender's own score (median of users' runs, Blender 5.x: [sourceit](https://sourceit.com.sg/blogs/news/rtx-5090-blender-rendering),
[turna](https://geturna.com/en/blender-benchmarks), [renderjuice](https://www.renderjuice.com/gpus/rtx-3080-for-blender)) [search].
Private sellers charge no VAT, so there is none to get back; from a shop there is.

| Card | Memory | Price for a company | Score | Score per € | € per GB | Power |
| --- | --- | --- | --- | --- | --- | --- |
| **RTX 3080 used, dealer** | 10 GB | [**€378**](https://www.servershop24.de/lenovo-msi-rtx-3080-grafikkarte/a-136767/) (66 in stock, two slots wide) [read] | ~4,200 | **11.1** | 38 | 320 W |
| **RTX 5070 Ti new** | 16 GB | ~€1,280 – 1,400 ([€1,549 – 1,699 with VAT](https://www.marktplaats.nl/q/rtx+5070+ti/)) [read] | ~7,740 | 5.7 | 84 | 300 W |
| RTX 5080 new | 16 GB | ~€1,650 – 1,820 ([€1,999 – 2,199](https://www.marktplaats.nl/q/rtx+5080/)) [read] | ~9,150 | 5.3 | 108 | 360 W |
| RTX 4090 used | 24 GB | [~€2,800 – 3,000](https://www.marktplaats.nl/q/rtx+4090/) [read] | ~11,550 | 4.0 | 121 | 450 W |
| RTX 3090 used, private | 24 GB | [~€1,350 – 1,600](https://www.marktplaats.nl/q/rtx+3090/) [read] | ~5,090 | 3.5 | 60 | 350 W |
| RTX 5090 new | 32 GB | ~€6,200 – 6,600 ([€7,499 – 7,999](https://www.marktplaats.nl/q/rtx+5090/)) [read] | ~16,100 | 2.5 | 200 | 575 W |
| RTX PRO 4500 new | 32 GB | ~€3,760 ([$4,376](https://www.maxmybuild.com/graphics-cards/rtx-pro-4500-blackwell)) [search] | ~8,480 | 2.3 | 118 | 200 W |

- **A used RTX 3090 is no longer the bargain.** A new 5070 Ti costs about the same without VAT, is ~1.5 x as fast and
  has a warranty. The 3090's one advantage is 24 GB.
- **The used 3080 is by far the most speed per euro** – if 10 GB is enough. Study 0465 *expected* 1.2 – 2 GB for a whole
  ship's shapes; pictures on materials, 360° photos and 4K come on top. **Nobody has measured it on a real project.**
- **Measure before buying:** on the work PC, render the heaviest project at Final. While it renders: Ctrl+Shift+Esc →
  Performance → GPU → read "Dedicated GPU memory". Under ~8 GB: a 3080 will do. Under ~13 GB: a 5070 Ti. Above: 24 GB.

## Three lists

| | **A · about €3,500** | **B · about €5,500** | **C · about €8,000** |
| --- | --- | --- | --- |
| Board, two places | 950 | 950 | 950 |
| Processors | 1 x 7443 (24 cores): 420 | 2 x 7513 (64 cores): 1,344 | 2 x 7513 (64 cores): 1,344 |
| Memory (16 GB, 2666) | 8 = 128 GB: 760 | 16 = 256 GB: 1,520 | 16 = 256 GB: 1,520 |
| Base set (+ second cooler) | 950 | 1,045 | 1,045 |
| Cards | 1 x 3080: 378 | 2 x 3080: 756 | 1 x 3080 + 2 x 5070 Ti: 3,078 |
| **Total** | **€3,458** | **€5,615** | **€7,937** |
| Render speed, all cards (work PC with a 3090 = 1) | 0.8 | 1.65 | 3.9 |
| Biggest scene | 10 GB | 10 GB | 16 GB |
| Power while rendering · electricity | ~0.65 kW · €0.18 / hour | ~1.25 kW · €0.35 | ~1.55 kW · €0.43 |

Used: processors, memory, board, 3080. New: 5070 Ti, case, power supply, disk. Electricity:
[€0.34 per kWh with VAT](https://www.consumentenbond.nl/energie-vergelijken/kwh-prijs) = €0.28 without; the kW are the
makers' maximum numbers added up, not measured. Doing nothing all year costs too: ~150 W (estimate) is ~€370 a year.
Not in the lists: shipping, a spare disk, hours of building.

**Later steps, from today's prices**

| Step | Price | Note |
| --- | --- | --- |
| A: second 7443 + cooler + 8 x 16 GB | €1,275 | 48 cores, 256 GB; the same model as the first |
| A or B: another 3080 | €378 | up to three side by side |
| any: a 5070 Ti · a used 3090 | ~€1,350 · ~€1,450 | mind the width, below |
| B or C: 512 GB instead of 256 | ~€3,840 | all 16 modules replaced by 32 GB ones – the weak side of filling all places at the start |

## All at once or in steps?

- **Nobody gives a set discount.** No shop page showed one; one eBay seller gives 6 % from four pieces. In steps
  costs the same as at once: A + its second processor = €4,733 either way.
- **From 64 cores with 256 GB the two-processor start wins.** 2 x 7513 with 16 small modules and two coolers:
  **€3,054**. 1 x 7763 with 8 big modules and one cooler: **€3,534**. Same cores, same memory, €480 less, and the whole board
  is awake. Up to 32 cores and 128 GB, one processor first saves ~€1,530 now.
- **In a year:** memory and cards will probably not be cheaper. Memory contract prices still rose
  [10 – 15 % this quarter](https://www.trendforce.com/presscenter/news/20260930-13258.html) and supply is expected to stay
  tight in 2027 [search]; a used 3090 went from [€929 (year's average) to €1,429 (Nov)](https://bestvaluegpu.com/en-eu/history/new-and-used-rtx-3090-price-history-and-specs/).
  Processors are plentiful and may well drop (my expectation, no source). So: **buy memory now, a processor can wait.**
- **Complete refurbished servers are dearer and do not take the cards.** HPE DL385 Gen10 Plus v2 with 2 x 7513 and only
  32 GB: [€4,622](https://www.servershop24.de/server/hpe/dl-serie/dl385/gen10-plus-v2/8x-2-5-sff-gehaeuse/) [read];
  loose parts to the same level: ~€3,530. It is a flat rack case (two units high): cards with their own fans do not fit, and it is
  loud. With 2 x 7713 (128 cores) €5,798: worth a look only if 0788 wants many cores and no cards.
- **A used tower on Marktplaats** ([€3,950](https://www.marktplaats.nl/v/computers-en-software/desktop-pc-s/m2471069926-dual-epyc-tower-128-vcores-256g-ram-nvme),
  private, collect only): 2 x 7601 (64 cores), 256 GB, disk, 1000 W, no card. Complete, but its processors are two
  generations older than the 7513 and it takes a bigger power supply for two cards. Not recommended.

## Things to know before buying

- **Dead until the second processor is in:** 8 of the 16 memory places, and the card slots wired to it. Which slots
  those are is in the board manual's block diagram (Figure 1-4) – I could not open it. **Check it first**; list A needs
  a wide slot on processor 1.
- **Processors locked to a brand** (Dell, Lenovo, HPE) are cheap for a reason: a fuse in the chip ties it
  [for good](https://www.servethehome.com/amd-psb-vendor-locks-epyc-cpus-for-enhanced-security-at-a-cost/) to that
  brand's boards. On a Supermicro or ASRock board they do not start. "P" models (7443P) work only alone.
- **Width.** The board has three wide slots, two places apart: three cards fit only when each is **at most two slots
  thick**. The 3080 above is. A 3090 with its own fans is usually close to three: two fit, a third only
  on a riser cable. Of the 5070 Ti many are 2.5 slots: for list C pick a two-slot one, or hang one on a riser.
  With one processor on the ROMED8-2T (seven wide slots) and an 11-slot case, three thick cards fit on paper, without air
  between them.
- **Cooling and noise.** Cards side by side warm each other. Limit each to ~80 % power (small loss
  of speed) and put strong fans in front. Expect the sound of two or three gaming PCs under load and the heat of a small electric
  heater (~1.5 kW): not a room to work in. Not measured.
- **Power supply:** 1600 W carries B (~1,150 W of parts) and C (~1,420 W) – C only with the cards limited. Three 3090s and two
  processors (~1,550 W, with short peaks above) are too much for it.

## Renting instead

[RunPod, 22 Dec](https://www.runpod.io/pricing) per hour: A5000 $0.27 · 3090 $0.50 · 4090 $0.89 · 5090 $1.39 [read].

- One 5070 Ti's work on a rented 4090 costs ~€0.51 an hour; the own card's electricity ~€0.09. The card earns itself back
  after **~3,200 render hours** (4 – 5 months day and night). For a few big renders a year renting is far cheaper.
- But then a private model sits on somebody else's computer, and every start sends the project and sets up the app. So:
  rent only for models that may leave the house. The reason to own is privacy and always being ready, not the price.
