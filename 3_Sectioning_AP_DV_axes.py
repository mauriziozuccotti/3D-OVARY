"""
Automatically sections the ovary and categorizes follicles along the A-P and D-V axes
"""


import bpy
import bmesh
from mathutils import Vector
import os
import math
import csv
from collections import defaultdict

# Define axes with index and anatomical labels
axes_config = {
    'X': {
        'index': 0,
        'labels': ('Ovary_Anterior_X', 'Ovary_Posterior_X'),  # -X, +X
        'visual_scale': (0.01, 2, 2)
    },
    'Z': {
        'index': 2,
        'labels': ('Ovary_Ventral_Z', 'Ovary_Dorsal_Z'),      # -Z, +Z
        'visual_scale': (2, 2, 0.01)
    }
}

def get_or_create_collection(name):
    if name not in bpy.data.collections:
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
    return bpy.data.collections[name]

def create_slicing_plane(axis, scale):
    name = f"SlicingPlane_{axis}"
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))
    plane = bpy.context.object
    plane.name = name
    plane.scale = Vector(scale)
    plane.display_type = 'WIRE'
    plane.hide_render = True
    plane.hide_select = True

def assign_to_axis_collections(obj, axis, config):
    idx = config['index']
    label_neg, label_pos = config['labels']
    mat_world = obj.matrix_world

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(mesh)

    pos_area = 0.0
    neg_area = 0.0

    for face in bm.faces:
        center_world = mat_world @ face.calc_center_median()
        val = -center_world[idx] if axis == 'Y' else center_world[idx]
        area = face.calc_area()
        if val >= 0:
            pos_area += area
        else:
            neg_area += area

    bm.free()
    eval_obj.to_mesh_clear()

    majority = 'positive' if pos_area > neg_area else 'negative'
    label = label_pos if majority == 'positive' else label_neg
    target_col = get_or_create_collection(label)

    if obj.name not in target_col.objects:
        target_col.objects.link(obj)

# Clean up visual slicing planes from previous runs
for obj in list(bpy.data.objects):
    if obj.name.startswith("SlicingPlane_"):
        bpy.data.objects.remove(obj, do_unlink=True)

# Run for each axis
for axis, config in axes_config.items():
    create_slicing_plane(axis, config['visual_scale'])

    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':
            assign_to_axis_collections(obj, axis, config)

print("✅ Done: Sorted objects with correct anatomical labels and fixed Y-axis interpretation.")

# Define output folder path
output_dir = os.path.expanduser("~/Desktop/FollicleCSVs")
os.makedirs(output_dir, exist_ok=True)

# List of anatomical collections
collections_by_axis = {
    'X': ("Ovary_Anterior_X", "Ovary_Posterior_X"),
    'Z': ("Ovary_Ventral_Z", "Ovary_Dorsal_Z")
}

# Detect follicle type based on name
def get_follicle_type(name):
    name = name.lower()
    if "primordial" in name:
        return "Primordial"
    elif "primary" in name:
        return "Primary"
    elif "secondary" in name:
        return "Secondary"
    elif "antral" in name:
        return "Antral"
    return "Unknown"

# Gather and export data per axis
summary_data = {}

for axis, (col1_name, col2_name) in collections_by_axis.items():
    col1 = bpy.data.collections.get(col1_name)
    col2 = bpy.data.collections.get(col2_name)
    axis_data = {}

    for label, col in zip(["NegativeSide", "PositiveSide"], [col1, col2]):
        if not col:
            continue
        axis_data[label] = {
            "Total": 0,
            "Types": defaultdict(lambda: {"Count": 0, "TotalDistance": 0.0})
        }
        for obj in col.objects:
            if obj.type != 'MESH':
                continue
            loc = obj.location
            dist = math.sqrt(loc.x ** 2 + loc.y ** 2 + loc.z ** 2)
            ftype = get_follicle_type(obj.name)
            axis_data[label]["Total"] += 1
            axis_data[label]["Types"][ftype]["Count"] += 1
            axis_data[label]["Types"][ftype]["TotalDistance"] += dist

    summary_data[axis] = axis_data

    # Write CSV for this axis

    # Write separate CSVs for each side (Negative and Positive), excluding 'Side' column
    neg_path = os.path.join(output_dir, f"follicle_negative_list_{axis}.csv")
    pos_path = os.path.join(output_dir, f"follicle_positive_list_{axis}.csv")

    with open(neg_path, "w", newline="") as negfile, open(pos_path, "w", newline="") as posfile:
        neg_writer = csv.writer(negfile)
        pos_writer = csv.writer(posfile)
        neg_writer.writerow(["ObjectName", "DistanceFromCenter"])
        pos_writer.writerow(["ObjectName", "DistanceFromCenter"])

        for side, col in zip(["NegativeSide", "PositiveSide"], [col1, col2]):
            if not col:
                continue
            for obj in col.objects:
                if obj.type != 'MESH':
                    continue
                loc = obj.location
                dist = math.sqrt(loc.x ** 2 + loc.y ** 2 + loc.z ** 2)
                if side == "NegativeSide":
                    neg_writer.writerow([obj.name, round(dist, 4)])
                else:
                    pos_writer.writerow([obj.name, round(dist, 4)])

    file_path = os.path.join(output_dir, f"follicle_summary_{axis}.csv")
    with open(file_path, "w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Side", "FollicleType", "Count", "AverageDistance"])

        for side, info in axis_data.items():
            for ftype, data in info["Types"].items():
                avg_dist = data["TotalDistance"] / data["Count"] if data["Count"] > 0 else 0
                writer.writerow([side, ftype, data["Count"], round(avg_dist, 4)])

        writer.writerow([])
        writer.writerow(["Side", "TotalFollicles"])
        for side in ["NegativeSide", "PositiveSide"]:
            total = axis_data.get(side, {}).get("Total", 0)
            writer.writerow([side, total])

print(f"CSV reports saved to: {output_dir}")