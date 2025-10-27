"""
Creates in Blender a user interface (UI) named OVARY from which the user may create a centered ellipsoid whose volume is 25% of that of the entire ovary. Using the function START HIGHLIGHT within the UI the operator may color grey those follicles whose >50% volume is inside the ellipsoid
"""


import bpy
import csv
import os
import bmesh
from mathutils import Vector

# SETTINGS
OVARY_OBJECT_NAME = "Ovary_Outer_Contour"
FOLLICLE_PREFIXES = ("T3","T3_A","T4","T4_A","T5","T5_A","T6","T6_A","T7","T7_A","T8","T8_A","ZPR")
ELLIPSOID_SCALES = [0.62996]
OUTPUT_DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop")

# GLOBALS
follicle_objs = []
eval_deps = None
highlight_objs = []
original_materials = {}
highlight_running = False

# Point-in-ellipsoid check
def point_inside_ellipsoid(rel, a, b, c):
    return (rel.x**2/a**2 + rel.y**2/b**2 + rel.z**2/c**2) <= 1

# Initialize: compute bounds and collect follicles
def initialize_scene():
    global follicle_objs, eval_deps
    deps = bpy.context.evaluated_depsgraph_get()
    eval_deps = deps
    ovary = bpy.data.objects.get(OVARY_OBJECT_NAME)
    if not ovary:
        raise RuntimeError(f"Ovary mesh '{OVARY_OBJECT_NAME}' not found.")
    eval_ovary = ovary.evaluated_get(deps)
    mesh = eval_ovary.to_mesh()
    verts = [ovary.matrix_world @ v.co for v in mesh.vertices]
    eval_ovary.to_mesh_clear()
    mins = Vector((min(v[i] for v in verts) for i in range(3)))
    maxs = Vector((max(v[i] for v in verts) for i in range(3)))
    dims = maxs - mins
    follicle_objs = [o for o in bpy.data.objects if o.name.upper().startswith(FOLLICLE_PREFIXES)]
    print("Found follicles:", [o.name for o in follicle_objs])
    return dims

# Create ellipsoids and classify follicles
def create_and_classify(dims):
    global follicle_objs, eval_deps
    collection = bpy.context.collection
    for scale in ELLIPSOID_SCALES:
        a, b, c = dims.x*scale/2, dims.y*scale/2, dims.z*scale/2
        pct = round(scale**3*100)
        inner, outer = [], []
        for fol in follicle_objs:
            eval_f = fol.evaluated_get(eval_deps)
            mesh = eval_f.to_mesh()
            verts_world = [fol.matrix_world @ v.co for v in mesh.vertices]
            eval_f.to_mesh_clear()
            if not verts_world:
                continue
            count_in = sum(point_inside_ellipsoid(v - Vector((0,0,0)), a, b, c) for v in verts_world)
            ratio = count_in/len(verts_world)
            label = f"Inner_{pct}" if ratio > 0.5 else f"Outer_{pct}"
            dist = fol.location.length*1000
            (inner if ratio > 0.5 else outer).append((fol.name, label, f"{dist:.2f}"))
        # write CSVs
        path_in = os.path.join(OUTPUT_DESKTOP, f"follicle_inner_{pct}.csv")
        path_out = os.path.join(OUTPUT_DESKTOP, f"follicle_outer_{pct}.csv")
        with open(path_in, 'w', newline='') as fin, open(path_out, 'w', newline='') as fout:
            w_in = csv.writer(fin); w_out = csv.writer(fout)
            w_in.writerow(["Follicle","Region","DistanceToCenter (µm)"])
            w_out.writerow(["Follicle","Region","DistanceToCenter (µm)"])
            for r in inner: w_in.writerow(r)
            for r in outer: w_out.writerow(r)
        # build ellipsoid mesh via bmesh
        mesh_data = bpy.data.meshes.new(f"Ellipsoid_{pct}_Mesh")
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
        bm.to_mesh(mesh_data)
        bm.free()
        ell_obj = bpy.data.objects.new(f"Ellipsoid_{pct}", mesh_data)
        ell_obj.scale = (a, b, c)
        ell_obj.display_type = 'WIRE'
        ell_obj.hide_render = True
        ell_obj.show_in_front = True
        collection.objects.link(ell_obj)
        print(f"Created Ellipsoid_{pct}")

