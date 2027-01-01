# 1038c – Five finished tasks in one

**1 Jan · 21:05** Round 3 passed all 210 truck tests in 20 files, the longest 3 min 48 s. The same 210 cases were collected before and after the split. Precheck passed at 175 of 178 jobs. One full run goes to the lead.

**1 Jan · 20:49** Reused the list of choices when checking candidate truck layouts. The first 65 trucks took 14–15 CPU seconds for choices and validation, down from 17–21. All saved texts and messages matched.

**1 Jan · 18:22** All 38 cab configurations passed in Blender. With the cab tilted, all 80 doors stayed on their hinges through Full and back. [Repeat the check](doors.py). No other test failed in the first run. The replacement run is next.

**1 Jan · 18:08** The first run caught a door coming off the cab when switching to Full. Fixed the mounting points. All 242 affected checks and all 60 trucks passed again. Checking the replacement run next.

**1 Jan · 17:39** The two Heavy timings are now 0.341 s and 0.318 s. A real slow operation still shows up. All selected groups passed with the existing expected failures. [The lead’s report](../../1039-new-year-next.md#1038c--five-finished-tasks-in-one--1-january-2027) lists what changed and what CI must still verify.

**1 Jan · 17:18** Checked again on 0.2.756. All 60 Full trucks, nine trips and seven window scripts passed. The guide opened and the contents fit the screen in Chromium. The remaining test groups are running.

**1 Jan · 16:45** Main brought in 0.2.756. Saved ship steps keep number 23. Trains now use 24. The yard leaves room for the scissor lift's rear. All 176 train frame checks and 55 guide checks passed. Repeating the truck and train runs now.

**1 Jan · 16:16** Ten groups of machines in random poses passed. At Near, one boom pipe used to cut through the cylinder. The pipe bends and the hollow walls now keep their shape. The truck, bus and workshop windows passed on Blender 4.3.2. More tests are running.

**1 Jan · 15:46** The yard has two buildings, a fence and a road to the workshop door. The quay and field worked too. The train, ship and bus PC checks passed. The longer test groups are running.

![1036f · Generated yard with workshop and access road](yard.jpg)

**1 Jan · 15:35** The ship came within 4 cm of the quay and turned 178°. All 11 ship window checks passed. The compact telehandler is here too. The yard is rendering next.

![1036d · Compact telehandler with forks](platform.jpg)

**1 Jan · 15:34** All [60 Full trucks](check.py) passed. Five kinds of cab, 22 bodies, 18 loaders. Work, Comfort and Show each got 20 turns.

![1017j · Comfort cab with instruments and switches](cab.jpg)
![1036b · Fire ladder and its supports](fire.jpg)

**1 Jan · 15:33** Nine train trips passed. The wheels stayed within 1.1 mm of the rails sideways and vertically. The six-axle dual locomotive now fits the same triangle limit with both pantographs.

![1036a · Electric locomotive on the joined track](train.jpg)

**1 Jan · 15:21** All 26 cable checks passed in the older Blender window. Dragging moved INLAND from 50.9 m to 58.9 m. The path stayed put.

**1 Jan · 15:16** All five are together. Six truck checks caught and cleared two conflicting loader warnings. The cable and turnout drags, Heavy clock and tow popup passed their focused tests. Checking all five sets and the six-axle locomotive next.

**1 Jan · 15:05** Started from 0.2.755 with Close-up already in. The five branch tips are here. First up is the Full cab.
