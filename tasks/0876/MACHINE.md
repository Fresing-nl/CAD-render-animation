# The machine: what renting costs, list B today, room to grow (task 0876a)

Read on **24 Dec 2026**. All prices **without VAT** unless it says so. **[read]** = on the seller's or maker's own page · **[search]** = only in a search
result, often without a date · **[0789]** = from 22 Dec, not read again. 1 € = $1.068 (European Central Bank's rate of 23 Dec [search]; 0789 used 1.163, so its euro prices from
dollars are ~9 % too low). Nothing was rented, bought or ordered.

## 1. Renting for a day

| Machine | Where | Processors | Per hour | 8 hours + disk, with 21 % VAT |
| --- | --- | --- | --- | --- |
| **Amazon c6a.metal** ★ | Frankfurt | 2 x EPYC 7R13 (7003 kind), 96 cores, 384 GB, nobody else on it | **$8.38 = €7.85** (€9.50 with VAT) | **€78** |
| the same | Ireland | same | $7.88 = €7.38 | €73 |
| Amazon c6a.32xlarge | Frankfurt | 64 cores, 256 GB, shared machine | $5.59 = €5.23 | €52 |
| Microsoft D96as_v5 | Netherlands | 48 cores of the same kind, 384 GB | $4.99 = €4.67 | €46 |
| Microsoft HB120rs_v3 | Netherlands | 120 cores of the same kind, more cache, 448 GB | $4.68 = €4.38 | €43 |

