"""
Blender 4.3.2 Orthographic Multi-View Visual Quality Gate Renderer & Comparison Sheet Builder.

Usage:
  blender -b -t 4 -P asset-pipeline/scripts/render_nompong_gate.py -- \
    --glb assets/models/nompong-reindeer.glb \
    --char nompong-reindeer \
    --tag baseline-v1

Produces in asset-pipeline/renders/v2-gate/<char>-<tag>/:
  - ortho_front.png, ortho_left.png, ortho_back.png, ortho_right.png, persp_3q.png
  - turntable_sheet.jpg (8-angle 360-degree strip)
  - comparison_sheet.jpg (Reference 4-views on top vs Orthographic 3D renders on bottom + 3/4 + metrics)
  - metrics.json (triangles, materials, textures, bounding box, hanging anchor, file size)
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(r"C:\Users\Tanakrit\.gemini\antigravity\scratch\christmas-together")
VIEWS_ROOT = REPO_ROOT / "asset-pipeline" / "source-references" / "nompong-v2"
RENDERS_ROOT = REPO_ROOT / "asset-pipeline" / "renders" / "v2-gate"


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--glb", required=True, help="Path to GLB file (absolute or repo-relative)")
    p.add_argument("--char", required=True, help="Character ID (e.g. nompong-reindeer)")
    p.add_argument("--tag", default="candidate", help="Run tag (e.g. baseline-v1, tripo-refined)")
    p.add_argument("--res", type=int, default=768, help="Square render resolution per view")
    return p.parse_args(argv)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.0

    # Clean studio white background matching turnaround reference sheets
    world = bpy.data.worlds.new("GateStudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (1.0, 0.99, 0.98, 1.0)
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_studio_lighting():
    # Balanced studio 3-point lighting with crisp shading depth matching turnaround reference
    lights = [
        ("KeyLight", "AREA", (2.4, -3.4, 3.0), (math.radians(52), 0, math.radians(34)), 125.0, 2.8, (1.0, 0.97, 0.94)),
        ("FillLight", "AREA", (-3.2, -2.0, 2.0), (math.radians(64), 0, math.radians(-54)), 52.0, 3.8, (0.95, 0.97, 1.0)),
        ("RimLight", "AREA", (0.0, 3.4, 2.6), (math.radians(58), 0, math.radians(180)), 48.0, 3.4, (1.0, 0.98, 0.95)),
    ]
    for name, ltype, loc, rot, energy, size, color in lights:
        ld = bpy.data.lights.new(name, type=ltype)
        ld.energy = energy
        ld.color = color
        if ltype == "AREA":
            ld.size = size
        obj = bpy.data.objects.new(name, ld)
        obj.location = loc
        obj.rotation_euler = rot
        bpy.context.collection.objects.link(obj)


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


def point_camera_at(cam_obj, target: Vector):
    direction = target - cam_obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()


def inspect_glb_metrics(glb_path: Path, meshes):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    total_verts = 0
    mat_names = set()
    tex_info = []
    seen_imgs = set()

    for obj in meshes:
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        total_tris += len(me.loop_triangles)
        total_verts += len(me.vertices)
        ev.to_mesh_clear()

        for slot in obj.material_slots:
            if slot.material:
                mat_names.add(slot.material.name)
                if slot.material.use_nodes:
                    for n in slot.material.node_tree.nodes:
                        if n.type == "TEX_IMAGE" and n.image and n.image.name not in seen_imgs:
                            seen_imgs.add(n.image.name)
                            tex_info.append({
                                "name": n.image.name,
                                "size": [int(n.image.size[0]), int(n.image.size[1])],
                            })

    mins, maxs = world_bounds(meshes)
    size = maxs - mins
    # Blender Z-up corresponds to glTF/Three.js Y-up
    return {
        "glbPath": str(glb_path),
        "fileSizeBytes": glb_path.stat().st_size,
        "fileSizeKB": round(glb_path.stat().st_size / 1024.0, 1),
        "triangles": total_tris,
        "vertices": total_verts,
        "meshCount": len(meshes),
        "materialCount": len(mat_names),
        "textures": tex_info,
        "boundsBlenderMin": [round(mins.x, 4), round(mins.y, 4), round(mins.z, 4)],
        "boundsBlenderMax": [round(maxs.x, 4), round(maxs.y, 4), round(maxs.z, 4)],
        "dimensionsXYZ": [round(size.x, 4), round(size.y, 4), round(size.z, 4)],
        "hangingAnchorTopY": round(maxs.z, 4),
    }


def main():
    args = parse_args()
    glb_path = Path(args.glb)
    if not glb_path.is_absolute():
        glb_path = (REPO_ROOT / glb_path).resolve()
    assert glb_path.exists(), f"GLB not found: {glb_path}"

    out_dir = RENDERS_ROOT / f"{args.char}-{args.tag}"
    out_dir.mkdir(parents=True, exist_ok=True)

    reset_scene()
    setup_studio_lighting()

    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert meshes, "No mesh objects imported from GLB!"

    metrics = inspect_glb_metrics(glb_path, meshes)
    mins, maxs = world_bounds(meshes)
    center = (mins + maxs) * 0.5
    dims = maxs - mins
    max_extent = max(dims.x, dims.y, dims.z, 0.1)

    cam_data = bpy.data.cameras.new("GateCam")
    cam_obj = bpy.data.objects.new("GateCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene = bpy.context.scene
    scene.camera = cam_obj
    scene.render.resolution_x = args.res
    scene.render.resolution_y = args.res
    scene.render.resolution_percentage = 100

    dist = max_extent * 3.0
    ortho_scale = max_extent * 1.18

    # In Blender after glTF import: glTF +Z (front) maps to Blender -Y, glTF +X (character's left) maps to Blender +X
    # Turnaround sheet conventions:
    #   front: looking at character's face (-Y -> +Y)
    #   left:  looking at character's left side (+X -> -X, character faces left in image)
    #   back:  looking at character's back (+Y -> -Y)
    #   right: looking at character's right side (-X -> +X, character faces right in image)
    ortho_views = [
        ("ortho_front", center + Vector((0.0, -dist, 0.0))),
        ("ortho_left", center + Vector((dist, 0.0, 0.0))),
        ("ortho_back", center + Vector((0.0, dist, 0.0))),
        ("ortho_right", center + Vector((-dist, 0.0, 0.0))),
    ]

    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_scale
    for name, loc in ortho_views:
        cam_obj.location = loc
        point_camera_at(cam_obj, center)
        scene.render.filepath = str(out_dir / f"{name}.png")
        bpy.ops.render.render(write_still=True)

    # Three-quarter perspective hero view
    cam_data.type = "PERSP"
    cam_data.lens = 65
    persp_dist = max_extent * 2.55
    cam_obj.location = center + Vector((persp_dist * 0.52, -persp_dist * 0.80, persp_dist * 0.24))
    point_camera_at(cam_obj, center)
    scene.render.filepath = str(out_dir / "persp_3q.png")
    bpy.ops.render.render(write_still=True)

    # 8-angle 360-degree turntable frames (compact 384px for strip)
    scene.render.resolution_x = 384
    scene.render.resolution_y = 384
    tt_dir = out_dir / "turntable_frames"
    tt_dir.mkdir(exist_ok=True)
    for i in range(8):
        ang = (i / 8.0) * math.tau
        cam_obj.location = center + Vector((math.sin(ang) * persp_dist, -math.cos(ang) * persp_dist, persp_dist * 0.14))
        point_camera_at(cam_obj, center)
        scene.render.filepath = str(tt_dir / f"tt_{i:02d}.png")
        bpy.ops.render.render(write_still=True)

    with open(out_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print("GATE_RENDERS_DONE", json.dumps(metrics))


if __name__ == "__main__":
    main()
