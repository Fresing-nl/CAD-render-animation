# 0996h – One project for three customer files | GPT-6 | 29 Dec 2026

**Fault – a refused second clip undoes my privacy edit.** Leave E-mail clip waiting, change its title to Safe and its camera step to 1.96 s. Ask again for Turn round the model. “An e-mail clip is already in the queue: wait for it, or remove it in 7 Render queue”. CANCELLED, one job, yet the same animation now says HiddenJob888 and 4.96 s. Twice (0.030 s with Product, 0.020 s with Safe). Both entry paths make the clip before checking the queue (fresing_render/blender/ops_video.py:499–524). I would trust that warning and send the next output unchecked. I did not establish whether an already running copy would change.

**Check the title before Start.** My page passed the name check. The next button made a film titled **HiddenJob888**, the internal project name. The queue message said “the model turning once round, 6.5 s, about 2.9 MB – fits in an e-mail”. No title in that message. This is the documented fallback (docs/guide/110-animation/150-queue-time-test.md:77–82, fresing_render/blender/email_clip.py:100–103). I would expect a chance to see the words going to the customer.

## From empty on 7583cd9ea

Blender 5.2.3 module on Linux. Seconds of app time, excluding reading and typing. All names invented.

1. 2.544 – Import test_cylinder_a.step, Draft. “Imported test_cylinder_a.step”.
2. 0.091 – Name current camera HiddenCam777 and save as HiddenJob888.
3. 2.239 – Web 3D model, 512, live lighting, Hide part names already on. Change View names from Camera names to Numbered. Export Show. “12,746 triangles · 5 textures”. Show.html 1,568,051 bytes, Show.glb 299,572. Found View 1 in the page and Part 1 in the GLB. Neither file contained the literal camera or project name, BARREL.TUBE, ARM.ROD.PIN or ISO 4017.
4. 0.043 – Short clip for e-mail, Half size, Turn round the model. Read the resulting title above. The page settings govern only the page.
5. 0.180 – Unpack the gzip model inside Show.html. Byte-identical to Show.glb. 11.211 including startup and a 3.5 s wait – Open locally over HTTP in headless Chromium. Model visible, “View 1”, software graphics warning. Local file navigation blocked by browser policy. No custom labels here. See 0977/e for labels and the known title default.
6. Draft took 11.0 s for picture one. Stopped the long runs and reopened the same project. Title Product, no logo or contact, two seconds of turning. Used the queue's animation setup and MP4 encoder with one sample and two bounces for timing on four CPU cores. The queue entry stayed waiting for the repeat above.
7. 113.39 s – 16:9 Half size, 480 × 270, 900,477 bytes. About 92 s – switch the same film to 9:16 Extend, 270 × 480, 414,313 bytes. Combined run including setup 205.95 s. Both 88 frames at 25 fps (3.52 s including title). The phone keeps the arm in view but leaves a lot of empty space above and below.
8. Both proposed filenames still began HiddenJob888_E-mail_clip (queue.py:2998–3006). Copied to Mail.mp4 and Phone.mp4 and compared bytes in 0.011 s. FFprobe tags and literal searches found none of the five test strings inside. Sampled pictures show Product and the arm. No actual phone, Windows, mail delivery or full quality run. Effort setting unavailable. The small renders sufficed for the privacy check.

## Five things that would help most

1. fresing_render/blender/ops_video.py – Check for a duplicate before changing the existing clip.
2. fresing_render/blender/queue.py – Offer a customer filename independent of the project.
3. fresing_render/blender/email_clip.py – Show the actual title and contact line before Start.
4. fresing_render/blender/web3d.py – Offer one switch for numbered views and parts together.
5. docs/guide/015-how-do-i.md – Give one checklist for page, landscape and phone including renaming and checking the attachments.
