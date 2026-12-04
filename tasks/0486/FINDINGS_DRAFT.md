# 0486 findings – written before reading spool.py / paths.py (the brief's order)

F1 Lebus: outer layers sink into the one below – 0.986 d (layer 4) … 0.95 d (layers 7–8) at the default 35° crossover,
   pitch 1.06 d; 0.933 d at 30°, 0.872 d at 20°; along the whole turn, away from the flanges (s2, s4).
F2 Lebus: corners at the crossover zone edges, growing per layer: 5.9° (layer 1) → 22.7° (layer 8), the same at a
   step of d/8 and d/32 (true corners), at phase 0° / 35° of each zone (s3, s4, s6).
F3 Groove pitch below d accepted silently: pitch 0.5 d → turns 0.39 d apart, 82° corners, the drawn rope 17 mm off its
   path, "holds 436.8 m" (2.1 x); 0.9 d → 0.858 d. Pitch wider than the drum (0.45 m on 0.4 m) also no word (s5).
F4 Cable diameter changed after the drum was set up: First layer radius kept (160.3 mm) – a Ø30 rope 4.7 mm into the
   barrel, Ø100 50 mm, Ø300 140 mm; no warning. Read it again then refuses with "No flanges found on both sides …" (s7).
F5 Learn set "A cable on a moving part": after the let-go the cable on the seabed folds into a square hook – 102° over
   0.25 m (≈ 36 mm radius on a 120 mm cable; 0248 promises ≥ the smallest bend, 10 x Ø = 1.2 m), frames 270 → end (s10–s12).
F6 False Build warning "Build replaced your own change to the keys of joint 'Cable Lift wire'" after only switching
   Vessel motion on or changing its Strength (frame 1 too); a re-Build with nothing changed gives none (s11).
F7 First layer radius 1 mm accepted: 17 layers, turns 0.79 d apart, 2.6 s window stop (brief: ≤ 2 s) (s5).
F8 Fleet warning −1° accepted: red "Fleet angle 0.0° … (more than 0.0°)" on a drum with a level wind (s5).
F9 Carousel: at every layer change (the climb at core / rim) the turns come to 0.894 d (s14).
F10 A drum setting changed while the built animation plays (Grooves): the build is taken off silently – the drum stops,
   the message line still says "'Spooling': 8.0 s, 201 frames" (ra_undo).
Worked: fleet ease 0 … ±3° (≤ 1.9° beyond the curve's own turn), sea calm → Bft 12 (≤ 0.04 m/frame beyond the horn),
   undo / redo / save-reopen / model update (0.0005 mm), runs empty / overfills messages, frame cost.