# Get follicles inside ellipsoid
def get_follicles_inside(ell):
    a, b, c = ell.scale.x, ell.scale.y, ell.scale.z
    center = ell.location
    return [o for o in follicle_objs if point_inside_ellipsoid(o.location-center, a, b, c)]

# Ensure highlight material
def ensure_highlight_material():
    mat = bpy.data.materials.get("FollicleGray")
    if not mat:
        mat = bpy.data.materials.new("FollicleGray")
        mat.use_nodes = True
        nodes = mat.node_tree.nodes; links = mat.node_tree.links
        nodes.clear()
        bsdf = nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.inputs['Base Color'].default_value = (0.5, 0.5, 0.5, 1.0)
        bsdf.inputs['Roughness'].default_value = 0.6
        out = nodes.new('ShaderNodeOutputMaterial')
        links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat

# Restore original materials
def restore_original_materials():
    global original_materials, highlight_objs
    for o in highlight_objs:
        o.data.materials.clear()
        for mat in original_materials.get(o, []):
            o.data.materials.append(mat)
    original_materials.clear()

# Timer callback to toggle visibility
def highlight_toggle():
    # No blinking: keep follicles visible.
    return None

# UI Operators and Panel
class OVARY_OT_CreateEllipsoids(bpy.types.Operator):
    bl_idname = "ovary.create_ellipsoids"; bl_label = "Create Ellipsoids"
    def execute(self, context):
        dims = initialize_scene()
        create_and_classify(dims)
        self.report({'INFO'}, "Ellipsoids and CSVs created.")
        return {'FINISHED'}

class OVARY_OT_StartHighlight(bpy.types.Operator):
    bl_idname = "ovary.start_highlight"; bl_label = "Start Highlight"
    def execute(self, context):
        global highlight_objs, highlight_running, original_materials
        # if already running, restore first
        if highlight_running:
            highlight_running = False
            restore_original_materials()
        ell = context.active_object
        if not ell or not ell.name.startswith("Ellipsoid_"):
            self.report({'ERROR'}, "Select an Ellipsoid first."); return {'CANCELLED'}
        highlight_objs = get_follicles_inside(ell)
        if not highlight_objs:
            self.report({'WARNING'}, "No follicles inside."); return {'CANCELLED'}
        mat = ensure_highlight_material()
        # save and assign materials
        original_materials = {o: list(o.data.materials) for o in highlight_objs}
        for o in highlight_objs:
            if o.type=='MESH':
                o.data.materials.clear()
                o.data.materials.append(mat)
        highlight_running = False
        for o in highlight_objs:
            o.hide_viewport = False
        self.report({'INFO'}, f"Colored {len(highlight_objs)} follicles gray.")
        return {'FINISHED'}

class OVARY_OT_StopHighlight(bpy.types.Operator):
    bl_idname = "ovary.stop_highlight"; bl_label = "Stop Highlight"
    def execute(self, context):
        global highlight_running
        highlight_running = False
        restore_original_materials()
        self.report({'INFO'}, "Highlight stopped.")
        return {'FINISHED'}

class OVARY_PT_Panel(bpy.types.Panel):
    bl_label = "Ovary Tools"; bl_idname = "OVARY_PT_tools"
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Ovary'
    def draw(self, context):
        layout = self.layout
        layout.operator("ovary.create_ellipsoids")
        layout.separator()
        layout.operator("ovary.start_highlight")
        layout.operator("ovary.stop_highlight")

classes = [OVARY_OT_CreateEllipsoids, OVARY_OT_StartHighlight, OVARY_OT_StopHighlight, OVARY_PT_Panel]
def register():
    for cls in classes: bpy.utils.register_class(cls)
def unregister():
    for cls in classes: bpy.utils.unregister_class(cls)
if __name__ == "__main__":
    register()
