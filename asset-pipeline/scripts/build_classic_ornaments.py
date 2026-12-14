"""P3 Classic Christmas Ornament Collection (9 core models to accompany classic-bauble = 10 total):
  - classic-bell, classic-gift, classic-snowflake, classic-gingerbread, classic-candy-cane,
    classic-star, classic-stocking, classic-nutcracker, classic-snow-globe
Each asset is built with deliberate 3D silhouette, bevels/curves/lathe/voxel-sculpt geometry,
glTF-compliant PBR materials, consistent hanging anchor (top of loop at Z=0 -> Three.js Y=0),
editable .blend source, optimized .glb export, multi-angle Cycles renders, and real-GLB thumbnail.

Run: blender -b -t 8 -P asset-pipeline/scripts/build_classic_ornaments.py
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
import build_nompong_base as npb

TEX_DIR = ru.REPO_ROOT / "asset-pipeline" / "textures"
TEX_DIR.mkdir(parents=True, exist_ok=True)


def _ellipsoid(loc, scale, rot=(0, 0, 0), segs=20, rings=14, mat=None, name="Part"):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.rotation_euler = rot
    ru.shade_smooth(o)
    if mat:
        o.data.materials.append(mat)
    return o


def _lathe(profile, n_rot=36, name="LatheMesh", mat=None):
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-5:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v] * n_rot)
        else:
            rings.append([
                bm.verts.new((r * math.cos(i / n_rot * math.tau), r * math.sin(i / n_rot * math.tau), z))
                for i in range(n_rot)
            ])
    for j in range(len(rings) - 1):
        for i in range(n_rot):
            inext = (i + 1) % n_rot
            vs = [rings[j][i], rings[j][inext], rings[j + 1][inext], rings[j + 1][i]]
            uniq = []
            for v in vs:
                if v not in uniq:
                    uniq.append(v)
            if len(uniq) >= 3:
                try:
                    bm.faces.new(uniq)
                except ValueError:
                    pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    ru.shade_smooth(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj


def _ribbon_bow(center, scale, mat, name="RibbonBow"):
    """Sculpted 3D satin bow with 2 plump loops, center knot, and 2 curved tails."""
    cx, cy, cz = center
    s = scale
    parts = []
    # Center knot
    parts.append(_ellipsoid((cx, cy, cz), (0.048 * s, 0.044 * s, 0.046 * s), mat=mat))
    for side in (-1.0, 1.0):
        # Ribbon loop
        bpy.ops.mesh.primitive_torus_add(
            major_segments=24, minor_segments=10,
            major_radius=0.075 * s, minor_radius=0.024 * s,
            location=(cx + side * 0.088 * s, cy, cz + 0.025 * s),
            rotation=(math.radians(82), side * math.radians(-18), side * math.radians(12))
        )
        lp = bpy.context.active_object
        lp.scale = (1.15, 0.72, 0.85)
        bpy.ops.object.transform_apply(scale=True)
        ru.shade_smooth(lp)
        lp.data.materials.append(mat)
        parts.append(lp)

        # Flowing ribbon tail
        curve_data = bpy.data.curves.new(f"Tail_{side}", type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.bevel_depth = 0.022 * s
        curve_data.bevel_resolution = 3
        curve_data.use_fill_caps = True
        sp = curve_data.splines.new("BEZIER")
        sp.bezier_points.add(2)
        pts = [
            (cx + side * 0.025 * s, cy - 0.01 * s, cz - 0.01 * s),
            (cx + side * 0.075 * s, cy - 0.045 * s, cz - 0.11 * s),
            (cx + side * 0.115 * s, cy - 0.025 * s, cz - 0.21 * s),
        ]
        for bp, co in zip(sp.bezier_points, pts):
            bp.co = co
            bp.handle_left_type = "AUTO"
            bp.handle_right_type = "AUTO"
        tobj = bpy.data.objects.new(f"Tail_{side}", curve_data)
        bpy.context.scene.collection.objects.link(tobj)
        bpy.context.view_layer.objects.active = tobj
        bpy.ops.object.select_all(action="DESELECT")
        tobj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        tm = bpy.context.active_object
        tm.scale = (1.0, 0.45, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        ru.shade_smooth(tm)
        tm.data.materials.append(mat)
        parts.append(tm)

    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    res = bpy.context.active_object
    res.name = name
    return res


def finalize_asset(objs, asset_id, target_height=1.16, add_loop=True, loop_mat=None, render_views=True):
    objs = ru.normalize_hanging_anchor(objs, target_height=target_height, add_loop=add_loop, loop_mat=loop_mat)
    if render_views:
        ru.render_angles(
            objs, asset_id,
            angles=[("front", 0, 5), ("three-quarter", 34, 14), ("back", 180, 5)],
            res=512, samples=24, bg_color=(0.13, 0.16, 0.15, 1.0)
        )
    blend_path, glb_path = ru.export_blend_and_glb(objs, asset_id)
    thumb_path = ru.THUMBS_DIR / f"{asset_id}.png"
    ru.render_glb_thumbnail(glb_path, thumb_path, res=384, samples=24, az_deg=26, el_deg=12)
    print(f"[Classic] Built {asset_id}: {glb_path.stat().st_size} bytes")


# 1. GOLDEN BELL
def build_classic_bell():
    ru.reset_scene()
    gold = ru.make_pbr_mat("Bell_PolishedGold", ru.hex_rgba("#EAC062"), roughness=0.19, metallic=0.92, coat=0.25)
    dark_gold = ru.make_pbr_mat("Bell_AntiqueBrass", ru.hex_rgba("#C1913A"), roughness=0.30, metallic=0.88)
    velvet = ru.make_pbr_mat("Bell_CrimsonVelvet", ru.hex_rgba("#A81A24"), roughness=0.68, metallic=0.04)

    # Outer + inner hollow bell lathe profile
    profile = [
        (0.000, 0.62), (0.090, 0.61), (0.145, 0.56), (0.185, 0.48),
        (0.215, 0.36), (0.255, 0.22), (0.325, 0.10), (0.375, 0.04),
        (0.390, 0.01), (0.375, -0.02), (0.340, -0.02), (0.310, 0.04),
        (0.240, 0.16), (0.185, 0.34), (0.120, 0.50), (0.000, 0.54),
    ]
    bell = _lathe(profile, 44, "Bell_Body", gold)

    # Embossed decorative gold bands around shoulder and lower flare
    bands = []
    for rz, rr, mr in ((0.46, 0.194, 0.012), (0.12, 0.316, 0.014), (0.06, 0.364, 0.011)):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=44, minor_segments=10, major_radius=rr, minor_radius=mr, location=(0, 0, rz)
        )
        b = bpy.context.active_object
        ru.shade_smooth(b)
        b.data.materials.append(dark_gold)
        bands.append(b)

    # Swinging clapper rod + heavy brass clapper sphere
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.018, depth=0.48, location=(0, 0, 0.25))
    rod = bpy.context.active_object
    ru.shade_smooth(rod)
    rod.data.materials.append(dark_gold)
    clapper = _ellipsoid((0, 0, 0.005), (0.072, 0.072, 0.072), mat=dark_gold, name="Bell_Clapper")

    # Crimson velvet bow perched at crown front
    bow = _ribbon_bow((0.0, -0.14, 0.58), 1.35, velvet, "Bell_VelvetBow")

    finalize_asset([bell, *bands, rod, clapper, bow], "classic-bell", target_height=1.18, add_loop=True, loop_mat=gold)


# 2. GIFT BOX
def build_classic_gift():
    ru.reset_scene()
    box_mat = ru.make_pbr_mat("Gift_EmeraldLacquer", ru.hex_rgba("#1B6B46"), roughness=0.26, metallic=0.08, coat=0.55)
    ribbon_mat = ru.make_pbr_mat("Gift_ChampagneGold", ru.hex_rgba("#E8BE65"), roughness=0.22, metallic=0.82, coat=0.20)

    def beveled_box(size, loc, mat, name):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = size
        bpy.ops.object.transform_apply(scale=True)
        bev = o.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.025
        bev.segments = 3
        ru.apply_all_modifiers(o)
        ru.shade_smooth(o)
        o.data.materials.append(mat)
        return o

    base = beveled_box((0.72, 0.72, 0.62), (0, 0, 0.31), box_mat, "Gift_BoxBase")
    lid = beveled_box((0.77, 0.77, 0.14), (0, 0, 0.65), box_mat, "Gift_Lid")
    band_x = beveled_box((0.15, 0.785, 0.745), (0, 0, 0.36), ribbon_mat, "Gift_BandX")
    band_y = beveled_box((0.785, 0.15, 0.745), (0, 0, 0.36), ribbon_mat, "Gift_BandY")

    # Lush 4-loop ribbon bow on top of lid
    bow1 = _ribbon_bow((0, 0, 0.75), 1.75, ribbon_mat, "Gift_BowA")
    bow2 = _ribbon_bow((0, 0, 0.76), 1.45, ribbon_mat, "Gift_BowB")
    bow2.rotation_euler = (0, 0, math.pi / 2)

    finalize_asset([base, lid, band_x, band_y, bow1, bow2], "classic-gift", target_height=1.10, add_loop=True, loop_mat=ribbon_mat)


# 3. SNOWFLAKE
def build_classic_snowflake():
    ru.reset_scene()
    ice = ru.make_pbr_mat("Snow_CrystalIce", ru.hex_rgba("#D8F3FF"), roughness=0.14, metallic=0.35, coat=0.95, coat_rough=0.05)
    silver = ru.make_pbr_mat("Snow_SilverAccent", ru.hex_rgba("#E4ECF2"), roughness=0.18, metallic=0.90)

    def diamond_bar(length, width, thick, loc, rot_y, mat):
        bm = bmesh.new()
        hl, hw, ht = length * 0.5, width * 0.5, thick * 0.5
        v_top = bm.verts.new((0, 0, hl))
        v_bot = bm.verts.new((0, 0, -hl))
        v_r = bm.verts.new((hw, 0, 0))
        v_l = bm.verts.new((-hw, 0, 0))
        v_f = bm.verts.new((0, -ht, 0))
        v_b = bm.verts.new((0, ht, 0))
        for a, b in ((v_r, v_f), (v_f, v_l), (v_l, v_b), (v_b, v_r)):
            bm.faces.new((v_top, a, b))
            bm.faces.new((v_bot, b, a))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("Arm")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new("Arm", me)
        bpy.context.scene.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (0, rot_y, 0)
        o.data.materials.append(mat)
        return o

    parts = []
    # Six symmetrical crystalline arms with primary + secondary angled branches
    for k in range(6):
        ang = k * math.pi / 3.0
        # Main spoke
        dx, dz = math.sin(ang), math.cos(ang)
        parts.append(diamond_bar(0.62, 0.085, 0.062, (dx * 0.28, 0, dz * 0.28), ang, ice))
        # Outer chevron branches
        for sgn in (-1.0, 1.0):
            ba = ang + sgn * math.radians(52)
            bx, bz = math.sin(ba), math.cos(ba)
            parts.append(diamond_bar(0.24, 0.056, 0.044, (dx * 0.34 + bx * 0.09, 0, dz * 0.34 + bz * 0.09), ba, ice))
            # Inner smaller branches
            parts.append(diamond_bar(0.18, 0.048, 0.038, (dx * 0.20 + bx * 0.07, 0, dz * 0.20 + bz * 0.07), ba, ice))
        # Delicate crystal tip gem
        parts.append(_ellipsoid((dx * 0.56, 0, dz * 0.56), (0.045, 0.032, 0.045), mat=silver))

    # Central hexagonal ring + faceted ice medallion jewel
    bpy.ops.mesh.primitive_torus_add(
        major_segments=6, minor_segments=8, major_radius=0.145, minor_radius=0.026,
        location=(0, 0, 0), rotation=(math.pi / 2, 0, 0)
    )
    ring = bpy.context.active_object
    ring.data.materials.append(silver)
    parts.append(ring)
    parts.append(_ellipsoid((0, 0, 0), (0.088, 0.055, 0.088), mat=ice))

    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    flake = bpy.context.active_object
    flake.name = "Classic_Snowflake"

    finalize_asset([flake], "classic-snowflake", target_height=1.22, add_loop=True, loop_mat=silver)


# 4. GINGERBREAD COOKIE
def build_classic_gingerbread():
    ru.reset_scene()
    cookie = ru.make_pbr_mat("Ginger_Cookie", ru.hex_rgba("#B56934"), roughness=0.84, metallic=0.0)
    icing = ru.make_pbr_mat("Ginger_RoyalIcing", ru.hex_rgba("#FFF9F2"), roughness=0.32, metallic=0.0, coat=0.35)
    red_gum = ru.make_pbr_mat("Ginger_RedGumdrop", ru.hex_rgba("#DF322D"), roughness=0.22, metallic=0.0, coat=0.65)
    green_gum = ru.make_pbr_mat("Ginger_GreenGumdrop", ru.hex_rgba("#388B49"), roughness=0.22, metallic=0.0, coat=0.65)
    choc = ru.make_pbr_mat("Ginger_Chocolate", ru.hex_rgba("#2D1911"), roughness=0.18, metallic=0.0, coat=0.70)
    gold = ru.make_pbr_mat("Ginger_GoldLoop", ru.hex_rgba("#DFB35B"), roughness=0.24, metallic=0.90)

    # Continuous sculpted cookie silhouette via Voxel Remesh (rounded flat gingerbread figure)
    body_parts = [
        _ellipsoid((0, 0, 0.62), (0.21, 0.095, 0.20)),   # Head
        _ellipsoid((0, 0, 0.30), (0.19, 0.095, 0.22)),   # Torso
        _ellipsoid((-0.26, 0, 0.38), (0.17, 0.085, 0.095), (0, math.radians(18), 0)),   # Left arm
        _ellipsoid((0.26, 0, 0.38), (0.17, 0.085, 0.095), (0, math.radians(-18), 0)),   # Right arm
        _ellipsoid((-0.12, 0, 0.02), (0.105, 0.088, 0.20), (0, math.radians(-14), 0)),  # Left leg
        _ellipsoid((0.12, 0, 0.02), (0.105, 0.088, 0.20), (0, math.radians(14), 0)),    # Right leg
    ]
    body = npb.fuse_and_sculpt_voxel(
        body_parts, "Gingerbread_Body", cookie,
        voxel_size=0.016, smooth_iters=7, smooth_factor=0.55, decimate_ratio=0.38
    )

    # Royal icing piped cuffs, smile, eyes, gumdrop buttons & bow tie
    details = []
    # Eyes & rosy icing cheeks
    for side in (-1.0, 1.0):
        details.append(_ellipsoid((side * 0.068, -0.092, 0.655), (0.025, 0.018, 0.025), mat=choc))
        details.append(_ellipsoid((side * 0.115, -0.082, 0.605), (0.024, 0.014, 0.016), mat=red_gum))
        # Wrist icing waves
        for k in range(3):
            details.append(_ellipsoid((side * 0.33, -0.072, 0.33 + k * 0.032), (0.022, 0.020, 0.022), mat=icing))
        # Ankle icing waves
        for k in range(3):
            details.append(_ellipsoid((side * (0.10 + k * 0.032), -0.074, -0.065), (0.022, 0.020, 0.022), mat=icing))

    # Piped icing smile arc
    for i in range(7):
        t = (i - 3.0) / 3.0
        sx = t * 0.072
        sz = 0.562 + (t * t) * 0.026
        details.append(_ellipsoid((sx, -0.092, sz), (0.016, 0.014, 0.015), mat=icing))

    # Gumdrop buttons + red icing bow tie
    details.append(_ellipsoid((0, -0.095, 0.355), (0.034, 0.024, 0.034), mat=green_gum))
    details.append(_ellipsoid((0, -0.095, 0.255), (0.034, 0.024, 0.034), mat=red_gum))
    details.append(_ribbon_bow((0, -0.098, 0.445), 0.72, red_gum, "Ginger_BowTie"))

    finalize_asset([body, *details], "classic-gingerbread", target_height=1.18, add_loop=True, loop_mat=gold)


# 5. CANDY CANE
def build_classic_candy_cane():
    ru.reset_scene()
    import numpy as np

    # Generate 512x512 crisp peppermint diagonal stripe texture
    S = 512
    yy, xx = np.mgrid[0:S, 0:S]
    u, v = xx / S, yy / S
    phase = (u * 2.0 + v * 12.0) % 1.0
    red_stripe = ((phase < 0.36) | ((phase > 0.44) & (phase < 0.50))).astype(np.float32)
    r = 252 * (1 - red_stripe) + 214 * red_stripe
    g = 246 * (1 - red_stripe) + 28 * red_stripe
    b = 238 * (1 - red_stripe) + 34 * red_stripe
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)

    img = bpy.data.images.new("CandyStripeTex", width=S, height=S, alpha=False)
    img.colorspace_settings.name = "sRGB"
    rgba = np.ones((S, S, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb[::-1, :, :] / 255.0
    img.pixels.foreach_set(rgba.ravel())
    tex_path = TEX_DIR / "candy-cane-stripes.png"
    img.filepath_raw = str(tex_path)
    img.file_format = "PNG"
    img.save()
    img.pack()

    cane_mat = bpy.data.materials.new("Candy_Peppermint")
    cane_mat.use_nodes = True
    nt = cane_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.14
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.06

    bow_mat = ru.make_pbr_mat("Candy_BowRed", ru.hex_rgba("#C82128"), roughness=0.42, metallic=0.05)
    gold = ru.make_pbr_mat("Candy_GoldLoop", ru.hex_rgba("#DFB35B"), roughness=0.24, metallic=0.90)

    # Build smooth tube along classic J-hook spine with explicit continuous UVs!
    spine = []
    # Straight shaft from z=0.0 to z=0.68 at x=0.14
    for i in range(18):
        spine.append(Vector((0.14, 0.0, 0.0 + (i / 17.0) * 0.68)))
    # Smooth semicircular top hook from 0 to 195 deg, center (0.0, 0, 0.68), R=0.14
    for i in range(1, 22):
        ang = (i / 21.0) * math.radians(195.0)
        spine.append(Vector((0.14 * math.cos(ang), 0.0, 0.68 + 0.14 * math.sin(ang))))

    rad = 0.068
    n_sides = 24
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rings = []
    arc_len = [0.0]
    for i in range(1, len(spine)):
        arc_len.append(arc_len[-1] + (spine[i] - spine[i - 1]).length)
    total_len = max(arc_len[-1], 1e-6)

    for idx, p in enumerate(spine):
        if idx == 0:
            tang = (spine[1] - spine[0]).normalized()
        elif idx == len(spine) - 1:
            tang = (spine[-1] - spine[-2]).normalized()
        else:
            tang = (spine[idx + 1] - spine[idx - 1]).normalized()
        side_y = Vector((0.0, 1.0, 0.0))
        norm_xz = side_y.cross(tang).normalized()
        ring = []
        for j in range(n_sides):
            a = (j / n_sides) * math.tau
            offset = (norm_xz * math.cos(a) + side_y * math.sin(a)) * rad
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(len(rings) - 1):
        v0, v1 = arc_len[i] / total_len, arc_len[i + 1] / total_len
        for j in range(n_sides):
            jn = (j + 1) % n_sides
            u0, u1 = j / n_sides, (j + 1) / n_sides
            f = bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
            f.loops[0][uv_layer].uv = (u0, v0)
            f.loops[1][uv_layer].uv = (u1, v0)
            f.loops[2][uv_layer].uv = (u1, v1)
            f.loops[3][uv_layer].uv = (u0, v1)

    # Rounded dome caps at both ends
    for end_idx, cap_dir in ((0, -1), (-1, 1)):
        c_pt = spine[end_idx] + ((spine[1] - spine[0]).normalized() if end_idx == 0 else (spine[-1] - spine[-2]).normalized()) * (rad * 0.55 * cap_dir)
        cv = bm.verts.new(c_pt)
        ring = rings[end_idx]
        for j in range(n_sides):
            jn = (j + 1) % n_sides
            f = bm.faces.new((cv, ring[jn], ring[j]) if end_idx == 0 else (cv, ring[j], ring[jn]))
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.0 if end_idx == 0 else 1.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("CandyCane")
    bm.to_mesh(me)
    bm.free()
    cane = bpy.data.objects.new("CandyCane", me)
    bpy.context.scene.collection.objects.link(cane)
    ru.shade_smooth(cane)
    cane.data.materials.append(cane_mat)

    bow = _ribbon_bow((0.14, -0.072, 0.56), 0.95, bow_mat, "Candy_Bow")
    finalize_asset([cane, bow], "classic-candy-cane", target_height=1.22, add_loop=True, loop_mat=gold)


# 6. GOLDEN STAR (True 3D Faceted Heirloom Star)
def build_classic_star():
    ru.reset_scene()
    gold = ru.make_pbr_mat("Star_24kGold", ru.hex_rgba("#F2C453"), roughness=0.18, metallic=0.94, coat=0.25)
    ruby = ru.make_pbr_mat("Star_CenterGem", ru.hex_rgba("#C81E2B"), roughness=0.10, metallic=0.12, coat=0.95)

    bm = bmesh.new()
    v_front = bm.verts.new((0.0, -0.18, 0.0))
    v_back = bm.verts.new((0.0, 0.18, 0.0))
    rim = []
    for i in range(10):
        a = math.pi / 2.0 + i * (math.pi / 5.0)
        r = 0.54 if i % 2 == 0 else 0.23
        rim.append(bm.verts.new((math.cos(a) * r, 0.0, math.sin(a) * r)))
    for i in range(10):
        inext = (i + 1) % 10
        bm.faces.new((v_front, rim[i], rim[inext]))
        bm.faces.new((v_back, rim[inext], rim[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("FacetedStar")
    bm.to_mesh(me)
    bm.free()
    star = bpy.data.objects.new("FacetedStar", me)
    bpy.context.scene.collection.objects.link(star)
    # Crisp faceted shading on star ridges + subtle bevel
    bev = star.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.012
    bev.segments = 2
    ru.apply_all_modifiers(star)
    star.data.materials.append(gold)

    # Front and back decorative ruby-gold center medallions
    gems = []
    for sy in (-0.165, 0.165):
        gems.append(_ellipsoid((0, sy, 0), (0.075, 0.032, 0.075), mat=ruby, name="Star_Gem"))
        bpy.ops.mesh.primitive_torus_add(
            major_segments=24, minor_segments=8, major_radius=0.088, minor_radius=0.014,
            location=(0, sy * 0.96, 0), rotation=(math.pi / 2, 0, 0)
        )
        rg = bpy.context.active_object
        ru.shade_smooth(rg)
        rg.data.materials.append(gold)
        gems.append(rg)

    finalize_asset([star, *gems], "classic-star", target_height=1.18, add_loop=True, loop_mat=gold)


# 7. CHRISTMAS STOCKING
def build_classic_stocking():
    ru.reset_scene()
    knit_red = ru.make_pbr_mat("Stocking_KnitRed", ru.hex_rgba("#C8282B"), roughness=0.78, metallic=0.0)
    cream = ru.make_pbr_mat("Stocking_FleeceCream", ru.hex_rgba("#FBF2E6"), roughness=0.86, metallic=0.0)
    gold = ru.make_pbr_mat("Stocking_GoldTrim", ru.hex_rgba("#E4B85B"), roughness=0.25, metallic=0.88)
    pine = ru.make_pbr_mat("Stocking_PineGreen", ru.hex_rgba("#2B6E43"), roughness=0.65, metallic=0.0)

    # Organic sculpted stocking boot via Voxel Remesh
    boot_parts = [
        _ellipsoid((0.04, 0, 0.52), (0.175, 0.125, 0.25), (0, math.radians(-10), 0)),   # Upper leg
        _ellipsoid((0.06, 0, 0.25), (0.168, 0.122, 0.20), (0, math.radians(-12), 0)),   # Lower ankle
        _ellipsoid((-0.07, 0, 0.11), (0.245, 0.132, 0.135), (0, math.radians(14), 0)),  # Foot & bulbous toe
    ]
    boot = npb.fuse_and_sculpt_voxel(
        boot_parts, "Stocking_Boot", knit_red,
        voxel_size=0.016, smooth_iters=7, smooth_factor=0.55, decimate_ratio=0.38
    )

    # Fluffy cloud fleece cuff around top opening
    cuff_parts = []
    for i in range(12):
        a = (i / 12.0) * math.tau
        cuff_parts.append(_ellipsoid(
            (0.02 + math.cos(a) * 0.17, math.sin(a) * 0.115, 0.72),
            (0.068, 0.062, 0.088), (0, 0, 0), 12, 8
        ))
    cuff = npb.fuse_and_sculpt_voxel(
        cuff_parts, "Stocking_Cuff", cream,
        voxel_size=0.015, smooth_iters=6, smooth_factor=0.52, decimate_ratio=0.38
    )

    # Contrasting cream heel & toe patches + gold trim piping
    toe = _ellipsoid((-0.24, 0, 0.105), (0.092, 0.118, 0.112), mat=cream, name="Stocking_Toe")
    heel = _ellipsoid((0.155, 0, 0.155), (0.088, 0.112, 0.095), mat=cream, name="Stocking_Heel")
    bpy.ops.mesh.primitive_torus_add(
        major_segments=28, minor_segments=8, major_radius=0.175, minor_radius=0.015,
        location=(0.02, 0, 0.625)
    )
    piping = bpy.context.active_object
    piping.scale = (1.06, 0.72, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    ru.shade_smooth(piping)
    piping.data.materials.append(gold)

    # Cute miniature pine sprig + gold star peeking out of top cuff
    peek_star = _ellipsoid((-0.07, 0.0, 0.85), (0.075, 0.032, 0.075), mat=gold, name="Stocking_StarPeek")
    peek_tree = _ellipsoid((0.09, 0.0, 0.84), (0.065, 0.045, 0.095), (0, math.radians(-16), 0), mat=pine, name="Stocking_PinePeek")

    finalize_asset([boot, cuff, toe, heel, piping, peek_star, peek_tree], "classic-stocking", target_height=1.20, add_loop=True, loop_mat=gold)


# 8. NUTCRACKER SOLDIER
def build_classic_nutcracker():
    ru.reset_scene()
    red = ru.make_pbr_mat("Nut_CrimsonTunic", ru.hex_rgba("#C2232A"), roughness=0.40, metallic=0.05, coat=0.35)
    blue = ru.make_pbr_mat("Nut_RoyalBlue", ru.hex_rgba("#1E3C72"), roughness=0.45, metallic=0.05)
    black = ru.make_pbr_mat("Nut_GlossBlack", ru.hex_rgba("#1B1B1E"), roughness=0.22, metallic=0.10, coat=0.65)
    gold = ru.make_pbr_mat("Nut_BrassGold", ru.hex_rgba("#E4B956"), roughness=0.22, metallic=0.92)
    skin = ru.make_pbr_mat("Nut_WoodSkin", ru.hex_rgba("#F5CBA7"), roughness=0.46, metallic=0.0, coat=0.25)
    white = ru.make_pbr_mat("Nut_HairWhite", ru.hex_rgba("#F9F7F4"), roughness=0.72, metallic=0.0)
    cheek = ru.make_pbr_mat("Nut_RosyCheek", ru.hex_rgba("#E66F71"), roughness=0.45, metallic=0.0)

    parts = []
    # Turned wooden pedestal base
    parts.append(_lathe([(0, 0), (0.20, 0), (0.21, 0.03), (0.18, 0.07), (0.19, 0.09), (0, 0.09)], 28, "Nut_Base", gold))

    # Polished boots & royal-blue trousers
    for side in (-1.0, 1.0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.056, depth=0.22, location=(side * 0.072, 0, 0.20))
        b = bpy.context.active_object; ru.shade_smooth(b); b.data.materials.append(black); parts.append(b)
        parts.append(_ellipsoid((side * 0.072, -0.04, 0.12), (0.055, 0.075, 0.042), mat=black))
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.054, depth=0.16, location=(side * 0.072, 0, 0.38))
        leg = bpy.context.active_object; ru.shade_smooth(leg); leg.data.materials.append(blue); parts.append(leg)

    # Crimson military tunic + black belt + gold buckle + golden chest braids + arms & epaulets
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.145, depth=0.32, location=(0, 0, 0.59))
    tunic = bpy.context.active_object; ru.shade_smooth(tunic); tunic.data.materials.append(red); parts.append(tunic)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.152, depth=0.055, location=(0, 0, 0.49))
    belt = bpy.context.active_object; ru.shade_smooth(belt); belt.data.materials.append(black); parts.append(belt)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.152, 0.49))
    buck = bpy.context.active_object; buck.scale = (0.075, 0.025, 0.068); bpy.ops.object.transform_apply(scale=True)
    buck.data.materials.append(gold); parts.append(buck)

    for z_braid in (0.57, 0.63, 0.69):
        parts.append(_ellipsoid((0, -0.142, z_braid), (0.095, 0.018, 0.015), mat=gold))
    for side in (-1.0, 1.0):
        # Arms + white gloves + golden shoulder epaulets
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.046, depth=0.25, location=(side * 0.185, 0, 0.59))
        arm = bpy.context.active_object; ru.shade_smooth(arm); arm.data.materials.append(red); parts.append(arm)
        parts.append(_ellipsoid((side * 0.185, 0, 0.455), (0.045, 0.045, 0.048), mat=white))
        parts.append(_ellipsoid((side * 0.165, 0, 0.745), (0.068, 0.060, 0.032), mat=gold))

    # Head, facial features, proud curled mustache & white beard
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.118, depth=0.20, location=(0, 0, 0.85))
    head = bpy.context.active_object; ru.shade_smooth(head); head.data.materials.append(skin); parts.append(head)
    parts.append(_ellipsoid((0, -0.122, 0.845), (0.024, 0.028, 0.022), mat=skin))
    for side in (-1.0, 1.0):
        parts.append(_ellipsoid((side * 0.048, -0.112, 0.885), (0.020, 0.014, 0.022), mat=black))
        parts.append(_ellipsoid((side * 0.072, -0.104, 0.842), (0.024, 0.012, 0.018), mat=cheek))
        # Proud curled mustache
        parts.append(_ellipsoid((side * 0.048, -0.124, 0.812), (0.056, 0.020, 0.020), (0, side * math.radians(-18), 0), mat=white))
        # Side hair puffs
        parts.append(_ellipsoid((side * 0.122, 0.01, 0.855), (0.042, 0.075, 0.085), mat=white))
    # Sculpted beard
    parts.append(_ellipsoid((0, -0.112, 0.748), (0.075, 0.038, 0.072), mat=white))

    # Tall glossy shako hat with gold visor, brim trim & front emblem
    parts.append(_lathe([(0, 0.94), (0.132, 0.94), (0.148, 1.18), (0.135, 1.20), (0, 1.20)], 26, "Nut_Shako", black))
    parts.append(_ellipsoid((0, -0.125, 0.955), (0.115, 0.052, 0.018), mat=gold))
    parts.append(_ellipsoid((0, -0.142, 1.075), (0.042, 0.018, 0.052), mat=gold))
    bpy.ops.mesh.primitive_torus_add(major_segments=26, minor_segments=8, major_radius=0.142, minor_radius=0.014, location=(0, 0, 1.17))
    hat_band = bpy.context.active_object; ru.shade_smooth(hat_band); hat_band.data.materials.append(gold); parts.append(hat_band)

    finalize_asset(parts, "classic-nutcracker", target_height=1.24, add_loop=True, loop_mat=gold)


# 9. SNOW GLOBE
def build_classic_snow_globe():
    ru.reset_scene()
    glass = ru.make_pbr_mat(
        "Globe_CrystalGlass", (0.92, 0.97, 1.0, 1.0),
        roughness=0.05, metallic=0.0, coat=1.0, coat_rough=0.02,
        transmission=0.88, ior=1.45, alpha=0.28
    )
    glass.blend_method = "BLEND" if hasattr(glass, "blend_method") else "HASHED"
    base_red = ru.make_pbr_mat("Globe_BurgundyBase", ru.hex_rgba("#7C1B24"), roughness=0.24, metallic=0.18, coat=0.50)
    gold = ru.make_pbr_mat("Globe_BrassGold", ru.hex_rgba("#E4B956"), roughness=0.22, metallic=0.92)
    snow = ru.make_pbr_mat("Globe_Snow", ru.hex_rgba("#F7FBFF"), roughness=0.78, metallic=0.0)
    pine = ru.make_pbr_mat("Globe_MiniPine", ru.hex_rgba("#23683E"), roughness=0.72, metallic=0.0)
    trunk = ru.make_pbr_mat("Globe_Trunk", ru.hex_rgba("#6E4427"), roughness=0.85, metallic=0.0)

    parts = []
    # Lathed antique burgundy pedestal + gold trim rings
    parts.append(_lathe([(0, 0), (0.31, 0), (0.32, 0.04), (0.28, 0.14), (0.26, 0.22), (0, 0.22)], 36, "Globe_Pedestal", base_red))
    for rz, rr in ((0.035, 0.318), (0.215, 0.268)):
        bpy.ops.mesh.primitive_torus_add(major_segments=36, minor_segments=8, major_radius=rr, minor_radius=0.018, location=(0, 0, rz))
        tr = bpy.context.active_object; ru.shade_smooth(tr); tr.data.materials.append(gold); parts.append(tr)

    # Interior snow mound
    parts.append(_ellipsoid((0, 0, 0.27), (0.28, 0.28, 0.11), mat=snow, name="Globe_SnowMound"))

    # Interior miniature layered pine tree + tiny gold topper star + tiny red gift
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.028, depth=0.12, location=(0, 0, 0.37))
    tk = bpy.context.active_object; ru.shade_smooth(tk); tk.data.materials.append(trunk); parts.append(tk)
    for tz, tr, th in ((0.45, 0.155, 0.16), (0.55, 0.122, 0.15), (0.64, 0.088, 0.14)):
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=tr, radius2=0.01, depth=th, location=(0, 0, tz))
        cn = bpy.context.active_object; ru.shade_smooth(cn); cn.data.materials.append(pine); parts.append(cn)
    parts.append(_ellipsoid((0, 0, 0.725), (0.035, 0.022, 0.035), mat=gold, name="Globe_TopStar"))

    # Tiny floating snowflakes suspended inside dome
    for fx, fy, fz in ((-0.16, -0.08, 0.56), (0.15, -0.10, 0.62), (-0.11, 0.12, 0.68), (0.14, 0.09, 0.48), (0.04, -0.16, 0.54)):
        parts.append(_ellipsoid((fx, fy, fz), (0.016, 0.016, 0.016), segs=10, rings=8, mat=snow))

    # Clear crystal glass dome
    dome = _ellipsoid((0, 0, 0.52), (0.355, 0.355, 0.355), segs=32, rings=20, mat=glass, name="Globe_GlassDome")
    parts.append(dome)

    # Scalloped brass ornament cap at top of dome
    parts.append(_lathe([(0, 0.84), (0.10, 0.84), (0.105, 0.89), (0.082, 0.92), (0, 0.92)], 24, "Globe_TopCap", gold))

    finalize_asset(parts, "classic-snow-globe", target_height=1.18, add_loop=True, loop_mat=gold)


def main():
    builders = [
        build_classic_bell,
        build_classic_gift,
        build_classic_snowflake,
        build_classic_gingerbread,
        build_classic_candy_cane,
        build_classic_star,
        build_classic_stocking,
        build_classic_nutcracker,
        build_classic_snow_globe,
    ]
    for fn in builders:
        fn()


if __name__ == "__main__":
    main()
