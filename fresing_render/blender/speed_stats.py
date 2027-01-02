"""1054a. Numeric counters only. No shell, external helper or device names."""
import ctypes as c
import os
import sys
import time


def cpu_times():
    """Idle and total ticks of the whole computer."""
    if sys.platform == "win32":
        idle, kernel, user = c.c_uint64(), c.c_uint64(), c.c_uint64()
        if c.windll.kernel32.GetSystemTimes(c.byref(idle), c.byref(kernel), c.byref(user)):
            return idle.value, kernel.value + user.value  # kernel includes idle
    elif sys.platform.startswith("linux"):
        with open("/proc/stat", encoding="ascii") as f:
            ticks = list(map(int, f.readline().split()[1:9]))
        return ticks[3]+ticks[4], sum(ticks)
    return 0, 0


class Nvidia:
    """Optional driver library. Use only the system search path on Windows."""
    def __init__(self):
        if sys.platform == "win32":
            self.lib = c.CDLL("nvml.dll", winmode=0x800)  # LOAD_LIBRARY_SEARCH_SYSTEM32
        else:
            self.lib = c.CDLL("libnvidia-ml.so.1")
        self.device = c.c_void_p()
        if self.lib.nvmlInit_v2():
            raise OSError("NVML unavailable")
        if self.lib.nvmlDeviceGetHandleByIndex_v2(0, c.byref(self.device)):
            self.close()
            raise OSError("No card")

    def read(self, row):
        util = (c.c_uint * 2)()
        memory = (c.c_uint64 * 3)()
        if not self.lib.nvmlDeviceGetUtilizationRates(self.device, util):
            row["gpu_percent"] = util[0]
        if not self.lib.nvmlDeviceGetMemoryInfo(self.device, memory):
            row["gpu_used_MB"] = memory[2] // 2**20
            row["gpu_total_MB"] = memory[0] // 2**20

    def close(self):
        self.lib.nvmlShutdown()


class Resources:
    def __init__(self):
        self.previous = None
        self.gpu = None
        try:
            self.gpu = Nvidia()
        except (OSError, AttributeError):
            pass

    def read(self, now):
        from ..pccheck import runner, stress
        row = {}
        try:
            idle, total = cpu_times()
            app = time.process_time()
            if self.previous:
                t, p, i, n = self.previous
                if now > t:
                    row["app_cpu_percent"] = round(100*(app-p)/(now-t)/(os.cpu_count() or 1), 2)
                if total > n:
                    row["cpu_percent"] = round(100*(1-(idle-i)/(total-n)), 2)
            self.previous = now, app, idle, total
            row["app_MB"] = round(stress.current_memory_mb())
            free, gb = stress.available_memory_mb(), runner.ram_gb()
            if free is not None and isinstance(gb, int):
                row.update(free_MB=round(free), total_MB=gb*1024)
            if self.gpu:
                self.gpu.read(row)
        except (OSError, AttributeError, IndexError, ValueError):
            pass
        return row

    def close(self):
        if self.gpu:
            self.gpu.close()


def project(context):
    """Stop only. Evaluated meshes in the view, base meshes for the render
    (there is no render dependency graph until Blender actually renders).
    """
    import bpy
    sizes, shapes = {}, set()

    def triangles(ob):
        mesh = ob.data
        shapes.add(ob.original.data.as_pointer())
        key = mesh.as_pointer()
        if key not in sizes:
            sizes[key] = len(mesh.loops) - 2*len(mesh.polygons)
        return sizes[key]

    def render_count(collection, seen):
        if collection.hide_render:
            return 0
        total = 0
        for ob in collection.objects:
            if ob.hide_render or ob in seen:
                continue
            seen.add(ob)
            if ob.type == "MESH":
                total += triangles(ob)
            if ob.instance_type == "COLLECTION" and ob.instance_collection:
                c = ob.instance_collection
                if c not in copies:
                    copies[c] = 0
                    copies[c] = render_count(c, set())
                total += copies[c]
        return total + sum(render_count(child, seen) for child in collection.children)

    copies = {}
    view = lamps = instances = 0
    graph = context.evaluated_depsgraph_get()
    for entry in graph.object_instances:
        ob = entry.object
        if entry.show_self:
            instances += 1
            if ob.type == "LIGHT":
                lamps += 1
            if ob.type == "MESH" and ob.display_type not in {"BOUNDS", "WIRE"}:
                view += triangles(ob)
    final = render_count(context.scene.collection, set())
    textures = sum(im.size[0]*im.size[1]*im.channels*(4 if im.is_float else 1)
                   for im in bpy.data.images if im.has_data)
    return dict(objects=len(context.scene.objects), view_instances=instances, shapes=len(shapes), lamps=lamps,
                view_triangles=view, base_render_triangles=final, images_MB=round(textures/2**20, 2))
