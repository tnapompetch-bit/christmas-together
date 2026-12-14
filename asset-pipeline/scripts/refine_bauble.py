"""P1: Import Stage 1 Premium Bauble GLB into Blender, fix seam normals & topology,
upgrade PBR enamel/gilded metallic-roughness-bump maps, add brass bottom finial,
export editable .blend + optimized .glb, and render Cycles multi-angle & real-GLB thumbnail.

Run: blender -b -t 4 -P asset-pipeline/scripts/refine_bauble.py
"""
import bpy
import bmesh
import math
import sys
from pathlib import Path
from mathutils import Vector

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import render_utils as ru

BENCHMARK_ROOT = Path(r"C:\Users\Tanakrit\Downloads\christmas-asset-benchmark\christmas-asset-benchmark")
DRAFT_GLB = BENCHMARK_ROOT / "models" / "premium-bauble-draft.glb"
TEX_OUT_DIR = ru.REPO_ROOT / "asset-pipeline" / "textures"
TEX_OUT_DIR.mkdir(parents=True, exist_ok=True)


def generate_bauble_pbr_textures():
    """Generate crisp 1024x1024 seamless gilded cranberry enamel Albedo, ORM (Roughness/Metallic), and Bump maps."""
    import numpy as np
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S]
    u = xx / S
    v = yy / S

    # Rib shading aligned with 12 ribs
    rib_wave = 0.5 + 0.5 * np.cos(2.0 * np.pi * 12.0 * u)
    # Subtle vertical cranberry gradient (richer near poles, jewel-like at equator)
    lat_shade = 0.78 + 0.22 * np.sin(np.pi * v)
    base_r = np.clip((118.0 + 30.0 * rib_wave) * lat_shade, 0, 255)
    base_g = np.clip((14.0 + 10.0 * rib_wave) * lat_shade, 0, 255)
    base_b = np.clip((28.0 + 12.0 * rib_wave) * lat_shade, 0, 255)

    # Gold filigree mask (0 = cranberry lacquer, 1 = raised gilded gold)
    gold_mask = np.zeros((S, S), dtype=np.float32)

    # Double scalloped waves near top and bottom shoulders
    for y0 in (176, 848):
        wave_y = y0 + 14.0 * np.cos(2.0 * np.pi * 12.0 * u)
        for off in (-12.0, 12.0):
            dist = np.abs(yy - (wave_y + off))
            gold_mask = np.maximum(gold_mask, np.clip(1.0 - (dist - 1.5) / 2.5, 0.0, 1.0))

    # Fine pearl pinpoints bands
    for yc, count, rad in ((236, 24, 4.2), (788, 24, 4.2), (416, 12, 3.6), (608, 12, 3.6)):
        phase = 0.5 if count == 24 else 0.0
        for k in range(count):
            x0 = ((k + phase) / count) * S
            dx = np.minimum(np.abs(xx - x0), S - np.abs(xx - x0))
            d = np.hypot(dx, yy - yc)
            gold_mask = np.maximum(gold_mask, np.clip(1.0 - (d - rad + 1.2) / 1.8, 0.0, 1.0))

    # Ornate filigree diamond medallions on each of the 12 ribs
    for k in range(12):
        x0 = ((k + 0.5) / 12.0) * S
        dx = np.minimum(np.abs(xx - x0), S - np.abs(xx - x0))
        for yc, rw, rh in ((322, 18.0, 30.0), (512, 23.0, 40.0), (702, 18.0, 30.0)):
            dy = np.abs(yy - yc)
            diamond = dx / rw + dy / rh
            # Outer diamond line
            line = np.clip(1.0 - (np.abs(diamond - 1.0) * 26.0 - 1.0) / 1.8, 0.0, 1.0)
            # Inner smaller diamond line
            inner = np.clip(1.0 - (np.abs(diamond - 0.52) * 26.0 - 0.6) / 1.8, 0.0, 1.0) * 0.85
            # Center gold bead
            bead = np.clip(1.0 - (np.hypot(dx, dy) - 3.6) / 1.6, 0.0, 1.0)
            gold_mask = np.maximum(gold_mask, np.maximum(line, np.maximum(inner, bead)))

    # Blend cranberry enamel with warm champagne gold
    g_r, g_g, g_b = 236.0, 192.0, 102.0
    out_r = base_r * (1.0 - gold_mask) + g_r * gold_mask
    out_g = base_g * (1.0 - gold_mask) + g_g * gold_mask
    out_b = base_b * (1.0 - gold_mask) + g_b * gold_mask

    # Build Blender images directly (flip V because Blender image origin is bottom-left)
    def save_bpy_image(name, rgb_uint8, filepath, colorspace="sRGB"):
        img = bpy.data.images.new(name, width=S, height=S, alpha=False)
        img.colorspace_settings.name = colorspace
        rgba = np.ones((S, S, 4), dtype=np.float32)
        rgba[:, :, :3] = rgb_uint8[::-1, :, :] / 255.0
        img.pixels.foreach_set(rgba.ravel())
        img.filepath_raw = str(filepath)
        img.file_format = "PNG"
        img.save()
        img.pack()
        return img

    albedo_rgb = np.stack([out_r, out_g, out_b], axis=-1).astype(np.uint8)
    albedo_img = save_bpy_image(
        "BaubleEnamelAlbedo", albedo_rgb, TEX_OUT_DIR / "bauble-enamel-albedo.png", "sRGB"
    )

    # Metallic-Roughness map (glTF ORM packing: R=AO, G=Roughness, B=Metallic)
    ao = (232.0 + 23.0 * rib_wave).astype(np.float32)
    rough = (0.14 * (1.0 - gold_mask) + 0.24 * gold_mask) * 255.0
    metal = (0.18 * (1.0 - gold_mask) + 0.92 * gold_mask) * 255.0
    orm_rgb = np.stack([ao, rough, metal], axis=-1).astype(np.uint8)
    orm_img = save_bpy_image(
        "BaubleEnamelORM", orm_rgb, TEX_OUT_DIR / "bauble-enamel-orm.png", "Non-Color"
    )

    # Genuine glTF 2.0 tangent-space normal map from gold_mask relief (Sobel gradient)
    gx = (np.roll(gold_mask, -1, axis=1) - np.roll(gold_mask, 1, axis=1)) * 1.4
    gy = (np.roll(gold_mask, -1, axis=0) - np.roll(gold_mask, 1, axis=0)) * 1.4
    nz = np.ones_like(gold_mask)
    norm_len = np.sqrt(gx * gx + gy * gy + nz * nz)
    nx = (-gx / norm_len) * 0.5 + 0.5
    ny = (gy / norm_len) * 0.5 + 0.5
    nzc = (nz / norm_len) * 0.5 + 0.5
    normal_rgb = np.clip(np.stack([nx, ny, nzc], axis=-1) * 255.0, 0, 255).astype(np.uint8)
    normal_img = save_bpy_image(
        "BaubleEnamelNormal", normal_rgb, TEX_OUT_DIR / "bauble-enamel-normal.png", "Non-Color"
    )
    return albedo_img, orm_img, normal_img


