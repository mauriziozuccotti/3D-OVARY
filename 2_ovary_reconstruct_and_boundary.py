# OVARY_RECONSTRUCT_AND_BOUNDARY_noInner.py
# ------------------------------------------------------------
# Reconstructs follicles from CSVs, assigns colors/sizes, then
# builds the ovary outer boundary and classifies follicles.
# ------------------------------------------------------------

import bpy
import csv
from pathlib import Path
from mathutils import Vector
import mathutils.geometry

# =========================
# USER CONFIG
# =========================
csv_dir = Path("/path/to/your/data")

follicle_info = {
    "T3": (30, (0.58, 0.216, 1.0)),
    "T4": (50, (0.463, 0.839, 1.0)),
    "T5": (90, (1.0, 0.149, 0.0)),
    "T6": (140, (1.0, 0.541, 0.847)),
    "T7": (220, (0.0, 0.98, 0.0)),
    "T8": (320, (1.0, 0.549, 0.098)),
    "ZPR": (40, (0.58, 0.086, 0.318)),
    "CL": (350, (0.8, 0.8, 0.8)),
}
atretic_color = (0.0, 0.0, 0.0)

csv_files = [
    "T3.csv", "T3_A.csv", "T4.csv", "T4_A.csv",
    "T5.csv", "T5_A.csv", "T6.csv", "T6_A.csv",
    "T7.csv", "T7_A.csv", "T8.csv", "T8_A.csv",
    "ZPR.csv", "CL.csv",
]

follicle_prefixes = ("CL", "T3", "T4", "T5", "T6", "T7", "T8")
outer_shell_name = "Ovary_Outer_Contour"
boundary_collection_name = "OVARY_BOUNDARIES"

# =========================
# HELPERS
# =========================
def get_material(name, color):
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1.0)
        mat.use_nodes = False
    return mat

def get_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    new_col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(new_col)
    return new_col

def get_volume(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    vol = 0.0
    for poly in mesh.polygons:
        verts = [mesh.vertices[i].co for i in poly.vertices]
        if len(verts) < 3:
            continue
        for i in range(1, len(verts) - 1):
            v1, v2, v3 = verts[0], verts[i], verts[i+1]
            vol += mathutils.geometry.volume_tetrahedron(v1, v2, v3, Vector((0, 0, 0)))
    eval_obj.to_mesh_clear()
    return abs(vol)

# =========================
# STEP 0: CLEAN SCENE
# =========================
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# =========================
# STEP 1: LOAD FOLLICLES
# =========================
for filename in csv_files:
    filepath = csv_dir / filename
    if not filepath.exists():
        print(f"[Missing] {filename}")
        continue

    is_atretic = "_A" in filename
    follicle_type = filename.replace(".csv", "").replace("_A", "")
    if follicle_type not in follicle_info:
        print(f"[Error] Unknown follicle type in {filename}")
        continue

    diameter_um, base_color = follicle_info[follicle_type]
    radius = (diameter_um / 2) / 1000 * 1000
    color = atretic_color if is_atretic else base_color

    mat_name = f"{follicle_type}_{'A' if is_atretic else 'N'}"
    mat = get_material(mat_name, color)
    collection = get_collection(filename.replace(".csv", ""))

    with open(filepath, newline='') as csvfile:
        reader = csv.reader(csvfile, delimiter=';')
        for i, row in enumerate(reader):
            try:
                x, y, z = map(float, row)
                bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, y, z), segments=32, ring_count=16)
                obj = bpy.context.active_object
                bpy.ops.object.shade_smooth()
                obj.name = f"{filename.replace('.csv','')}_{i+1:03d}"
                obj.scale = (radius, radius, radius)
                bpy.context.view_layer.update()

                if obj.data.materials:
                    obj.data.materials[0] = mat
                else:
                    obj.data.materials.append(mat)

                for c in list(obj.users_collection):
                    c.objects.unlink(obj)
                collection.objects.link(obj)
            except Exception as e:
                print(f"[Skipped] {filename} row {i+1}: {row} ({e})")

print("Follicles loaded.")

follicle_objs = [obj for obj in bpy.data.objects if obj.type == 'MESH' and obj.name.startswith(follicle_prefixes)]
if not follicle_objs:
    raise RuntimeError("No follicle meshes detected.")

# =========================
# STEP 2: BUILD OVARY OUTER BOUNDARY
# =========================
if boundary_collection_name not in bpy.data.collections:
    boundary_collection = bpy.data.collections.new(boundary_collection_name)
    bpy.context.scene.collection.children.link(boundary_collection)
else:
    boundary_collection = bpy.data.collections[boundary_collection_name]

bpy.ops.object.select_all(action='DESELECT')
for obj in follicle_objs:
    obj.select_set(True)

bpy.ops.object.duplicate()
bpy.ops.object.convert(target='MESH')

if outer_shell_name in bpy.data.objects:
    bpy.data.objects.remove(bpy.data.objects[outer_shell_name], do_unlink=True)

bpy.ops.object.join()
outer_shell = bpy.context.selected_objects[0]
outer_shell.name = outer_shell_name

if outer_shell.name not in boundary_collection.objects:
    boundary_collection.objects.link(outer_shell)
for collection in list(outer_shell.users_collection):
    if collection != boundary_collection:
        collection.objects.unlink(outer_shell)

vol_outer = get_volume(outer_shell)
print(f"Outer shell volume: {vol_outer:.6f}")

print("Done. Boundary object is in 'OVARY_BOUNDARIES'.")
