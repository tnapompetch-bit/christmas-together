"""Shared Blender studio rendering, normalization, hanging-anchor, and GLB export utilities.
Executed inside Blender 4.3+ Python (bpy).
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BLEND_DIR = REPO_ROOT / "asset-pipeline" / "blend"
RENDER_DIR = REPO_ROOT / "asset-pipeline" / "renders"
MODELS_DIR = REPO_ROOT / "assets" / "models"
THUMBS_DIR = REPO_ROOT / "assets" / "thumbnails"

for d in (BLEND_DIR, RENDER_DIR, MODELS_DIR, THUMBS_DIR):
    d.mkdir(parents=True, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(name, base_color, roughness=0.5, metallic=0.0, coat=0.0, coat_rough=0.15,
                 transmission=0.0, ior=1.45, emission=None, emission_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if len(base_color) == 3:
        base_color = (*base_color, 1.0)
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if emission is not None and "Emission Color" in bsdf.inputs:
        if len(emission) == 3:
            emission = (*emission, 1.0)
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


def shade_smooth(obj):
    if obj.type != "MESH":
        return
    for p in obj.data.polygons:
        p.use_smooth = True


def add_subsurf(obj, levels=2, render_levels=2):
    mod = obj.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = levels
    mod.render_levels = render_levels
    return mod


def apply_all_modifiers(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    for mod in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception:
            pass
    obj.select_set(False)


def get_mesh_bounds(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    deps = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type != "MESH":
            continue
        eo = o.evaluated_get(deps)
        for corner in eo.bound_box:
            w = eo.matrix_world @ Vector(corner)
            mins.x = min(mins.x, w.x)
            mins.y = min(mins.y, w.y)
            mins.z = min(mins.z, w.z)
            maxs.x = max(maxs.x, w.x)
            maxs.y = max(maxs.y, w.y)
            maxs.z = max(maxs.z, w.z)
    return mins, maxs


def add_hanging_loop(name="HangingLoop", z_top=0.0, radius=0.068, tube_radius=0.013, mat=None):
    """Creates a clean brass hanging loop whose top vertex sits at z_top (default 0.0)."""
    bpy.ops.mesh.primitive_torus_add(
        major_segments=32,
        minor_segments=12,
        major_radius=radius,
        minor_radius=tube_radius,
        location=(0.0, 0.0, z_top - radius - tube_radius),
        rotation=(math.pi / 2.0, 0.0, 0.0),
    )
    loop = bpy.context.active_object
    loop.name = name
    shade_smooth(loop)
    if mat is None:
        mat = make_pbr_mat("HardwareGold", hex_rgba("#D8AF5A"), roughness=0.26, metallic=0.88)
    loop.data.materials.append(mat)
    return loop


def normalize_hanging_anchor(objs, target_height=1.18, add_loop=False, loop_mat=None):
    """Normalizes all mesh objects so:
    - X and Y are centered around 0
    - Highest point (top of hanging hardware) is at Z = 0.0 (Three.js Y = 0.0)
    - All geometry sits below Z <= 0.0
    - Total Z height equals target_height
    """
    bpy.context.view_layer.update()
    mesh_objs = [o for o in objs if o.type == "MESH"]
    for o in mesh_objs:
        apply_all_modifiers(o)
    bpy.context.view_layer.update()

    mins, maxs = get_mesh_bounds(mesh_objs)
    size = maxs - mins
    if size.z < 1e-6:
        return mesh_objs

    scale = target_height / size.z
    cx = (mins.x + maxs.x) * 0.5
    cy = (mins.y + maxs.y) * 0.5
    top_z = maxs.z

    # Create a temporary parent to transform uniformly, then apply transforms
    pivot = bpy.data.objects.new("AnchorPivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = (cx, cy, top_z)
    bpy.context.view_layer.update()

    for o in mesh_objs:
        o.parent = pivot
        o.matrix_parent_inverse = pivot.matrix_world.inverted()

    pivot.location = (0.0, 0.0, 0.0)
    pivot.scale = (scale, scale, scale)
    bpy.context.view_layer.update()

    for o in mesh_objs:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw

    bpy.data.objects.remove(pivot)

    if add_loop:
        # Shift body slightly down so hanging loop tops out cleanly at Z=0
        loop_h = 0.11
        for o in mesh_objs:
            o.location.z -= loop_h * 0.72
        loop = add_hanging_loop(z_top=0.0, radius=0.058, tube_radius=0.012, mat=loop_mat)
        # Add small brass collar ring connecting loop to top of ornament
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=24, radius=0.055, depth=0.038,
            location=(0.0, 0.0, -loop_h * 0.88)
        )
        collar = bpy.context.active_object
        collar.name = "HangingCollar"
        shade_smooth(collar)
        collar.data.materials.append(loop.data.materials[0])
        mesh_objs.extend([loop, collar])

    # Apply transforms cleanly
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Final exact Z-top snap to 0.0
    bpy.context.view_layer.update()
    mins2, maxs2 = get_mesh_bounds(mesh_objs)
    dz = -maxs2.z
    if abs(dz) > 1e-5:
        for o in mesh_objs:
            o.location.z += dz
        bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    return mesh_objs


def setup_studio(objs, bg_color=(0.13, 0.16, 0.15, 1.0), transparent=False, samples=32, res=640):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15

    # Remove old lights/cameras
    for o in list(scene.objects):
        if o.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(o, do_unlink=True)

    world = bpy.data.worlds.get("StudioWorld") or bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = bg_color
    bg.inputs[1].default_value = 0.65
    nt.links.new(bg.outputs[0], out.inputs[0])

    mins, maxs = get_mesh_bounds(objs)
    center = (mins + maxs) * 0.5
    extent = maxs - mins
    span = max(extent.x, extent.y, extent.z, 0.5)

    def point_at(obj, target):
        obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()

    lights = [
        ("KeyLight", center + Vector((2.2, -3.2, 2.4)) * span, 220 * span * span, 2.2 * span, (1.0, 0.92, 0.82)),
        ("FillLight", center + Vector((-2.6, -2.0, 1.0)) * span, 110 * span * span, 2.6 * span, (0.82, 0.90, 1.0)),
        ("RimLight", center + Vector((0.8, 3.0, 1.8)) * span, 180 * span * span, 2.0 * span, (1.0, 0.95, 0.84)),
        ("BottomBounce", center + Vector((0.0, -1.5, -2.5)) * span, 45 * span * span, 3.0 * span, (1.0, 0.93, 0.85)),
    ]
    for lname, loc, energy, size, col in lights:
        ld = bpy.data.lights.new(lname, "AREA")
        ld.energy = energy
        ld.shape = "DISK"
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        point_at(lo, center)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = span * 1.24
    cam = bpy.data.objects.new("StudioCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam, center, span


def render_angles(objs, prefix, angles=None, res=640, samples=32, bg_color=(0.13, 0.16, 0.15, 1.0), transparent=False):
    if angles is None:
        angles = [
            ("front", 0, 2),
            ("left", -90, 2),
            ("right", 90, 2),
            ("back", 180, 2),
            ("three-quarter", 34, 12),
        ]
    cam, center, span = setup_studio(objs, bg_color=bg_color, transparent=transparent, samples=samples, res=res)
    out_files = {}
    dist = span * 3.4
    for label, az_deg, el_deg in angles:
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        cam.location = center + Vector((
            math.sin(az) * math.cos(el),
            -math.cos(az) * math.cos(el),
            math.sin(el)
        )) * dist
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        out_path = RENDER_DIR / f"{prefix}-{label}.png"
        bpy.context.scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        out_files[label] = out_path
    return out_files


def export_blend_and_glb(objs, asset_id):
    # Pack any external images so .blend is self-contained
    for img in bpy.data.images:
        if img.source == "FILE" and not img.packed_file:
            try:
                img.pack()
            except Exception:
                pass

    blend_path = BLEND_DIR / f"{asset_id}.blend"
    glb_path = MODELS_DIR / f"{asset_id}.glb"

    # Remove lights & cameras temporarily before GLB export, keep in .blend
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        if o.type == "MESH":
            o.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
    )
    return blend_path, glb_path


def render_glb_thumbnail(glb_path, thumb_path, res=384, samples=24, az_deg=22, el_deg=10):
    """Re-imports the ACTUAL exported GLB into a clean scene and renders its transparent PNG thumbnail."""
    reset_scene()
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    mesh_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in mesh_objs:
        shade_smooth(o)
    cam, center, span = setup_studio(mesh_objs, transparent=True, samples=samples, res=res)
    cam.data.type = "PERSP"
    cam.data.lens = 65
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    dist = span * 2.38
    cam.location = center + Vector((
        math.sin(az) * math.cos(el),
        -math.cos(az) * math.cos(el),
        math.sin(el)
    )) * dist
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = str(thumb_path)
    bpy.ops.render.render(write_still=True)
    return thumb_path
