"""The functions of the family "queue" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import fn

# ----- 7 Render queue -----
fn(id="queue.output_time_test", order=2470, short="Output time test", title="Time test for the Turntable and Product video",
   family="queue", panel="FRESING_PT_turntable", button="fresing.output_time_test", text="Time test:",
   guide="queue-time-test", since="0.2.426",
   workspaces=("product", "education"))                # task 0566: the same test as the Video box's
fn(id="queue.still", order=2480, task_ws=('sales', 'animator', 'video', 'houses'), title="Render queue: a picture", family="queue", panel="FRESING_PT_queue",
   button="fresing.queue_add", guide="queue", tour=("queue",), pccheck=("queue.frame_shown",), lesson="crane:14", since="0.2.12",
   changed="0.2.322")                                  # task 0445: says where it went, quality + size + time left per row
fn(id="queue.video", order=2490, task_ws=('sales', 'animator', 'video'), title="Render queue: a video", family="queue", panel="FRESING_PT_queue",
   button="fresing.queue_add", guide="queue", tour=("queue",),
   pccheck=("queue.video", "queue.video_whole", "queue.eevee", "queue.words"), lesson="film:12", since="0.2.0",
   changed="0.2.670")                                     # task 0852g: its first picture and its time in the row
fn(id="queue.time_test", order=2500, task_ws=('animator', 'video'), title="Time test", family="queue", panel="FRESING_PT_queue", button="fresing.queue_add",
   text="Time test:", guide="queue", pccheck=("queue.time_test",), since="0.2.4",
   changed="0.2.670")                                     # task 0513: times only the piece From – to; 0559: progress, Stop;
#                                                        0852g: a rough time first
fn(id="queue.each_weather", order=2570, task_ws=('sales',), short="Each weather", title="Queue a picture in each weather",
   family="queue", panel="FRESING_PT_weather", button="fresing.queue_weathers", guide="each-weather",
   tour=("eachweather",), pccheck=("scene.sales",), since="0.2.443", workspaces=("offshore", "education"))
fn(id="queue.time_first", order=2590, task_ws=('sales', 'quick', 'animator', 'video'), short="Time first", title="Every Make says its time first; a long one asks Start / Make it smaller / Cancel",
   family="queue", panel="FRESING_PT_make", button="fresing.make_smaller", guide="time-first", since="0.2.371")
fn(id="queue.start_later", order=2600, task_ws=('animator', 'video'), short="Start later", title="Start the queue later", family="queue", panel="FRESING_PT_queue",
   button="fresing.queue_start_later", guide="queue", tour=("startlater",), since="0.2.49",
   changed="0.2.322")                                  # task 0445: Start now says the plan goes; a video can join it
# task 0515 (user tests V9): one queue for the PC – every project's jobs, the later start kept
fn(id="queue.one_queue", order=2610, short="One queue", title="One render queue for the PC: every project's jobs, one start at 22:00",
   family="queue", panel="FRESING_PT_queue", button="fresing.queue_move", guide="queue-pc", tour=("queue",),
   pccheck=("queue.one_queue",), since="0.2.390")
# task 0852g: Stop now stops only the running job; a stopped or failed one waits for this
fn(id="queue.again", order=2615, task_ws=('animator', 'video'), short="Render again", title="Render again: a stopped or failed job, when you say so",
   family="queue", panel="FRESING_PT_queue", button="fresing.queue_again", guide="queue-stop", tour=("queue",),
   pccheck=("queue.stop_one",), since="0.2.670")
# task 0567: the graphics card while rendering – load, max temperature, quiet hours, when the queue is done
fn(id="render.pace", order=2620, short="Graphics card", title="A quieter graphics card: load, max temperature, quiet hours, when the queue is done",
   family="queue", panel="FRESING_PT_queue", button="fresing.queue_pace", guide="render-pace", tour=("render_pace",),
   pccheck=("render.pace", "queue.safe_end"), since="0.2.435",
   changed="0.2.547")                                     # task 0703: Shut down never with unsaved work; plain words
# task 0878b: a computer of your own with graphics cards renders for this PC
fn(id="queue.server", order=2625, task_ws=('animator', 'video'), short="Render server", title="Render on a server of your own: your other computer's graphics cards, this PC stays free",
   family="queue", panel="FRESING_PT_queue", button="fresing.server_test", guide="render-server", tour=("renderserver",),
   pccheck=("queue.server",), since="next")
fn(id="queue.schemes", order=2630, task_ws=('sales', 'animator', 'video'), short="Every scheme", title="Every paint scheme", family="queue", panel="FRESING_PT_queue", fold="fr_queue_schemes",
   button="fresing.queue_schemes", guide="queue", tour=("schemes",), pccheck=("queue.schemes",), since="0.2.60",
   manual_estimate=("use", 600, "switch to each paint scheme and queue its render"))
