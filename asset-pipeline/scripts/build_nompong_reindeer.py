"""P1 Flagship Model (Iteration 2 — Refined Fidelity & Optimization): NomPong Reindeer.
Faithfully reconstructed from references/original/nompong_raindeer 1.webp.
Key Iteration 2 fixes over Iteration 1:
- Hood dome properly carved/positioned behind NomPong's cream forehead & continuous fleece arch
- Floppy taupe ears brought forward with scalloped teardrop silhouette framing the cheeks
- Corrected taller W/H (~0.74) reference proportions: larger 3-lobe antlers, fuller cuffs & paws
- Larger crisp holly leaves + 3 berries, larger golden bell with sharp keyhole slit
- Stronger subtle taupe contour bezel around the WHITE oval nose so it reads unmistakably
- Discreet tucked brass hanging loop at hood crown
- Optimized mesh budget (~16k-19k triangles, <600 KB GLB)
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


def _add_ellipsoid(loc, scale, rot=(0, 0, 0), segs=20, rings=14):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.scale = scale
    o.rotation_euler = rot
    return o


def _add_tube_curve(points, radii, name="CurveTube", bevel_res=5):
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 8
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = bevel_res
    curve_data.use_fill_caps = True
    spline = curve_data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1.0)
        spline.points[i].radius = rad
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    return bpy.context.active_object


def build_antlers(mats):
    """Bold, rounded, chunky 3-branch plush reindeer antlers matching nompong_raindeer 1.webp."""
    antler_objs = []
    for side in (-1.0, 1.0):
        parts = []
        # Thick rising main stem
        parts.append(_add_tube_curve(
            [
                (side * 0.165, 0.015, 0.945),
                (side * 0.220, 0.010, 1.060),
                (side * 0.242, 0.005, 1.185),
                (side * 0.232, 0.005, 1.295),
            ],
            [0.064, 0.064, 0.060, 0.050],
            f"AntlerStem_{side}"
        ))
        parts.append(_add_ellipsoid((side * 0.232, 0.005, 1.305), (0.060, 0.054, 0.064)))

        # Outer lower sweeping rounded tine
        parts.append(_add_tube_curve(
            [
                (side * 0.212, 0.010, 1.050),
                (side * 0.305, 0.005, 1.105),
                (side * 0.365, 0.005, 1.170),
            ],
            [0.054, 0.052, 0.044],
            f"AntlerOuter_{side}"
        ))
        parts.append(_add_ellipsoid((side * 0.372, 0.005, 1.178), (0.054, 0.048, 0.056)))

        # Inner shorter rounded tine
        parts.append(_add_tube_curve(
            [
                (side * 0.210, 0.010, 1.065),
                (side * 0.150, 0.005, 1.140),
                (side * 0.132, 0.005, 1.205),
            ],
            [0.050, 0.048, 0.040],
            f"AntlerInner_{side}"
        ))
        parts.append(_add_ellipsoid((side * 0.130, 0.005, 1.212), (0.050, 0.046, 0.052)))

        ant = npb.fuse_and_sculpt_voxel(
            parts, f"Reindeer_Antler_{'R' if side > 0 else 'L'}", mats["antler_brown"],
            voxel_size=0.016, smooth_iters=6, smooth_factor=0.52, decimate_ratio=0.35
        )
        antler_objs.append(ant)

    bpy.ops.object.select_all(action="DESELECT")
    for a in antler_objs:
        a.select_set(True)
    bpy.context.view_layer.objects.active = antler_objs[0]
    bpy.ops.object.join()
    res = bpy.context.active_object
    res.name = "Reindeer_Antlers"
    return res


def build_reindeer_hood(mats):
    """Plush tan hood sitting strictly BEHIND & ABOVE NomPong's cream forehead and continuous fleece arch,
    with reindeer ears and mini reindeer face perched cleanly on the upper hood crown."""
    created = []

    # 1. Tan Hood Dome + Reindeer Ears (carefully positioned so front face never clips forehead!)
    hood_parts = [
        # Main cozy upper-rear hood dome (shifted back in +Y and raised cleanly in +Z!)
        _add_ellipsoid((0.0, 0.115, 0.675), (0.375, 0.325, 0.365)),
        # Upper hood brow crown (rises ABOVE the cream fleece arch at z=0.84..1.04)
        _add_ellipsoid((0.0, -0.025, 0.875), (0.315, 0.245, 0.185)),
        # Lower rear hood neck sweep
        _add_ellipsoid((0.0, 0.165, 0.485), (0.320, 0.225, 0.235)),
    ]
    for side in (-1.0, 1.0):
        # Upper hood side rim curving down behind the cream fleece arch & above floppy ears
        hood_parts.append(_add_ellipsoid(
            (side * 0.305, 0.095, 0.655), (0.125, 0.205, 0.225), (0, side * 0.14, 0)
        ))
        # Wide rounded reindeer ears perched high on upper hood sides
        hood_parts.append(_add_ellipsoid(
            (side * 0.395, 0.010, 0.915), (0.148, 0.070, 0.102),
            (math.radians(8), side * math.radians(-24), side * math.radians(14))
        ))

    hood = npb.fuse_and_sculpt_voxel(
        hood_parts, "Reindeer_Hood", mats["reindeer_tan"],
        voxel_size=0.018, smooth_iters=7, smooth_factor=0.55, decimate_ratio=0.35
    )

    # Boolean-carve front face cavity out of the tan hood so NomPong's forehead & cheeks NEVER get occluded!
    cutter = _add_ellipsoid((0.0, -0.175, 0.595), (0.345, 0.265, 0.260))
    bpy.context.view_layer.objects.active = hood
    bmod = hood.modifiers.new("FaceCavity", "BOOLEAN")
    bmod.operation = "DIFFERENCE"
    bmod.object = cutter
    ru.apply_all_modifiers(hood)
    bpy.data.objects.remove(cutter, do_unlink=True)
    ru.shade_smooth(hood)
    created.append(hood)

    # 2. Inner Cream Reindeer Ear Hollows
    inner_ears = []
    for side in (-1.0, 1.0):
        ie = _add_ellipsoid(
            (side * 0.398, -0.042, 0.910), (0.102, 0.032, 0.066),
            (math.radians(10), side * math.radians(-24), side * math.radians(14)), 16, 12
        )
        ru.shade_smooth(ie)
        ie.data.materials.append(mats["reindeer_inner_ear"])
        inner_ears.append(ie)
    bpy.ops.object.select_all(action="DESELECT")
    for ie in inner_ears:
        ie.select_set(True)
    bpy.context.view_layer.objects.active = inner_ears[0]
    bpy.ops.object.join()
    ie_mesh = bpy.context.active_object
    ie_mesh.name = "Reindeer_InnerEars"
    created.append(ie_mesh)

    # 3. Continuous Cream Scalloped Fleece Hood Arch framing the entire face cleanly!
    trim_parts = []
    n_puffs = 19
    for i in range(n_puffs):
        # High smooth horseshoe arch over the cream forehead & down to the top of the floppy ears
        ang = math.radians(4.0 + (i / (n_puffs - 1)) * 172.0)
        tx = math.cos(ang) * 0.345
        tz = 0.595 + math.sin(ang) * 0.255
        # Sits prominently in FRONT of the tan hood edge and cleanly frames the face!
        ty = -0.125 - 0.115 * math.sin(ang)
        r = 0.068 + 0.008 * (i % 2)
        trim_parts.append(_add_ellipsoid((tx, ty, tz), (r * 1.05, r * 0.92, r * 0.96), (0, 0, 0), 12, 10))
    trim = npb.fuse_and_sculpt_voxel(
        trim_parts, "Reindeer_HoodTrim", mats["cream_fleece"],
        voxel_size=0.015, smooth_iters=6, smooth_factor=0.52, decimate_ratio=0.35
    )
    created.append(trim)

    # 4. Mini Reindeer Face perched cleanly ABOVE the cream fleece arch (z = 0.91..0.99)
    snout_patch = _add_ellipsoid(
        (0.0, -0.228, 0.940), (0.120, 0.068, 0.075), (math.radians(-30), 0.0, 0.0), 20, 14
    )
    ru.shade_smooth(snout_patch)
    snout_patch.name = "Hood_SnoutPatch"
    snout_patch.data.materials.append(mats["reindeer_inner_ear"])
    created.append(snout_patch)

    red_nose = _add_ellipsoid(
        (0.0, -0.268, 0.978), (0.062, 0.048, 0.048), (math.radians(-24), 0.0, 0.0), 20, 14
    )
    ru.shade_smooth(red_nose)
    red_nose.name = "Hood_RedNose"
    red_nose.data.materials.append(mats["berry_red"])
    created.append(red_nose)

    hood_dots = []
    for side in (-1.0, 1.0):
        hood_dots.append(_add_ellipsoid(
            (side * 0.132, -0.236, 0.966), (0.018, 0.015, 0.021), (0, 0, 0), 12, 8
        ))
        # Crisp little 'w' smile below red reindeer nose
        hood_dots.append(_add_ellipsoid(
            (side * 0.015, -0.282, 0.922), (0.017, 0.009, 0.009),
            (math.radians(-26), side * math.radians(26), 0), 10, 8
        ))
    bpy.ops.object.select_all(action="DESELECT")
    for hd in hood_dots:
        hd.select_set(True)
    bpy.context.view_layer.objects.active = hood_dots[0]
    bpy.ops.object.join()
    hd_mesh = bpy.context.active_object
    hd_mesh.name = "Hood_MiniEyesSmile"
    ru.shade_smooth(hd_mesh)
    hd_mesh.data.materials.append(mats["dark_eye"])
    created.append(hd_mesh)

    return created


def build_holly_sprig(mats):
    """Two crisp sculpted jagged green holly leaves + 3 glossy red berries at base of viewer's right antler (+X)."""
    created = []
    leaves = []
    leaf_specs = [
        ((0.220, -0.155, 0.995), (math.radians(-16), math.radians(-26), math.radians(38)), 1.32),
        ((0.305, -0.145, 0.925), (math.radians(-12), math.radians(44), math.radians(-20)), 1.20),
    ]
    for idx, (loc, rot, sc) in enumerate(leaf_specs):
        bm = bmesh.new()
        pts_2d = [
            (0.000, 0.000),
            (0.042, 0.022),
            (0.022, 0.044),
            (0.048, 0.068),
            (0.022, 0.088),
            (0.000, 0.122),
            (-0.022, 0.088),
            (-0.048, 0.068),
            (-0.022, 0.044),
            (-0.042, 0.022),
        ]
        center_top = bm.verts.new((0.0, -0.014, 0.056))
        center_bot = bm.verts.new((0.0, 0.008, 0.056))
        r_top, r_bot = [], []
        for px, pz in pts_2d:
            arch = 0.006 * (abs(px) / 0.048) + 0.007 * ((pz - 0.056) / 0.06) ** 2
            r_top.append(bm.verts.new((px * sc, arch - 0.007, pz * sc)))
            r_bot.append(bm.verts.new((px * sc, arch + 0.008, pz * sc)))
        n = len(pts_2d)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((center_top, r_top[i], r_top[j]))
            bm.faces.new((center_bot, r_bot[j], r_bot[i]))
            bm.faces.new((r_top[i], r_bot[i], r_bot[j], r_top[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"HollyLeaf_{idx}")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(f"HollyLeaf_{idx}", me)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = rot
        ru.shade_smooth(obj)
        obj.data.materials.append(mats["holly_green"])
        leaves.append(obj)

    bpy.ops.object.select_all(action="DESELECT")
    for lf in leaves:
        lf.select_set(True)
    bpy.context.view_layer.objects.active = leaves[0]
    bpy.ops.object.join()
    leaves_mesh = bpy.context.active_object
    leaves_mesh.name = "Reindeer_HollyLeaves"
    created.append(leaves_mesh)

    berries = []
    for bx, by, bz in (
        (0.228, -0.195, 0.975),
        (0.270, -0.198, 0.985),
        (0.256, -0.205, 0.948),
    ):
        b = _add_ellipsoid((bx, by, bz), (0.027, 0.027, 0.027), (0, 0, 0), 14, 10)
        ru.shade_smooth(b)
        b.data.materials.append(mats["berry_red"])
        berries.append(b)
    bpy.ops.object.select_all(action="DESELECT")
    for b in berries:
        b.select_set(True)
    bpy.context.view_layer.objects.active = berries[0]
    bpy.ops.object.join()
    berries_mesh = bpy.context.active_object
    berries_mesh.name = "Reindeer_HollyBerries"
    created.append(berries_mesh)
    return created


def build_scarf_and_bell(mats):
    """3D folded red scarf with fringed hanging tail (+X viewer's right) + prominent golden keyhole bell."""
    created = []
    scarf_parts = []
    n_seg = 24
    for i in range(n_seg):
        a = (i / n_seg) * math.tau
        rx = 0.248 * math.cos(a)
        ry = 0.218 * math.sin(a) - 0.01
        rz = 0.365 + 0.016 * math.sin(a) - 0.014 * math.cos(a * 2)
        thick = 0.058 + 0.010 * (1.0 if math.sin(a) < 0 else 0.3)
        scarf_parts.append(_add_ellipsoid(
            (rx, ry, rz), (thick * 1.15, thick * 1.15, thick * 0.90), (0, 0, a), 12, 8
        ))
    # Front wrap fold
    for i in range(11):
        a = math.radians(-165 + i * 15)
        rx = 0.258 * math.cos(a)
        ry = 0.232 * math.sin(a) - 0.014
        rz = 0.335 + 0.008 * math.sin(i * 1.3)
        scarf_parts.append(_add_ellipsoid((rx, ry, rz), (0.048, 0.048, 0.042), (0, 0, 0), 10, 8))

    # Hanging scarf tail draping down on viewer's right (+X)
    for k in range(5):
        frac = k / 4.0
        tx = 0.132 + 0.055 * frac
        ty = -0.232 - 0.018 * math.sin(frac * math.pi) + 0.010 * frac
        tz = 0.320 - 0.145 * frac
        w = 0.074 + 0.018 * frac
        scarf_parts.append(_add_ellipsoid(
            (tx, ty, tz), (w, 0.030, 0.038), (math.radians(-8), math.radians(-16), math.radians(-18)), 12, 8
        ))
    # 5 crisp 3D fringe tassels
    for f in range(5):
        u = (f - 2.0) / 2.0
        fx = 0.192 + u * 0.031
        fy = -0.228 + u * 0.008
        fz = 0.148 - abs(u) * 0.006
        scarf_parts.append(_add_ellipsoid(
            (fx, fy, fz), (0.014, 0.015, 0.034), (math.radians(-8), math.radians(-16), 0), 10, 8
        ))

    scarf = npb.fuse_and_sculpt_voxel(
        scarf_parts, "Reindeer_Scarf", mats["scarf_red"],
        voxel_size=0.015, smooth_iters=5, smooth_factor=0.50, decimate_ratio=0.35
    )
    created.append(scarf)

    # Prominent Golden Bell (+25% bolder than Iteration 1!)
    bell_z = 0.275
    bell_y = -0.288
    bm = bmesh.new()
    profile = [
        (0.000, 0.082),
        (0.040, 0.078),
        (0.070, 0.060),
        (0.084, 0.026),
        (0.089, -0.008),
        (0.097, -0.030),
        (0.086, -0.044),
        (0.058, -0.050),
        (0.000, -0.052),
    ]
    n_rot = 26
    rings = []
    for r, pz in profile:
        rings.append([bm.verts.new((r * math.cos(i / n_rot * math.tau), r * math.sin(i / n_rot * math.tau), pz)) for i in range(n_rot)])
    for j in range(len(rings) - 1):
        for i in range(n_rot):
            inext = (i + 1) % n_rot
            bm.faces.new((rings[j][i], rings[j][inext], rings[j + 1][inext], rings[j + 1][i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("BellDome")
    bm.to_mesh(me)
    bm.free()
    bell_dome = bpy.data.objects.new("BellDome", me)
    bpy.context.scene.collection.objects.link(bell_dome)
    bell_dome.location = (0.0, bell_y, bell_z)
    bell_dome.rotation_euler = (math.radians(-14), 0.0, 0.0)
    ru.shade_smooth(bell_dome)

    bpy.ops.mesh.primitive_torus_add(
        major_segments=18, minor_segments=8, major_radius=0.026, minor_radius=0.009,
        location=(0.0, bell_y + 0.015, bell_z + 0.086), rotation=(math.pi / 2, 0, 0)
    )
    bell_ring = bpy.context.active_object
    ru.shade_smooth(bell_ring)

    bpy.ops.mesh.primitive_torus_add(
        major_segments=26, minor_segments=8, major_radius=0.092, minor_radius=0.009,
        location=(0.0, bell_y - 0.007, bell_z - 0.020), rotation=(math.radians(-14), 0, 0)
    )
    bell_lip = bpy.context.active_object
    ru.shade_smooth(bell_lip)

    bpy.ops.object.select_all(action="DESELECT")
    for o in (bell_dome, bell_ring, bell_lip):
        o.select_set(True)
    bpy.context.view_layer.objects.active = bell_dome
    bpy.ops.object.join()
    bell_mesh = bpy.context.active_object
    bell_mesh.name = "Reindeer_GoldenBell"
    bell_mesh.data.materials.append(mats["bell_gold"])
    created.append(bell_mesh)

    # Crisp dark keyhole slit on front face of golden bell
    kh_c = _add_ellipsoid((0.0, bell_y - 0.087, bell_z - 0.004), (0.018, 0.012, 0.018), (0, 0, 0), 12, 8)
    kh_s = _add_ellipsoid((0.0, bell_y - 0.085, bell_z - 0.028), (0.009, 0.012, 0.024), (0, 0, 0), 10, 8)
    bpy.ops.object.select_all(action="DESELECT")
    kh_c.select_set(True)
    kh_s.select_set(True)
    bpy.context.view_layer.objects.active = kh_c
    bpy.ops.object.join()
    kh_mesh = bpy.context.active_object
    kh_mesh.name = "Reindeer_BellKeyhole"
    ru.shade_smooth(kh_mesh)
    kh_mesh.data.materials.append(mats["dark_eye"])
    created.append(kh_mesh)
    return created


def build_reindeer_body_and_paws(mats):
    """Seated tan reindeer onesie torso with cozy thigh creases, prominent cream fleece cuffs,
    chunky 3-toe front paws, outer hind paws, and fluffy taupe tail."""
    created = []
    body_parts = [
        _add_ellipsoid((0.0, 0.02, 0.245), (0.240, 0.225, 0.215)),
        _add_ellipsoid((-0.225, -0.01, 0.195), (0.118, 0.128, 0.095), (0, 0.22, 0)),
        _add_ellipsoid((0.225, -0.01, 0.195), (0.118, 0.128, 0.095), (0, -0.22, 0)),
        _add_ellipsoid((-0.255, -0.02, 0.125), (0.112, 0.120, 0.082)),
        _add_ellipsoid((0.255, -0.02, 0.125), (0.112, 0.120, 0.082)),
        _add_ellipsoid((-0.110, -0.130, 0.185), (0.098, 0.105, 0.128)),
        _add_ellipsoid((0.110, -0.130, 0.185), (0.098, 0.105, 0.128)),
    ]
    body = npb.fuse_and_sculpt_voxel(
        body_parts, "Reindeer_OnesieBody", mats["reindeer_tan"],
        voxel_size=0.016, smooth_iters=6, smooth_factor=0.52, decimate_ratio=0.36
    )
    created.append(body)

    # Prominent fluffy cream fleece cuffs around both front wrists!
    cuff_parts = []
    for side in (-1.0, 1.0):
        cx, cy, cz = side * 0.112, -0.155, 0.138
        for i in range(10):
            a = (i / 10.0) * math.tau
            cuff_parts.append(_add_ellipsoid(
                (cx + math.cos(a) * 0.092, cy + math.sin(a) * 0.092, cz),
                (0.044, 0.044, 0.042), (0, 0, 0), 10, 8
            ))
    cuffs = npb.fuse_and_sculpt_voxel(
        cuff_parts, "Reindeer_FleeceCuffs", mats["cream_fleece"],
        voxel_size=0.014, smooth_iters=5, smooth_factor=0.50, decimate_ratio=0.38
    )
    created.append(cuffs)

    # Four chunky rounded cream paws (2 bold 3-toe front paws + 2 plump outer hind paws)
    paw_objs = [
        npb.build_rounded_paw(mats, (-0.112, -0.175, 0.0), scale=1.18, yaw=0.05, show_toes=True, name="Paw_FL"),
        npb.build_rounded_paw(mats, (0.112, -0.175, 0.0), scale=1.18, yaw=-0.05, show_toes=True, name="Paw_FR"),
        npb.build_rounded_paw(mats, (-0.280, -0.045, 0.008), scale=1.12, yaw=0.32, show_toes=False, name="Paw_BL"),
        npb.build_rounded_paw(mats, (0.280, -0.045, 0.008), scale=1.12, yaw=-0.32, show_toes=False, name="Paw_BR"),
    ]
    bpy.ops.object.select_all(action="DESELECT")
    for p in paw_objs:
        p.select_set(True)
    bpy.context.view_layer.objects.active = paw_objs[0]
    bpy.ops.object.join()
    paws = bpy.context.active_object
    paws.name = "Reindeer_Paws"
    created.append(paws)

    # Fluffy taupe tail peeking out cleanly on viewer's right (+X)
    tail = npb.build_fluffy_tail(mats, loc=(0.335, 0.085, 0.185), scale=1.12)
    created.append(tail)
    return created


def main():
    ru.reset_scene()
    mats = npb.make_nompong_materials()
    # Slightly richer warm-taupe nose rim so white oval nose reads crisply at all angles
    mats["nose_rim"] = ru.make_pbr_mat("NP_NoseRim", ru.hex_rgba("#8A7264"), roughness=0.72, metallic=0.0)

    all_objs = []
    # Core NomPong head centered cleanly INSIDE the hood arch with unobstructed cream forehead!
    head_dict = npb.build_nompong_head(
        mats, center=(0.0, -0.035, 0.605), scale=1.00, expression="happy",
        voxel_size=0.018, decimate_ratio=0.22, include_ears=False
    )
    all_objs.extend(head_dict.values())

    # Custom forward-framed long drooping floppy taupe ears emerging cleanly below the hood arch!
    ear_meshes = []
    for side in (-1.0, 1.0):
        eparts = [
            _add_ellipsoid(
                (side * 0.345, -0.045, 0.545), (0.102, 0.105, 0.195),
                (math.radians(4), side * math.radians(-18), side * math.radians(-6))
            ),
            _add_ellipsoid(
                (side * 0.390, -0.055, 0.435), (0.112, 0.100, 0.115),
                (0.0, side * math.radians(-12), 0.0)
            ),
        ]
        for k in range(5):
            frac = k / 4.0
            ex = side * (0.345 + 0.085 * frac)
            ez = 0.655 - 0.255 * frac
            ey = -0.055
            er = 0.068 + 0.014 * math.sin(frac * math.pi)
            eparts.append(_add_ellipsoid((ex, ey, ez), (er, er * 0.90, er * 1.06), (0, 0, 0), 12, 8))
        ear_meshes.append(npb.fuse_and_sculpt_voxel(
            eparts, f"NomPong_Ear_{'R' if side > 0 else 'L'}", mats["taupe_fur"],
            voxel_size=0.019, smooth_iters=6, smooth_factor=0.52, decimate_ratio=0.24
        ))
    bpy.ops.object.select_all(action="DESELECT")
    for em in ear_meshes:
        em.select_set(True)
    bpy.context.view_layer.objects.active = ear_meshes[0]
    bpy.ops.object.join()
    ears_obj = bpy.context.active_object
    ears_obj.name = "NomPong_Ears"
    all_objs.append(ears_obj)

    # Reindeer costume layers
    all_objs.extend(build_reindeer_hood(mats))
    all_objs.append(build_antlers(mats))
    all_objs.extend(build_holly_sprig(mats))
    all_objs.extend(build_scarf_and_bell(mats))
    all_objs.extend(build_reindeer_body_and_paws(mats))

    # Compact brass ornament bail loop nestled cleanly on top crown of hood (no awkward tall antenna!)
    bpy.context.view_layer.update()
    mins, maxs = ru.get_mesh_bounds(all_objs)
    hood_top = 1.055
    # Slim curved gold hanging bail rising gently from hood crown to just clear top anchor
    loop_top = maxs.z + 0.012
    # Compact ring at top + delicate twin gold bail wires curving down into hood crown
    loop = ru.add_hanging_loop(
        "Reindeer_HangingLoop", z_top=loop_top, radius=0.040, tube_radius=0.0085, mat=mats["brass_gold"]
    )
    loop.location.y = 0.055
    # Small brass ornament bead collar on top of hood crown
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.036, depth=0.025, location=(0.0, 0.055, hood_top + 0.005))
    cap = bpy.context.active_object
    ru.shade_smooth(cap)
    cap.data.materials.append(mats["brass_gold"])
    # Fine gold ornament wire linking hood crown bead to top hanging ring
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.0065, depth=(loop_top - hood_top - 0.075),
                                        location=(0.0, 0.055, (hood_top + loop_top - 0.075) * 0.5))
    wire = bpy.context.active_object
    ru.shade_smooth(wire)
    wire.data.materials.append(mats["brass_gold"])
    bpy.ops.object.select_all(action="DESELECT")
    for o in (loop, cap, wire):
        o.select_set(True)
    bpy.context.view_layer.objects.active = loop
    bpy.ops.object.join()
    all_objs.append(bpy.context.active_object)

    # Normalize to strict Hanging Anchor Standard (Y-up, origin at top of hanging loop, geometry below Y <= 0)
    all_objs = ru.normalize_hanging_anchor(all_objs, target_height=1.24, add_loop=False)

    # Render all 5 required angles (front, left, right, back, three-quarter)
    ru.render_angles(
        all_objs, "nompong-reindeer",
        res=640, samples=32, bg_color=(0.95, 0.91, 0.87, 1.0)
    )

    # Save editable .blend and export optimized runtime .glb
    blend_path, glb_path = ru.export_blend_and_glb(all_objs, "nompong-reindeer")
    print(f"[NomPongReindeer v2] Exported {glb_path} ({glb_path.stat().st_size} bytes)")

    # Render real-GLB thumbnail directly from the exported GLB
    thumb_path = ru.THUMBS_DIR / "nompong-reindeer.png"
    ru.render_glb_thumbnail(glb_path, thumb_path, res=384, samples=28, az_deg=18, el_deg=8)
    print(f"[NomPongReindeer v2] Rendered real-GLB thumbnail: {thumb_path}")


if __name__ == "__main__":
    main()
