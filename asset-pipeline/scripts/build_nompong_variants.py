"""P3 NomPong 3D Collection — Remaining 8 Variants using shared sculpted NomPong anatomy:
  1. nompong-original   (nompong-original.png)
  2. nompong-santa-hat  (nompong-santa-hat.png)
  3. nompong-fat-santa  (nompong-fat-santa.png)
  4. nompong-sleeping   (nompong-sleeping.png)
  5. nompong-greeting   (nompong-greeting.png)
  6. nompong-gift       (nompong-gift.png)
  7. nompong-star       (nompong-star.png)
  8. nompong-love       (nompong-love.png) — includes visible sculpted taupe paw-pad details!

Run: blender -b -t 8 -P asset-pipeline/scripts/build_nompong_variants.py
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


def _ell(loc, scale, rot=(0, 0, 0), segs=18, rings=12, mat=None, name="Part"):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.rotation_euler = rot
    ru.shade_smooth(o)
    if mat:
        o.data.materials.append(mat)
    return o


def build_santa_hat(mats, base_loc=(0.04, 0.0, 0.80), scale=1.0, tilt_y=-0.28, with_holly=True):
    """Builds a plush curving red Santa hat with scalloped cream fleece brim, pom-pom, and optional holly."""
    bx, by, bz = base_loc
    s = scale
    created = []

    # Curved drooping Santa hat cone via Voxel Remesh for plush felt volume
    hat_parts = []
    pts = [
        (0.00, 0.00, 0.00, 0.24),
        (0.05, 0.01, 0.13, 0.20),
        (0.14, 0.02, 0.25, 0.145),
        (0.25, 0.02, 0.30, 0.095),
        (0.35, 0.01, 0.24, 0.062),
    ]
    for px, py, pz, r in pts:
        hat_parts.append(_ell((bx + px * s, by + py * s, bz + pz * s), (r * s, r * 0.94 * s, r * 0.96 * s)))
    hat = npb.fuse_and_sculpt_voxel(
        hat_parts, "SantaHat_Body", mats["santa_red"],
        voxel_size=0.018 * s, smooth_iters=6, smooth_factor=0.52, decimate_ratio=0.30
    )
    created.append(hat)

    # Scalloped cloud fleece brim
    brim_parts = []
    for i in range(13):
        a = (i / 13.0) * math.tau
        brim_parts.append(_ell(
            (bx + math.cos(a) * 0.235 * s, by + math.sin(a) * 0.215 * s, bz - 0.015 * s),
            (0.066 * s, 0.066 * s, 0.062 * s), (0, 0, 0), 10, 8
        ))
    brim = npb.fuse_and_sculpt_voxel(
        brim_parts, "SantaHat_Brim", mats["cream_fleece"],
        voxel_size=0.016 * s, smooth_iters=5, smooth_factor=0.50, decimate_ratio=0.32
    )
    created.append(brim)

    # Fluffy pom-pom at hat tip
    pom = _ell((bx + 0.39 * s, by + 0.01 * s, bz + 0.19 * s), (0.088 * s, 0.088 * s, 0.088 * s), mat=mats["cream_fleece"], name="SantaHat_Pom")
    created.append(pom)

    if with_holly:
        # 2 crisp holly leaves + 3 glossy berries nestled on brim front-right
        for dx, dz, ry in ((0.12, 0.04, -22), (0.20, 0.01, 35)):
            lf = _ell((bx + dx * s, by - 0.22 * s, bz + dz * s), (0.055 * s, 0.016 * s, 0.032 * s), (0, math.radians(ry), 0), mat=mats["holly_green"])
            created.append(lf)
        for dx, dz in ((0.145, 0.03), (0.175, 0.035), (0.162, 0.008)):
            created.append(_ell((bx + dx * s, by - 0.245 * s, bz + dz * s), (0.022 * s, 0.022 * s, 0.022 * s), mat=mats["berry_red"]))

    # Tilt entire hat group cleanly around base_loc
    pivot = bpy.data.objects.new("HatPivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.location = base_loc
    bpy.context.view_layer.update()
    for o in created:
        o.parent = pivot
        o.matrix_parent_inverse = pivot.matrix_world.inverted()
    pivot.rotation_euler = (0.0, tilt_y, 0.0)
    bpy.context.view_layer.update()
    for o in created:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    bpy.data.objects.remove(pivot)
    return created


def attach_loop_at_crown(objs, mats, crown_xy=(0.0, 0.0), crown_z=None):
    """Attaches brass hanging loop + collar flush onto the actual solid crown so it never floats."""
    bpy.context.view_layer.update()
    mins, maxs = ru.get_mesh_bounds(objs)
    top_z = crown_z if crown_z is not None else maxs.z
    lx, ly = crown_xy
    loop_top = max(maxs.z, top_z + 0.095)
    loop = ru.add_hanging_loop("HangingLoop", z_top=loop_top, radius=0.052, tube_radius=0.011, mat=mats["brass_gold"])
    loop.location.x = lx
    loop.location.y = ly
    stem_h = max(0.06, (loop_top - 0.09) - (top_z - 0.05))
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=16, radius=0.028, depth=stem_h,
        location=(lx, ly, (top_z - 0.05) + stem_h * 0.5)
    )
    collar = bpy.context.active_object
    ru.shade_smooth(collar)
    collar.data.materials.append(mats["brass_gold"])
    bpy.ops.object.select_all(action="DESELECT")
    loop.select_set(True); collar.select_set(True)
    bpy.context.view_layer.objects.active = loop
    bpy.ops.object.join()
    objs.append(bpy.context.active_object)
    return objs


def finalize_nompong(objs, asset_id, mats, target_height=1.20, crown_xy=None, crown_z=None):
    if crown_xy is not None:
        objs = attach_loop_at_crown(objs, mats, crown_xy=crown_xy, crown_z=crown_z)
        objs = ru.normalize_hanging_anchor(objs, target_height=target_height, add_loop=False)
    else:
        objs = ru.normalize_hanging_anchor(objs, target_height=target_height, add_loop=True, loop_mat=mats["brass_gold"])
    ru.render_angles(
        objs, asset_id,
        angles=[("front", 0, 4), ("three-quarter", 32, 12), ("back", 180, 4)],
        res=512, samples=24, bg_color=(0.95, 0.91, 0.87, 1.0)
    )
    blend_path, glb_path = ru.export_blend_and_glb(objs, asset_id)
    thumb_path = ru.THUMBS_DIR / f"{asset_id}.png"
    ru.render_glb_thumbnail(glb_path, thumb_path, res=384, samples=24, az_deg=18, el_deg=8)
    print(f"[NomPongVariant] Built {asset_id}: {glb_path.stat().st_size} bytes")


# 1. NOMPONG ORIGINAL
def build_original():
    ru.reset_scene()
    mats = npb.make_nompong_materials()
    objs = []
    objs.extend(npb.build_nompong_head(mats, center=(0, 0, 0.56), scale=1.0, voxel_size=0.017, decimate_ratio=0.25).values())
    objs.extend(npb.build_seated_bare_body(mats, scale=1.0))
    finalize_nompong(objs, "nompong-original", mats, target_height=1.18)


# 2. NOMPONG SANTA HAT
def build_santa_hat_variant():
    ru.reset_scene()
    mats = npb.make_nompong_materials()
    objs = []
    objs.extend(npb.build_nompong_head(mats, center=(0, 0, 0.56), scale=1.0, voxel_size=0.017, decimate_ratio=0.25).values())
    objs.extend(npb.build_seated_bare_body(mats, scale=1.0))
    objs.extend(build_santa_hat(mats, base_loc=(0.05, -0.01, 0.82), scale=1.02, tilt_y=0.22, with_holly=True))
    finalize_nompong(objs, "nompong-santa-hat", mats, target_height=1.22, crown_xy=(0.24, 0.01), crown_z=1.10)


# 3. NOMPONG FAT SANTA (Oversized exposed belly, snug belt, gold buckle, red Santa suit, Santa hat!)
def build_fat_santa():
    ru.reset_scene()
    mats = npb.make_nompong_materials()
    objs = []
    head_d = npb.build_nompong_head(mats, center=(-0.03, -0.02, 0.62), scale=0.96, expression="happy_squint", voxel_size=0.017, decimate_ratio=0.25)
    objs.extend(head_d.values())
    objs.extend(build_santa_hat(mats, base_loc=(0.04, 0.0, 0.88), scale=1.08, tilt_y=0.20, with_holly=False))

    suit_parts = [
        _ell((0.02, 0.04, 0.25), (0.34, 0.29, 0.26)),
        _ell((-0.24, -0.06, 0.28), (0.14, 0.13, 0.12)),
        _ell((0.26, -0.08, 0.26), (0.14, 0.14, 0.12)),
        _ell((-0.18, -0.04, 0.10), (0.14, 0.16, 0.11)),
        _ell((0.20, -0.04, 0.10), (0.14, 0.16, 0.11)),
    ]
    suit = npb.fuse_and_sculpt_voxel(suit_parts, "FatSanta_Suit", mats["santa_red"], voxel_size=0.018, smooth_iters=6, decimate_ratio=0.28)
    objs.append(suit)

    belly = _ell((-0.02, -0.20, 0.22), (0.225, 0.185, 0.175), mat=mats["belly_skin"], name="FatSanta_Belly")
    objs.append(belly)
    for r in (math.radians(45), math.radians(-45)):
        objs.append(_ell((-0.02, -0.384, 0.245), (0.022, 0.008, 0.006), (0, r, 0), mat=mats["mouth_line"]))

    # Snug dark-brown Santa belt hugging tightly under the oversized exposed belly!
    bpy.ops.mesh.primitive_torus_add(major_segments=32, minor_segments=10, major_radius=0.265, minor_radius=0.036, location=(0.0, -0.03, 0.145))
    belt = bpy.context.active_object
    belt.scale = (1.16, 1.08, 0.92)
    bpy.ops.object.transform_apply(scale=True)
    ru.shade_smooth(belt)
    belt.data.materials.append(mats["belt_brown"])
    objs.append(belt)

    bpy.ops.mesh.primitive_torus_add(major_segments=4, minor_segments=8, major_radius=0.062, minor_radius=0.016, location=(-0.02, -0.325, 0.148), rotation=(math.pi / 2, math.pi / 4, 0))
    buckle = bpy.context.active_object
    ru.shade_smooth(buckle)
    buckle.data.materials.append(mats["bell_gold"])
    objs.append(buckle)

    trim_parts = []
    for side in (-1.0, 1.0):
        for k in range(5):
            t = k / 4.0
            trim_parts.append(_ell((side * (0.08 + 0.16 * t), -0.24 + 0.04 * t, 0.38 - 0.15 * t), (0.045, 0.045, 0.045), (0, 0, 0), 10, 8))
        trim_parts.append(_ell((side * 0.27, -0.14, 0.25), (0.075, 0.075, 0.062), (0, 0, 0), 10, 8))
        trim_parts.append(_ell((side * 0.19, -0.06, 0.065), (0.105, 0.115, 0.050), (0, 0, 0), 10, 8))
    trim = npb.fuse_and_sculpt_voxel(trim_parts, "FatSanta_Trim", mats["cream_fleece"], voxel_size=0.017, smooth_iters=5, decimate_ratio=0.32)
    objs.append(trim)

    objs.append(npb.build_rounded_paw(mats, (-0.18, -0.12, -0.01), scale=1.05, yaw=0.12, name="FS_PawL"))
    objs.append(npb.build_rounded_paw(mats, (0.20, -0.12, -0.01), scale=1.05, yaw=-0.12, name="FS_PawR"))
    objs.append(npb.build_fluffy_tail(mats, loc=(0.35, 0.12, 0.22), scale=1.0))

    finalize_nompong(objs, "nompong-fat-santa", mats, target_height=1.22, crown_xy=(0.24, 0.01), crown_z=1.18)


# 4. NOMPONG SLEEPING
def build_sleeping():
    ru.reset_scene()
    mats = npb.make_nompong_materials()
    objs = []
    head_d = npb.build_nompong_head(mats, center=(-0.06, -0.12, 0.28), scale=0.98, expression="sleeping", voxel_size=0.017, decimate_ratio=0.26)
    # Bring closed sleeping crescent eyes slightly forward so they read crisply on the fluffy face
    head_d["eyes"].location.y -= 0.025
    objs.extend(head_d.values())
    objs.extend(build_santa_hat(mats, base_loc=(-0.02, -0.08, 0.50), scale=1.02, tilt_y=0.14, with_holly=False))

    body_parts = [
        _ell((0.18, 0.18, 0.19), (0.28, 0.25, 0.19)),
        _ell((-0.24, -0.34, 0.09), (0.11, 0.14, 0.075)),
        _ell((0.12, -0.34, 0.09), (0.11, 0.14, 0.075)),
        _ell((0.40, 0.12, 0.10), (0.12, 0.12, 0.085)),
    ]
    body = npb.fuse_and_sculpt_voxel(body_parts, "Sleeping_Body", mats["cream_fur"], voxel_size=0.018, smooth_iters=6, decimate_ratio=0.28)
    objs.append(body)
    objs.append(npb.build_fluffy_tail(mats, loc=(0.42, 0.28, 0.26), scale=0.95))

    finalize_nompong(objs, "nompong-sleeping", mats, target_height=1.04, crown_xy=(0.18, -0.06), crown_z=0.80)


# 5. NOMPONG GREETING (Waving raised paw!)
def build_greeting():
    ru.reset_scene()
    mats = npb.make_nompong_materials()
    objs = []
    objs.extend(npb.build_nompong_head(mats, center=(-0.04, 0.0, 0.58), scale=1.0, expression="happy_squint", voxel_size=0.017, decimate_ratio=0.26).values())

    # Seated body with RIGHT arm (viewer's right, +X) raised high in a cheerful wave!
    body_parts = [
        _ell((0.0, 0.02, 0.22), (0.22, 0.21, 0.21)),
        _ell((-0.18, -0.02, 0.13), (0.12, 0.12, 0.11)),
        _ell((0.18, -0.02, 0.13), (0.12, 0.12, 0.11)),
        _ell((-0.11, -0.14, 0.12), (0.095, 0.105, 0.12)),
        # Raised waving arm sweeping upward & outward on +X!
        _ell((0.24, -0.08, 0.34), (0.11, 0.10, 0.17), (0, math.radians(-30), 0)),
        _ell((0.33, -0.10, 0.48), (0.105, 0.095, 0.115), (0, math.radians(-26), 0)),
    ]
    body = npb.fuse_and_sculpt_voxel(body_parts, "Greeting_Body", mats["cream_fur"], voxel_size=0.017, smooth_iters=6, decimate_ratio=0.28)
    objs.append(body)
    objs.append(npb.build_rounded_paw(mats, (-0.11, -0.17, 0.0), scale=1.02, name="Greet_PawL"))
    objs.append(npb.build_rounded_paw(mats, (0.15, -0.14, 0.0), scale=1.02, name="Greet_PawR"))
    objs.append(npb.build_fluffy_tail(mats, loc=(0.28, 0.10, 0.16), scale=1.0))

    finalize_nompong(objs, "nompong-greeting", mats, target_height=1.18)


# 6. NOMPONG GIFT (Reclining happily with Christmas gift box!)
def build_gift_variant():
    ru.reset_scene()
    mats = npb.make_nompong_materials()
    objs = []
    objs.extend(npb.build_nompong_head(mats, center=(-0.05, -0.04, 0.44), scale=0.96, expression="happy", voxel_size=0.017, decimate_ratio=0.26).values())

    # Playful reclining puppy body + paws resting beside gift box
    body_parts = [
        _ell((0.16, 0.06, 0.22), (0.27, 0.21, 0.19), (0, math.radians(12), 0)),
        _ell((0.38, -0.02, 0.26), (0.12, 0.13, 0.14)),   # Cute kicked-up hind leg
        _ell((-0.18, -0.22, 0.16), (0.10, 0.14, 0.085)), # Front-left paw hugging gift
        _ell((0.10, -0.22, 0.16), (0.10, 0.14, 0.085)),  # Front-right paw resting on gift
    ]
    body = npb.fuse_and_sculpt_voxel(body_parts, "Gift_Body", mats["cream_fur"], voxel_size=0.018, smooth_iters=6, decimate_ratio=0.28)
    objs.append(body)
    objs.append(npb.build_fluffy_tail(mats, loc=(0.44, 0.14, 0.22), scale=0.92))

    # Red Christmas Gift Box with satin gold ribbon & bow right in front of NomPong!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.02, -0.34, 0.14))
    gbox = bpy.context.active_object; gbox.scale = (0.28, 0.24, 0.22); bpy.ops.object.transform_apply(scale=True)
    bev = gbox.modifiers.new("Bevel", "BEVEL"); bev.width = 0.015; bev.segments = 2; ru.apply_all_modifiers(gbox); ru.shade_smooth(gbox)
    gbox.data.materials.append(mats["santa_red"]); objs.append(gbox)

    for sc in ((0.06, 0.255, 0.235), (0.295, 0.06, 0.235)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.02, -0.34, 0.14))
        rb = bpy.context.active_object; rb.scale = sc; bpy.ops.object.transform_apply(scale=True)
        rb.data.materials.append(mats["bell_gold"]); objs.append(rb)
    for side in (-1.0, 1.0):
        objs.append(_ell((0.02 + side * 0.055, -0.34, 0.275), (0.055, 0.032, 0.038), (0, side * -0.3, 0), mat=mats["bell_gold"]))

    finalize_nompong(objs, "nompong-gift", mats, target_height=1.08)


# 7. NOMPONG STAR (Standing up holding glowing golden star!)
def build_star_variant():
    ru.reset_scene()
    mats = npb.make_nompong_materials()
    objs = []
    objs.extend(npb.build_nompong_head(mats, center=(-0.05, 0.0, 0.68), scale=0.95, expression="happy", voxel_size=0.017, decimate_ratio=0.26).values())

    # Standing upright cute body reaching forward-right (+X, -Y) toward the star!
    body_parts = [
        _ell((0.0, 0.02, 0.34), (0.20, 0.20, 0.24)),
        _ell((-0.07, 0.0, 0.09), (0.10, 0.11, 0.12)),    # Standing left leg
        _ell((0.11, -0.02, 0.10), (0.10, 0.11, 0.12)),   # Standing right leg
        # Both front paws reaching up to hold the star
        _ell((0.14, -0.22, 0.44), (0.095, 0.14, 0.088), (math.radians(32), 0, math.radians(-18))),
        _ell((0.24, -0.16, 0.46), (0.095, 0.14, 0.088), (math.radians(32), 0, math.radians(-28))),
    ]
    body = npb.fuse_and_sculpt_voxel(body_parts, "Star_Body", mats["cream_fur"], voxel_size=0.017, smooth_iters=6, decimate_ratio=0.28)
    objs.append(body)
    objs.append(npb.build_fluffy_tail(mats, loc=(-0.22, 0.12, 0.24), scale=0.98))

    # Puffy plush 3D 5-pointed golden star held cleanly in NomPong's paws!
    star_parts = [_ell((0.28, -0.28, 0.58), (0.11, 0.072, 0.11))]
    for i in range(5):
        a = math.pi / 2 + i * (math.tau / 5.0)
        star_parts.append(_ell(
            (0.28 + math.cos(a) * 0.125, -0.28, 0.58 + math.sin(a) * 0.125),
            (0.068, 0.056, 0.068), (0, 0, 0), 12, 8
        ))
    star = npb.fuse_and_sculpt_voxel(star_parts, "NomPong_HeldStar", mats["star_yellow"], voxel_size=0.014, smooth_iters=6, decimate_ratio=0.35)
    objs.append(star)

    finalize_nompong(objs, "nompong-star", mats, target_height=1.22)


# 8. NOMPONG LOVE (Hugging plump red heart + visible sculpted paw-pad details!)
def build_love_variant():
    ru.reset_scene()
    mats = npb.make_nompong_materials()
    objs = []
    objs.extend(npb.build_nompong_head(mats, center=(0.0, 0.02, 0.58), scale=0.98, expression="happy_squint", voxel_size=0.017, decimate_ratio=0.26).values())

    # Seated body with raised hind feet showing bottoms forward + front paws hugging heart
    body_parts = [
        _ell((0.0, 0.04, 0.22), (0.24, 0.22, 0.21)),
        # Front arms wrapping around the heart
        _ell((-0.24, -0.20, 0.28), (0.10, 0.12, 0.095)),
        _ell((0.24, -0.20, 0.28), (0.10, 0.12, 0.095)),
        # Seated hind paws angled forward so paw pads face the viewer!
        _ell((-0.20, -0.18, 0.09), (0.125, 0.115, 0.115)),
        _ell((0.20, -0.18, 0.09), (0.125, 0.115, 0.115)),
    ]
    body = npb.fuse_and_sculpt_voxel(body_parts, "Love_Body", mats["cream_fur"], voxel_size=0.017, smooth_iters=6, decimate_ratio=0.28)
    objs.append(body)
    objs.append(npb.build_fluffy_tail(mats, loc=(0.28, 0.12, 0.14), scale=0.98))

    # VISIBLE SCULPTED PAW-PAD DETAILS on both hind feet (large central bean + 3 tiny toe pads!)
    pad_objs = []
    for side in (-1.0, 1.0):
        px = side * 0.20
        py = -0.290
        pz = 0.082
        # Main central heart/oval paw pad
        pad_objs.append(_ell((px, py, pz - 0.016), (0.042, 0.016, 0.036), mat=mats["paw_pad"]))
        # 3 adorable little toe beans arching above the central pad
        for tx, tz in ((-0.036, 0.022), (0.0, 0.036), (0.036, 0.022)):
            pad_objs.append(_ell((px + tx, py - 0.002, pz + tz), (0.017, 0.014, 0.019), mat=mats["paw_pad"]))
    bpy.ops.object.select_all(action="DESELECT")
    for po in pad_objs:
        po.select_set(True)
    bpy.context.view_layer.objects.active = pad_objs[0]
    bpy.ops.object.join()
    pads = bpy.context.active_object
    pads.name = "NomPong_PawPads"
    objs.append(pads)

    # Big plump sculpted 3D Red Heart hugged tightly against chest!
    heart_parts = [
        _ell((-0.11, -0.23, 0.30), (0.145, 0.115, 0.145)),
        _ell((0.11, -0.23, 0.30), (0.145, 0.115, 0.145)),
        _ell((0.0, -0.23, 0.165), (0.155, 0.110, 0.145)),
        _ell((0.0, -0.23, 0.095), (0.075, 0.072, 0.078)),
    ]
    heart = npb.fuse_and_sculpt_voxel(heart_parts, "NomPong_RedHeart", mats["heart_red"], voxel_size=0.015, smooth_iters=7, decimate_ratio=0.32)
    objs.append(heart)

    finalize_nompong(objs, "nompong-love", mats, target_height=1.18)


def main():
    for fn in (
        build_original,
        build_santa_hat_variant,
        build_fat_santa,
        build_sleeping,
        build_greeting,
        build_gift_variant,
        build_star_variant,
        build_love_variant,
    ):
        fn()


if __name__ == "__main__":
    main()