[read: [Amazon's price list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/eu-central-1/index.csv), of 24 Dec 01:39;
[Microsoft's](https://prices.azure.com/api/retail/prices)]

- **Why not the cheaper ones:** only the first is a whole machine with two real processors, where 32 + 32 cores can be tried as in list B. The Microsoft ones need
  a script of their own; HB120 has more cache than a 7513, so it would look too good. If Amazon refuses the limit, `FR_TYPE=c6a.32xlarge bash rent.sh start` asks for 128 threads
  instead of 192: enough for the 64- and 32-core steps (the script then takes the cores there are).
- **Free or not?** Nobody can say days ahead whether one is free. The script tries every building in Frankfurt and rents nothing when none is.
  [Spare Cores](https://sparecores.com/server/aws/c6a.metal) lists it as active, start in ~4.5 minutes on average [read]; Amazon itself says up to 20.
- **Days ahead:** a new account may use [5 threads](https://docs.aws.amazon.com/ec2/latest/instancetypes/ec2-instance-quotas.html); 192 are needed and are asked for by the script. The account
  must be on the **paid** plan. New accounts get $100 credit, up to $200 [read].
- **Billing:** per second, only while it runs; the disk also when it is off: 200 GB, fast = ~$55 a month = ~$1.80 a day.

| If … | It costs, without · with VAT |
| --- | --- |
| all goes as planned (5 – 7 hours) | €41 – 57 · €50 – 70 |
| **the clock has to stop it (8 hours, + ~20 minutes to wake up)** | **€70 · €85** |
| it is off but never deleted | €52 · €62 a month |
| the clock fails and nobody looks | €190 · €230 a day |

## 2. List B today

| Part | 22 Dec | 24 Dec | |
| --- | --- | --- | --- |
| 2 x EPYC 7513, 32 cores | 1,344 | **1,344** | same price, still 18 there [read, Servershop24] |
| 16 x 16 GB, 2666 | 1,520 | **1,520** | €94.95 each at [Serverzaak](https://www.serverzaak.nl/default/componenten/ram-geheugen.html); **at Servershop24 the same costs €134** [read] |
| Board H12DSi-N6 | 950 | **~€1,033** | the same $1,103 at today's rate [0789]; **the hard one to get**: no Dutch or German shop and nobody on Marktplaats has one |
| 2 x RTX 3080, 10 GB | 756 | **756** | same, 66 there [read] |
| Case, power supply, disk, 2 coolers, fans | 1,045 | **~1,045** | not read again; the least certain line |
| **Together** | **5,615** | **~€5,700** | |
| with the bigger power supply (below) | | **~€5,770** | advised |

Other prices: 7443 €420 (60) · 7452 €294 (19) · 16 GB 3200 €168 – 180 · 32 GB 2666 €240 · 32 GB 3200 €330 – 336 · 64 GB 2666 €441 · 64 GB 3200 **€840** at Servershop24 (0789 had €540 from Serverzaak;
not on the page I read) · 7763 €2,195, 4 there (Creoserver) · used 3090 on Marktplaats ~€1,450 · new 5070 Ti €1,280 – 1,490 (€1,549 – 1,799 with VAT) [read].
Renewtech, eBay and smicro.eu do not let a program read them.

**Dearer or cheaper?** In two days nothing moved but the dollar. **Order of buying:** the board first (from China: weeks, import duty and VAT on top), then try it, then the rest. The memory
at €95 is the bargain that can end: 16 pieces of one kind.

## 3. Can it grow to 128 cores and more cards?

**Short answer: yes, to 128 cores with two EPYC 7713 (225 W). Not proven with two 7763 (280 W). Three cards, at most two of which must be two slots thick.**

**Processors**
- The board takes ["Dual EPYC 7003/7002, up to 64 cores"](https://www.supermicro.com/en/products/motherboard/H12DSi-N6) each [read]. The page and the
  [manual](https://www.supermicro.com/manuals/motherboard/EPYC7000/MNL-2363.pdf) name **no highest wattage**. Supermicro's own server with this board, the
  [AS-2024S-TR](https://www.supermicro.com/en/products/system/datasheet/as-2024s-tr), allows **up to 240 W** per processor [search]. That is a flat server with small coolers, so it may be the case and not
  the board; but 7513 (200 W) and 7713 (225 W) are inside it and the 7763 (280 W) is not. **Ask Supermicro before ever buying a 7763 for it.**
- **BIOS:** 2.3 or newer only for the kind with extra cache ("X", not ours) [read]. A used board can carry a BIOS from before the 7003 kind: then a 7513 does not start. Ask the seller:
  *"Which BIOS? Was a 7003 processor tested in it?"* The newest one I could read about is [2.7](https://www.thomas-krenn.com/en/wiki/Supermicro_H12DSI-N6/NT6) [read].

**What hangs on which processor** (manual, figure 1-4 and page 11 [read])

| | Processor 1 | Processor 2 |
| --- | --- | --- |
| Wide slots (x16) | **4 and 6** | **2** |
| Narrow slots (x8) | 3 and 5 | 1 |
| Memory places | 8 (P0-A1 … H1) | 8 (P1-A1 … H1) |
| M.2 disk | yes | – |

With one processor: two cards, 8 memory places, the fast disk: all work. Only the third card and the other memory places wait.

**Cards**
- The wide slots 2, 4, 6 are two places apart; slot 1 is at the edge of the board. A card grows towards slot 1. So: **slots 4 and 6: at most two slots thick. Slot 2: three slots thick or
  more**, when the case has free places beyond the board (11 places: yes).
- List B's 3080s are two slots thick: three fit without a riser cable. A 3090 or 5070 Ti of 2.5 – 3 slots goes into slot 2 without a riser; a second thick one needs a riser cable.
- **After three:** the narrow slots are then covered. A fourth card means riser cables from slots 1, 3 or 5 and an open frame or a very big case, and a second power supply.
  A second, cheap computer for card four is simpler. In the plan: count on **three**.
- Slot 6 lies close to the second processor's memory and cooler: **take a cooler of at most ~14 cm wide** (measured in the manual's drawing, not on a board).

**What must carry the full set-up from the start**

| Part | Full set-up: 2 x 7713 + 3 cards of 350 W ≈ 1,650 W | Advice |
| --- | --- | --- |
| Power supply | 1600 W is enough for list B (~1,190 W) and not for this | **2200 W now**, e.g. Seasonic Prime PX-2200, [€475 – 491 with VAT](https://preisvergleich.heise.de/seasonic-prime-px-2200-2200w-atx-3-1-srp-ppx222-a5a22s-prime-px-2200-atx30-a3294338.html?va=b) = ~€405 [search], ~€70 more than 1600 W. It needs two 8-pin processor plugs and enough 8-pin card plugs (three 3080s take 6 – 9): shops contradict each other, check the maker's list |
| Case | Board 30.5 x 33.1 cm, 11 card places | 0789's (~€157): 11 places, coolers to 19.5 cm, cards to 50 cm for the [Phanteks Enthoo Pro 2 Server](https://www.techpowerup.com/311116/phanteks-unveils-enthoo-pro-2-server-edition-full-tower-case) [search] |
| Coolers | 225 W each, later maybe 280 | Arctic Freezer 4U-M: maker says 350 W, made for two-processor boards, 14.5 cm high, [$60 – 65](https://www.phoronix.com/review/arctic-freezer-4u-m) [search]. Supermicro's small ones end at 180 W: not those |

**Two ways to 128 cores**

| | **Way 1 ★: 2 x 32 now, both replaced later** | Way 2: 1 x 64 now, a second later |
| --- | --- | --- |
| Now: processors | 2 x 7513: 1,344 | 1 x 7713: ~1,200 [search, wide spread 1,050 – 1,300] |
| Now: coolers | 190 | 95 |
| Now: 256 GB | 16 x 16 GB: 1,520 | 8 x 32 GB: 1,920 |
| **Now together** | **€3,054** | **€3,215** |
| Works now | 64 cores, all 16 memory places, 3 cards | 64 cores, 8 places, 2 cards; **slower**: 225 W for 64 cores against 400 W, base speed 2.0 against 2.6 GHz |
| Later: to 128 cores | 2 x 7713: 2,400 (minus the sale of the 7513s, perhaps 600) | 1 x 7713 + cooler + 8 x 32 GB: 3,215 |
| **End, 128 cores** | **€5,454 (~4,850 after the sale) with 256 GB** | **€6,430 with 512 GB** |
| End, if 512 GB is needed too | + 3,840 = €9,294 (~7,900 after selling processors and memory) | €6,430 |

- **Way 1 if** it may well stay at 64 cores, or if 256 GB is enough at 128: cheaper, faster from the first day, third card possible.
- **Way 2 only if** you already know that you will want 128 cores **and** 512 GB: then ~€1,500 cheaper.
- The day tells: when c96 is hardly faster than c64, 128 cores bring nothing and way 1 is certain (`WHAT-IT-MEANS.md`).
- Processors get cheaper with age, memory does not at the moment (0789). That speaks for way 1 too: the dear step comes last.
- The sale prices are my guess, half of today's shop price.