def weld_uv_seam_cleanly(mesh_obj):
    """Weld duplicated seam vertices from Stage 1 trimesh export WITHOUT corrupting UV coordinates."""
    bm = bmesh.new()
    bm.from_mesh(mesh_obj.data)
    bm.verts.ensure_lookup_table()
    before_v = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    after_v = len(bm.verts)
    bm.to_mesh(mesh_obj.data)
    bm.free()
    mesh_obj.data.update()
    ru.shade_smooth(mesh_obj)
    print(f"[RefineBauble] Welded {mesh_obj.name}: {before_v} -> {after_v} verts")


def main():
    ru.reset_scene()
    bpy.ops.import_scene.gltf(filepath=str(DRAFT_GLB))
    mesh_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    print("[RefineBauble] Imported meshes:", [o.name for o in mesh_objs])

    body_obj = None
    cap_obj = None
    for o in mesh_objs:
        # Clear parent empties cleanly while preserving world transform
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        if "enamel" in o.name.lower() or "body" in o.name.lower():
            body_obj = o
        else:
            cap_obj = o

    # Clean up leftover empty nodes from import
    for o in list(bpy.context.scene.objects):
        if o.type == "EMPTY":
            bpy.data.objects.remove(o, do_unlink=True)

    # Fix seam normal discontinuity on both body and brass cap
    if body_obj:
        weld_uv_seam_cleanly(body_obj)
    if cap_obj:
        weld_uv_seam_cleanly(cap_obj)

    # Generate high-fidelity PBR maps (glTF 2.0 tangent-space Normal map)
    albedo_img, orm_img, normal_img = generate_bauble_pbr_textures()

    # Build glTF-native Principled BSDF enamel material
    enamel_mat = bpy.data.materials.new("CranberryEnamelGilded")
    enamel_mat.use_nodes = True
    nt = enamel_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_alb = nt.nodes.new("ShaderNodeTexImage")
    tex_alb.image = albedo_img
    nt.links.new(tex_alb.outputs["Color"], bsdf.inputs["Base Color"])

    tex_orm = nt.nodes.new("ShaderNodeTexImage")
    tex_orm.image = orm_img
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    tex_nrm = nt.nodes.new("ShaderNodeTexImage")
    tex_nrm.image = normal_img
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.inputs["Strength"].default_value = 0.65
    nt.links.new(tex_nrm.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.55
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    if body_obj:
        body_obj.data.materials.clear()
        body_obj.data.materials.append(enamel_mat)

    # Upgraded brushed champagne brass material for cap, hanging loop, and bottom finial
    brass_mat = ru.make_pbr_mat(
        "BrushedChampagneBrass",
        ru.hex_rgba("#DFB45E"),
        roughness=0.23,
        metallic=0.92,
        coat=0.15,
        coat_rough=0.12,
    )
    if cap_obj:
        cap_obj.data.materials.clear()
        cap_obj.data.materials.append(brass_mat)

    # Add a refined decorative brass finial bead at the bottom pole to hide pole convergence & add museum heirloom finish
    mins, maxs = ru.get_mesh_bounds([body_obj, cap_obj])
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=24, ring_count=12, radius=0.048,
        location=(0.0, 0.0, mins.z - 0.008)
    )
    finial = bpy.context.active_object
    finial.name = "BottomBrassFinial"
    finial.scale = (1.0, 1.0, 0.72)
    bpy.ops.object.transform_apply(scale=True)
    ru.shade_smooth(finial)
    finial.data.materials.append(brass_mat)

    # Join brass finial with cap_obj to keep material count at 2 and mesh count minimal (2 meshes = 2 draw calls)
    bpy.ops.object.select_all(action="DESELECT")
    cap_obj.select_set(True)
    finial.select_set(True)
    bpy.context.view_layer.objects.active = cap_obj
    bpy.ops.object.join()

    final_objs = [body_obj, cap_obj]
    final_objs = ru.normalize_hanging_anchor(final_objs, target_height=1.22, add_loop=False)

    # Render multi-angle Cycles PBR views (including side view to verify seam fix!)
    ru.render_angles(final_objs, "classic-bauble", res=640, samples=36)

    # Export editable .blend + runtime .glb
    blend_path, glb_path = ru.export_blend_and_glb(final_objs, "classic-bauble")
    print(f"[RefineBauble] Saved {blend_path} and {glb_path} ({glb_path.stat().st_size} bytes)")

    # Render real-GLB thumbnail directly from the exported GLB
    thumb_path = ru.THUMBS_DIR / "classic-bauble.png"
    ru.render_glb_thumbnail(glb_path, thumb_path, res=384, samples=28, az_deg=32, el_deg=12)
    print(f"[RefineBauble] Rendered real-GLB thumbnail: {thumb_path}")


if __name__ == "__main__":
    main()
