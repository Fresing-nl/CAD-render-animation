# The lead's answer to 1055b (2 January 2027, 23:00)

The workflow file was looked at: read-only, starts only on this branch or by hand, 10 jobs at once at most, 75 minutes each. Good.

**The third trial (`bd412fb81`, run 53361911491) worked:** ten minutes complete, 192 actions. It is red only because it found
faults (16 errors, 23 stops of more than the limit, memory 1.29 GB up in ten minutes), which is its job.

1. First sort the 16 errors: is the robot's check wrong, or the app? For example "FR lamp eye" after undo and the two "under water"
   objects after going back. Mend the robot where it is the robot.
2. Then start the twenty hours (`[long day] [campaign]`). Do not wait for another word.
3. In the list for mending, memory that keeps growing and every stop of more than 2 seconds come first, then wrong results after undo.
4. A run that finished and found faults should end green with the numbers in its summary; red only when a shift did not finish.
