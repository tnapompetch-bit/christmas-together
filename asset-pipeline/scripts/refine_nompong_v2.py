"""
AAA Blender 4.3.2 High-to-Low Refinement, Watertight Remesh, Cycles PBR Texture Baking,
Hanging Hardware & Master/Web Export Pipeline for NomPong v2 Characters.

Workflow:
  1. Import raw high-res generated GLB (e.g. Tripo H3.5 5M-poly mesh + 2K BaseColor/Normal/RM).
  2. Normalize scale, orientation (+Z front in glTF / -Y in Blender), and center X/Y.
  3. Generate a 100% watertight manifold mesh via Voxel Remesh -> smooth -> Decimate to:
       - Editable High-Res Master (~110k tris) saved into <char>-master.blend
       - Optimized Web Mesh (~24k tris, target 10k-30k)
  4. Unwrap clean non-overlapping UVs (Smart UV Project) on the Web Mesh.
  5. Bake High-to-Low in Cycles CPU (samples=1 for crisp, noise-free, zero-seam transfer):
       - BaseColor (2048x2048 sRGB via Emission transfer — zero baked shadows!)
       - ORM Roughness/Metallic (1024x1024 Non-Color via Emission transfer)
       - Tangent-Space Normal Map (1024x1024 Non-Color — captures all 5M-poly fur sculpt + micro normal!)
  6. Seat collectible brass hanging collar & eyelet ring flush into the crown center,
     and align exact top of the ornament/loop to Z=0 (Three.js Hanging Anchor Standard).
  7. Export Web Candidate GLB (WebP PBR textures, 1-5 MB target) without touching production assets.

Usage:
  blender -b -t 4 -P asset-pipeline/scripts/refine_nompong_v2.py -- \
    --input asset-pipeline/incoming/nompong-reindeer-raw.glb \
    --char nompong-reindeer \
    --target-tris 24000
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(r"C:\Users\Tanakrit\.gemini\antigravity\scratch\christmas-together")
MASTER_DIR = REPO_ROOT / "asset-pipeline" / "source-blend" / "nompong-v2"
CANDIDATE_DIR = REPO_ROOT / "asset-pipeline" / "candidates"
TEX_OUT_DIR = REPO_ROOT / "asset-pipeline" / "textures" / "nompong-v2"


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--char", required=True)
    p.add_argument("--target-tris", type=int, default=24000)
    p.add_argument("--target-height", type=float, default=1.08)
    p.add_argument("--yaw-offset", type=float, default=0.0)
    p.add_argument("--basecolor-res", type=int, default=2048)
    p.add_argument("--pbr-res", type=int, default=1024)
    p.add_argument("--voxel-size", type=float, default=0.0085)
    p.add_argument("--no-loop", action="store_true")
    return p.parse_args(argv)


def world_bounds(meshes):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in meshes:
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    return mins, maxs


def count_tris(meshes):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in meshes:
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        total += len(me.loop_triangles)
        ev.to_mesh_clear()
    return total


def find_crown_z(obj, radius=0.045):
    """Samples vertices directly above the center crown (x≈0, y≈0) so the hanging collar embeds flush into the head/hood."""
    mw = obj.matrix_world
    best_z = -1e9
    for v in obj.data.vertices:
        wc = mw @ v.co
        if (wc.x * wc.x + wc.y * wc.y) <= (radius * radius) and wc.z > best_z:
            best_z = wc.z
    if best_z <= -1e8:
        _, maxs = world_bounds([obj])
        return maxs.z
    return best_z


def add_brass_hanging_loop(crown_z: float, overall_max_z: float):
    """Seats a collectible brass collar flush into the crown with a clean hanging eyelet ring."""
    mat = bpy.data.materials.new("NomPong_Brass_Hardware")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.69, 0.29, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.22

    # Embed collar 2.2cm into crown so it never floats regardless of hood curvature
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=24, radius=0.036, depth=0.06, location=(0.0, 0.0, crown_z - 0.015)
    )
    collar = bpy.context.active_object
    collar.name = "Hanging_Collar"
    collar.data.materials.append(mat)
    bpy.ops.object.shade_smooth()

    parts = [collar]
    ring_r = 0.048
    tube_r = 0.010
    # Keep loop closely attached to collar; only add short slender stem if tall antlers rise significantly higher
    gap_to_top = overall_max_z - crown_z
    stem_h = max(0.0, gap_to_top - 0.068)
    if stem_h > 0.015:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=14, radius=0.010, depth=stem_h + 0.025,
            location=(0.0, 0.0, crown_z + stem_h * 0.5)
        )
        stem = bpy.context.active_object
        stem.name = "Hanging_Stem"
        stem.data.materials.append(mat)
        bpy.ops.object.shade_smooth()
        parts.append(stem)

    ring_z = crown_z + stem_h + ring_r + 0.004
    bpy.ops.mesh.primitive_torus_add(
        major_segments=32,
        minor_segments=14,
        major_radius=ring_r,
        minor_radius=tube_r,
        location=(0.0, 0.0, ring_z),
        rotation=(math.radians(90), 0.0, 0.0),
    )
    ring = bpy.context.active_object
    ring.name = "Hanging_Loop"
    ring.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    parts.append(ring)
    return parts, (ring_z + ring_r + tube_r)


def find_source_images(src_mat):
    """Finds basecolor, rm (roughness/metallic), and normal image nodes on the imported Tripo/Meshy material."""
    base_img = None
    rm_img = None
    norm_img = None
    if not src_mat or not src_mat.use_nodes:
        return base_img, rm_img, norm_img
    nt = src_mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf and bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_node
        if src.type == "TEX_IMAGE":
            base_img = src.image
    for n in nt.nodes:
        if n.type != "TEX_IMAGE" or not n.image:
            continue
        lname = n.image.name.lower()
        if not base_img and ("base" in lname or "albedo" in lname or "diffuse" in lname or "color" in lname):
            base_img = n.image
        elif "normal" in lname or "nrm" in lname:
            norm_img = n.image
        elif "_rm" in lname or "rough" in lname or "metal" in lname or "orm" in lname:
            rm_img = n.image
    return base_img, rm_img, norm_img


def bake_pass(high_obj, low_obj, target_img, bake_type="EMIT", cage_extrusion=0.03, max_ray_dist=0.06):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.render.bake.use_selected_to_active = True
    scene.render.bake.cage_extrusion = cage_extrusion
    scene.render.bake.max_ray_distance = max_ray_dist
    scene.render.bake.margin = 16
    scene.render.bake.margin_type = "EXTEND"

    # Point active Image Texture node on low_obj's bake material to target_img
    low_mat = low_obj.data.materials[0]
    nt = low_mat.node_tree
    tex_node = nt.nodes.get("BakeTargetTex")
    tex_node.image = target_img
    for n in nt.nodes:
        n.select = False
    tex_node.select = True
    nt.nodes.active = tex_node

    bpy.ops.object.select_all(action="DESELECT")
    high_obj.select_set(True)
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    if bake_type == "NORMAL":
        bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
    else:
        bpy.ops.object.bake(type="EMIT")


def set_high_emission_image(high_mat, img):
    """Temporarily routes a specific image texture directly into Emission for exact 1-sample color/ORM baking."""
    nt = high_mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    em = nt.nodes.get("TempBakeEmit") or nt.nodes.new("ShaderNodeEmission")
    em.name = "TempBakeEmit"
    em.inputs["Strength"].default_value = 1.0
    tx = nt.nodes.get("TempBakeTex") or nt.nodes.new("ShaderNodeTexImage")
    tx.name = "TempBakeTex"
    tx.image = img
    for l in list(em.inputs["Color"].links):
        nt.links.remove(l)
    nt.links.new(tx.outputs["Color"], em.inputs["Color"])
    for l in list(out.inputs["Surface"].links):
        nt.links.remove(l)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])


def restore_high_bsdf(high_mat):
    nt = high_mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if out and bsdf:
        for l in list(out.inputs["Surface"].links):
            nt.links.remove(l)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def main():
    args = parse_args()
    inp = Path(args.input)
    if not inp.is_absolute():
        inp = (REPO_ROOT / inp).resolve()
    assert inp.exists(), f"Input not found: {inp}"

    MASTER_DIR.mkdir(parents=True, exist_ok=True)
    CANDIDATE_DIR.mkdir(parents=True, exist_ok=True)
    char_tex_dir = TEX_OUT_DIR / args.char
    char_tex_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)

    ext = inp.suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(inp))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(inp))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(inp))
    else:
        raise ValueError(f"Unsupported format: {ext}")

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert meshes, "No mesh objects imported!"

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    if len(meshes) > 1:
        bpy.ops.object.join()
    high_obj = bpy.context.active_object
    high_obj.name = f"{args.char}_HighPoly"

    for o in list(bpy.context.scene.objects):
        if o != high_obj:
            bpy.data.objects.remove(o, do_unlink=True)

    raw_tris = count_tris([high_obj])

    if abs(args.yaw_offset) > 1e-3:
        high_obj.rotation_euler.z += math.radians(args.yaw_offset)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    # Normalize HighPoly scale to exact target_height, centered at X=0, Y=0, Z in [-target_height, 0]
    mins, maxs = world_bounds([high_obj])
    cur_h = max(maxs.z - mins.z, 1e-4)
    sf = args.target_height / cur_h
    cx = (mins.x + maxs.x) * 0.5
    cy = (mins.y + maxs.y) * 0.5
    high_obj.location.x -= cx
    high_obj.location.y -= cy
    high_obj.location.z -= maxs.z
    high_obj.scale *= sf
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Identify source PBR textures on HighPoly
    high_mat = high_obj.data.materials[0] if high_obj.data.materials else None
    base_img, rm_img, norm_img = find_source_images(high_mat)
    print(f"SOURCE_MAPS base={base_img.name if base_img else None} rm={rm_img.name if rm_img else None} norm={norm_img.name if norm_img else None}")

    # Create clean watertight LowPoly via Voxel Remesh -> Smooth -> Decimate to target_tris
    low_obj = high_obj.copy()
    low_obj.data = high_obj.data.copy()
    low_obj.name = f"{args.char}_Mesh"
    bpy.context.collection.objects.link(low_obj)
    low_obj.data.materials.clear()

    bpy.ops.object.select_all(action="DESELECT")
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    rem = low_obj.modifiers.new("VoxelRemesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = args.voxel_size
    rem.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rem.name)

    # Gentle corrective smooth to remove any tiny voxel staircase while preserving fur puff silhouettes
    sm = low_obj.modifiers.new("Smooth", "CORRECTIVE_SMOOTH")
    sm.factor = 0.55
    sm.iterations = 4
    bpy.ops.object.modifier_apply(modifier=sm.name)

    remeshed_tris = count_tris([low_obj])
    print(f"REMESHED_TRIS {remeshed_tris}")

    # Save a high-res Master copy (~110k tris) before web decimation
    master_obj = low_obj.copy()
    master_obj.data = low_obj.data.copy()
    master_obj.name = f"{args.char}_MasterSculpt"
    if remeshed_tris > 120000:
        bpy.context.collection.objects.link(master_obj)
        bpy.ops.object.select_all(action="DESELECT")
        master_obj.select_set(True)
        bpy.context.view_layer.objects.active = master_obj
        md = master_obj.modifiers.new("MasterDec", "DECIMATE")
        md.ratio = 110000.0 / float(remeshed_tris)
        bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.context.collection.objects.unlink(master_obj)

    # Decimate LowPoly to exact Web polygon budget (10k-30k tris)
    if remeshed_tris > args.target_tris:
        bpy.ops.object.select_all(action="DESELECT")
        low_obj.select_set(True)
        bpy.context.view_layer.objects.active = low_obj
        wd = low_obj.modifiers.new("WebDecimate", "DECIMATE")
        wd.decimate_type = "COLLAPSE"
        wd.ratio = max(0.02, min(1.0, args.target_tris / float(remeshed_tris)))
        bpy.ops.object.modifier_apply(modifier=wd.name)

    bpy.ops.object.select_all(action="DESELECT")
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj
    bpy.ops.object.shade_smooth()

    # Clean non-overlapping UV Unwrap on LowPoly
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.004, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Setup LowPoly material with bake target node
    low_mat = bpy.data.materials.new(f"{args.char}_PBR")
    low_mat.use_nodes = True
    lnt = low_mat.node_tree
    l_bsdf = lnt.nodes.get("Principled BSDF")
    bake_node = lnt.nodes.new("ShaderNodeTexImage")
    bake_node.name = "BakeTargetTex"
    low_obj.data.materials.append(low_mat)

    # 1. Bake BaseColor (2048px sRGB) via Emission (exact colors, zero baked shadows)
    baked_base = bpy.data.images.new(f"{args.char}_basecolor", width=args.basecolor_res, height=args.basecolor_res, alpha=False)
    baked_base.colorspace_settings.name = "sRGB"
    if high_mat and base_img:
        set_high_emission_image(high_mat, base_img)
        bake_pass(high_obj, low_obj, baked_base, bake_type="EMIT")
    base_path = char_tex_dir / f"{args.char}_basecolor.png"
    baked_base.filepath_raw = str(base_path)
    baked_base.file_format = "PNG"
    baked_base.save()
    print(f"BAKED_BASECOLOR {base_path}")

    # 2. Bake ORM Roughness/Metallic (1024px Non-Color) via Emission
    baked_orm = None
    orm_path = None
    if high_mat and rm_img:
        baked_orm = bpy.data.images.new(f"{args.char}_orm", width=args.pbr_res, height=args.pbr_res, alpha=False)
        baked_orm.colorspace_settings.name = "Non-Color"
        rm_img.colorspace_settings.name = "Non-Color"
        set_high_emission_image(high_mat, rm_img)
        bake_pass(high_obj, low_obj, baked_orm, bake_type="EMIT")
        orm_path = char_tex_dir / f"{args.char}_orm.png"
        baked_orm.filepath_raw = str(orm_path)
        baked_orm.file_format = "PNG"
        baked_orm.save()
        print(f"BAKED_ORM {orm_path}")

    # 3. Bake Tangent-Space Normal Map (1024px Non-Color — combines 5M-poly sculpt + micro normal!)
    if high_mat:
        restore_high_bsdf(high_mat)
    baked_norm = bpy.data.images.new(f"{args.char}_normal", width=args.pbr_res, height=args.pbr_res, alpha=False)
    baked_norm.colorspace_settings.name = "Non-Color"
    bake_pass(high_obj, low_obj, baked_norm, bake_type="NORMAL")
    norm_path = char_tex_dir / f"{args.char}_normal.png"
    baked_norm.filepath_raw = str(norm_path)
    baked_norm.file_format = "PNG"
    baked_norm.save()
    print(f"BAKED_NORMAL {norm_path}")

    # Wire clean PBR shader on LowPoly (glTF-compliant BaseColor + SeparateColor(G=Rough,B=Metal) + NormalMap)
    lnt.nodes.remove(bake_node)
    n_base = lnt.nodes.new("ShaderNodeTexImage")
    n_base.image = baked_base
    lnt.links.new(n_base.outputs["Color"], l_bsdf.inputs["Base Color"])

    if baked_orm:
        n_orm = lnt.nodes.new("ShaderNodeTexImage")
        n_orm.image = baked_orm
        sep = lnt.nodes.new("ShaderNodeSeparateColor")
        lnt.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
        lnt.links.new(sep.outputs["Green"], l_bsdf.inputs["Roughness"])
        lnt.links.new(sep.outputs["Blue"], l_bsdf.inputs["Metallic"])
    else:
        l_bsdf.inputs["Roughness"].default_value = 0.84
        l_bsdf.inputs["Metallic"].default_value = 0.0

    n_norm = lnt.nodes.new("ShaderNodeTexImage")
    n_norm.image = baked_norm
    nmap = lnt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.0
    lnt.links.new(n_norm.outputs["Color"], nmap.inputs["Color"])
    lnt.links.new(nmap.outputs["Normal"], l_bsdf.inputs["Normal"])

    # Keep Sheen Weight at 0.0 so pure glTF PBR BaseColor/ORM/Normal stays rich & saturated without white haze
    if "Sheen Weight" in l_bsdf.inputs:
        l_bsdf.inputs["Sheen Weight"].default_value = 0.0

    # Remove massive 5M-poly HighPoly from scene before hanging hardware & export
    bpy.data.objects.remove(high_obj, do_unlink=True)

    # Seat brass hanging collar flush into crown center
    mins, maxs = world_bounds([low_obj])
    crown_z = find_crown_z(low_obj, radius=0.045)
    hardware = []
    anchor_top_z = maxs.z
    if not args.no_loop:
        hardware, loop_top_z = add_brass_hanging_loop(crown_z, maxs.z)
        all_web = [low_obj] + hardware
        anchor_top_z = max(maxs.z, loop_top_z)
    else:
        all_web = [low_obj]

    # Exact Hanging Anchor Standard: top of loop/ornament = Z = 0.0, centered X=0, Y=0
    mins, maxs = world_bounds(all_web)
    sx = -(mins.x + maxs.x) * 0.5
    sy = -(mins.y + maxs.y) * 0.5
    sz = -anchor_top_z
    for o in all_web:
        o.location.x += sx
        o.location.y += sy
        o.location.z += sz
    bpy.ops.object.select_all(action="DESELECT")
    for o in all_web:
        o.select_set(True)
    bpy.context.view_layer.objects.active = low_obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Export clean optimized Web Asset GLB (WebP PBR textures)
    candidate_glb = CANDIDATE_DIR / f"{args.char}-v2-candidate.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(candidate_glb),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=88,
    )

    web_tris = count_tris(all_web)
    mins, maxs = world_bounds(all_web)

    # Also include aligned MasterSculpt (hidden in viewport/render, ready for Blender Sculpt refinement) in Master .blend
    bpy.context.collection.objects.link(master_obj)
    master_obj.location.x += sx
    master_obj.location.y += sy
    master_obj.location.z += sz
    master_obj.hide_viewport = True
    master_obj.hide_render = True
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    master_blend = MASTER_DIR / f"{args.char}-master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(master_blend))

    summary = {
        "char": args.char,
        "input": str(inp),
        "masterBlend": str(master_blend),
        "candidateGlb": str(candidate_glb),
        "rawTriangles": raw_tris,
        "remeshedTriangles": remeshed_tris,
        "webTriangles": web_tris,
        "candidateSizeKB": round(candidate_glb.stat().st_size / 1024.0, 1),
        "topAnchorY": round(maxs.z, 4),
        "textures": {
            "basecolor": str(base_path),
            "orm": str(orm_path) if orm_path else None,
            "normal": str(norm_path),
        },
    }
    print("REFINE_DONE", json.dumps(summary))


if __name__ == "__main__":
    main()
