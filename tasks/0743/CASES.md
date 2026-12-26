## The prototype's cases (tasks/0743/proto/cases.py, played time)

### 1. A plain afternoon: 2 h in one window, a 10-min coffee break in the middle
  project 'Pump skid video' (new); counted 2 h 00; month file 560 bytes, 124 writes
  - OK: 2 h 00 – the 10-min break is not counted (gap over 2 min)

### 2. The file renamed in Explorer, then opened again
  with the key in the file: found 'Pump skid video' by key in the file; question: none
  - OK: same project, nothing asked
  an older file with no key, renamed: found by name 'pump skid video'
  - OK: found by its base name ('pump skid video')
  renamed to a name with nothing in common ('PSV.blend', no key): new – the window lists it as 'Psv' under 'New – is this one of yours?'
  - OK: a new project is made (it cannot be guessed); the user merges it with one click

### 3. Save as: a new version of the same job, and a copy as the start of another job
  - OK: v2 -> v3 (same base name): same project, nothing asked
  Save as 'Hoist frame video.blend' (the key comes along): key in the file; asks: "'Hoist frame video.blend' looks like a copy of 'Pump skid video v2.blend'. Is it still 'Pump skid video', or a new project? (Counted to 'Pump skid video' until you say.)"
  - OK: counted to the old project until answered, and asked once
  answered 'a new project': Pump skid video 0 h 30, Hoist frame video 1 h 00
  - OK: the hour since the Save as moved to the new project

### 4. Work before the first save
  imported, worked 45 min, then saved as 'Test gantry.blend': project 'Test gantry', 1 h 15
  - OK: the 45 min before the save stay with it
  never saved: 20 min stay under 'Not saved yet' (the window offers 'Add to project…')
  - OK: not lost

### 5. Two app windows at once (no double hours)
  switching between two projects for an hour: Pump skid 0 h 30, Test gantry 0 h 30, together 1 h 00 (each window on its own, as 0181's clock adds it: 1 h 02)
  - OK: together exactly the hour
  one project in two windows, switching every 40 s for an hour: 1 h 00
  - OK: counted once

### 6. Past midnight, and the night the clocks go forward
  23:00 – 01:30: Friday 1 h 00, Saturday 1 h 30 (the month files: ['2026-12.jsonl'])
  - OK: split at midnight, local time
  28 Mar 2027 01:00 – 04:00 on the clock (02:00 jumps to 03:00): 2 h 00
  - OK: 2 h 00, not 3: times are kept as moments, days by local time

### 7. The PC asleep, and the clock set back by the time sync
  1 h, the PC sleeps from 17:00 to 08:00, then 30 min: 1 h 30
  - OK: the night is not counted
  the clock goes 40 s back at 10:20: 0 h 40 (no negative time, at most the 40 s twice)
  - OK: about 40 min

### 8. A crash (or the power goes) – what is lost at most
  47 min 30 s of work, then a crash: the next start recovers 1 open span, 0 h 47 kept, 30 s lost (the checkpoint is every 60 s)
  - OK: at most one checkpoint lost
  - OK: a line cut off in the middle is skipped, the rest reads

### 9. A long render while he works in another program
  own 0 h 30 (setting up), PC 5 h 30 busy; the overnight draft ran 13 h on the clock but 3 h busy; per finished second of video: own 0.7 min, PC 7.3 min
  - OK: his hours are only his own (no input = not his time)
  - OK: the PC's hours apart, the sleep left out (busy, not clock)

### 10. Typed hours, a timer, and a correction that keeps both numbers
  Looks: measured 1 h 40, set to 1 h 00; CAD typed 2 h 00
  - OK: both numbers kept

### 11. Two app windows and the renderer writing at the same moment (three real processes)
  3 x 400 lines appended at once in 0.06 s: 1200 lines read back, 1200 different
  - OK: none lost, none broken (one lock file)

### 12. Cost: a mark, the file over a year
  a mark (one mouse move, nothing to write): 2.8 µs in plain Python on this machine (the app takes at most one a second, 0181's PRESENCE_SECONDS)
  - OK: well under a millisecond

22 OK, 0 FAIL
