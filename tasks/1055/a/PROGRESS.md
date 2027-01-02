# 1055a – A large STEP file in, and a new revision of it

**21:50 UTC** Stress update went from 156 to 72 s on this PC, short of the 39 s goal. All 15,960 arrays matched. Two saves in one second now get separate caches. Next are cables and 50,000 pins.
![Stress model update times in seconds](stress.jpg)

**21:46 UTC** Escape now works while Blender makes and places the parts. Four stops on the test machine left no objects, meshes or collections behind. Next I’ll check revision safety and the PC results.
![New Blender data before and after cancelling](cancel.jpg)

**21:43 UTC** Stress gave 2,500 rough boxes in 3.4 s on the Linux test machine. I turned the view in Blender and checked cleanup. Next I’ll compare times and every shape on three models.
![Two projections of the actual first boxes](preview.jpg)

**21:33 UTC** Revision B transferred 97 solids. All 7,980 arrays and every assembly and mesh record matched the full read. Next I’ll connect the rough view and Escape.
![Stress revision B and the full reader](revision.jpg)

**21:23 UTC** The reader budgets memory for the file and desktop. Stress now separates reading, making shapes, matching, building and sorting. Next I’ll test skipping unchanged shapes.
![Calculated helper limits for the Stress file](helpers.jpg)
