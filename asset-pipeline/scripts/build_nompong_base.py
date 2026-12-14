"""Reusable sculpted NomPong character anatomy & organic fur-clump library for Blender 4.3+.
All organic fur volumes use Voxel Remesh + Corrective/Laplacian Smoothing to produce
continuous, seamless collectible art-toy meshes (never overlapping raw spheres).
Coordinate convention: Blender Z-up, front faces -Y, viewer's left = -X, viewer's right = +X.
"""
import bpy
import bmesh
import math
import sys
from pathlib import Path
from mathutils import Vector, Euler

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import render_utils as ru


def make_nompong_materials():
    """Authoritative NomPong color palette sampled directly from original references."""
    return {
        "cream_fur": ru.make_pbr_mat("NP_CreamFur", ru.hex_rgba("#FFF6EE"), roughness=0.80, metallic=0.0),
        "cream_fleece": ru.make_pbr_mat("NP_CreamFleece", ru.hex_rgba("#F3DEC5"), roughness=0.88, metallic=0.0),
        "taupe_fur": ru.make_pbr_mat("NP_TaupeFur", ru.hex_rgba("#AC8773"), roughness=0.84, metallic=0.0),
        "white_nose": ru.make_pbr_mat("NP_WhiteNose", ru.hex_rgba("#FFFFFF"), roughness=0.20, metallic=0.0, coat=0.55, coat_rough=0.12),
        "nose_rim": ru.make_pbr_mat("NP_NoseRim", ru.hex_rgba("#7A6356"), roughness=0.72, metallic=0.0),
        "dark_eye": ru.make_pbr_mat("NP_DarkEye", ru.hex_rgba("#231510"), roughness=0.08, metallic=0.0, coat=0.90, coat_rough=0.04),
        "mouth_line": ru.make_pbr_mat("NP_MouthLine", ru.hex_rgba("#4A2F24"), roughness=0.62, metallic=0.0),
        "tongue_red": ru.make_pbr_mat("NP_TongueRed", ru.hex_rgba("#EE4E41"), roughness=0.30, metallic=0.0, coat=0.40, coat_rough=0.18),
        "paw_pad": ru.make_pbr_mat("NP_PawPad", ru.hex_rgba("#A37E6D"), roughness=0.62, metallic=0.0),
        "reindeer_tan": ru.make_pbr_mat("NP_ReindeerTan", ru.hex_rgba("#D98E58"), roughness=0.76, metallic=0.0),
        "reindeer_inner_ear": ru.make_pbr_mat("NP_ReindeerInnerEar", ru.hex_rgba("#FAE5CC"), roughness=0.82, metallic=0.0),
        "antler_brown": ru.make_pbr_mat("NP_AntlerBrown", ru.hex_rgba("#8A5038"), roughness=0.68, metallic=0.0),
        "santa_red": ru.make_pbr_mat("NP_SantaRed", ru.hex_rgba("#E03A33"), roughness=0.74, metallic=0.0),
        "scarf_red": ru.make_pbr_mat("NP_ScarfRed", ru.hex_rgba("#E53E35"), roughness=0.78, metallic=0.0),
        "holly_green": ru.make_pbr_mat("NP_HollyGreen", ru.hex_rgba("#649B44"), roughness=0.48, metallic=0.0, coat=0.22),
        "berry_red": ru.make_pbr_mat("NP_BerryRed", ru.hex_rgba("#E33128"), roughness=0.14, metallic=0.0, coat=0.80, coat_rough=0.06),
        "bell_gold": ru.make_pbr_mat("NP_BellGold", ru.hex_rgba("#F5C358"), roughness=0.24, metallic=0.84, coat=0.20),
        "brass_gold": ru.make_pbr_mat("NP_BrassGold", ru.hex_rgba("#DDB157"), roughness=0.25, metallic=0.88),
        "belt_brown": ru.make_pbr_mat("NP_BeltBrown", ru.hex_rgba("#5C3A28"), roughness=0.52, metallic=0.05),
        "belly_skin": ru.make_pbr_mat("NP_BellySkin", ru.hex_rgba("#F6DFC9"), roughness=0.78, metallic=0.0),
        "star_yellow": ru.make_pbr_mat("NP_StarYellow", ru.hex_rgba("#FCD562"), roughness=0.30, metallic=0.20, coat=0.35),
        "heart_red": ru.make_pbr_mat("NP_HeartRed", ru.hex_rgba("#E83F3C"), roughness=0.36, metallic=0.0, coat=0.35),
    }


def _add_ellipsoid(loc, scale, rot=(0, 0, 0), segs=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1.0, location=loc)
    obj = bpy.context.active_object
    obj.scale = scale
    obj.rotation_euler = rot
    return obj


def fuse_and_sculpt_voxel(objs, name, material, voxel_size=0.014, smooth_iters=8, smooth_factor=0.55,
                          decimate_ratio=None, adaptivity=0.0025):
    """Join blocking forms and fuse them into ONE seamless, continuous organic sculpted mesh
    using Voxel Remesh + Smooth + optional Decimate."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(objs) > 1:
        bpy.ops.object.join()
    mesh_obj = bpy.context.active_object
    mesh_obj.name = name

    # Voxel Remesh fuses all overlapping lobes into one watertight organic clay sculpt
    rem = mesh_obj.modifiers.new("VoxelRemesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = voxel_size
    rem.adaptivity = adaptivity
    rem.use_smooth_shade = True

    sm = mesh_obj.modifiers.new("Smooth", "SMOOTH")
    sm.factor = smooth_factor
    sm.iterations = smooth_iters

    if decimate_ratio is not None and decimate_ratio < 0.99:
        dec = mesh_obj.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = decimate_ratio

    ru.apply_all_modifiers(mesh_obj)
    ru.shade_smooth(mesh_obj)
    mesh_obj.data.materials.clear()
    mesh_obj.data.materials.append(material)
    return mesh_obj


def add_fur_cloud_ring(parts, center, rx, ry, rz, count, blob_r, z_offset=0.0, phase=0.0,
                       tilt_x=0.0, y_plane=None):
    """Helper to distribute soft fur-clump lobes that will be Voxel Remeshed into a scalloped plush edge."""
    for i in range(count):
        a = (i / count) * math.tau + phase
        px = center[0] + math.cos(a) * rx
        pz = center[2] + math.sin(a) * rz + z_offset
        py = y_plane if y_plane is not None else (center[1] + math.sin(a) * ry)
        s = blob_r * (0.92 + 0.14 * math.sin(i * 2.17))
        parts.append(_add_ellipsoid((px, py, pz), (s * 1.05, s * 0.85, s * 0.98), (tilt_x, 0, 0), 14, 10))


def build_nompong_head(mats, center=(0.0, 0.0, 0.54), scale=1.0, expression="happy",
                       voxel_size=0.013, decimate_ratio=0.42, include_ears=True, ear_spread=1.0):
    """Builds NomPong's signature oversized fluffy cream-white head, wide cloud muzzle,
    small dark eyes nestled above the cheeks, WHITE oval nose, red tongue, and floppy taupe ears.
    Returns dict of created mesh objects."""
    cx, cy, cz = center
    s = scale
    created = {}

    # 1. Continuous Sculpted Fluffy Head + Oversized Puffy Muzzle (fused via Voxel Remesh)
    head_parts = []
    # Core cranial dome (slightly wider & softer pear-mochi profile)
    head_parts.append(_add_ellipsoid((cx, cy + 0.02 * s, cz + 0.03 * s), (0.315 * s, 0.285 * s, 0.285 * s)))
    # Lower cheek fullness (broadens the bottom half like the illustration)
    head_parts.append(_add_ellipsoid((cx, cy - 0.01 * s, cz - 0.06 * s), (0.335 * s, 0.275 * s, 0.215 * s)))
    # Forehead soft fur cloud lobes (front-facing gentle scallop arc)
    for i in range(9):
        t = (i / 8.0) * math.pi  # 0 (right) to pi (left) across top
        ang = t
        px = cx + math.cos(ang) * 0.255 * s
        pz = cz + 0.03 * s + math.sin(ang) * 0.235 * s
        py = cy - 0.05 * s - math.sin(ang) * 0.04 * s
        r = (0.105 + 0.012 * (i % 2)) * s
        head_parts.append(_add_ellipsoid((px, py, pz), (r * 1.08, r * 0.96, r * 1.04), (0, 0, 0), 14, 10))
    # Back-of-head soft plush fullness (conservative clean rear)
    head_parts.append(_add_ellipsoid((cx, cy + 0.08 * s, cz + 0.01 * s), (0.30 * s, 0.24 * s, 0.27 * s)))

    # SIGNATURE WIDE PUFFY MUZZLE (pillow cloud spanning ~76% of face width)
    # Left & right wide cheek-muzzle puffs
    for side in (-1.0, 1.0):
        head_parts.append(_add_ellipsoid(
            (cx + side * 0.145 * s, cy - 0.155 * s, cz - 0.085 * s),
            (0.165 * s, 0.145 * s, 0.132 * s),
            (0.0, 0.0, side * 0.12)
        ))
        # Outer scalloped cheek fluff tuft
        head_parts.append(_add_ellipsoid(
            (cx + side * 0.255 * s, cy - 0.095 * s, cz - 0.095 * s),
            (0.105 * s, 0.105 * s, 0.105 * s)
        ))
        # Upper cheek ridge right under eye (creates adorable smiling eye tuck!)
        head_parts.append(_add_ellipsoid(
            (cx + side * 0.115 * s, cy - 0.205 * s, cz - 0.032 * s),
            (0.115 * s, 0.105 * s, 0.085 * s)
        ))
    # Central upper muzzle bridge (where the white oval nose sits)
    head_parts.append(_add_ellipsoid(
        (cx, cy - 0.215 * s, cz - 0.055 * s),
        (0.155 * s, 0.135 * s, 0.118 * s)
    ))
    # Soft scalloped lower chin puff
    head_parts.append(_add_ellipsoid(
        (cx, cy - 0.175 * s, cz - 0.148 * s),
        (0.175 * s, 0.130 * s, 0.095 * s)
    ))
    for side in (-1.0, 1.0):
        head_parts.append(_add_ellipsoid(
            (cx + side * 0.085 * s, cy - 0.165 * s, cz - 0.155 * s),
            (0.095 * s, 0.095 * s, 0.075 * s)
        ))

    head_mesh = fuse_and_sculpt_voxel(
        head_parts, "NomPong_Head", mats["cream_fur"],
        voxel_size=voxel_size * s, smooth_iters=8, smooth_factor=0.58,
        decimate_ratio=decimate_ratio
    )
    created["head"] = head_mesh

    # 2. Small Dark Eyes (nestled right on upper ridge of puffy muzzle)
    eye_objs = []
    for side in (-1.0, 1.0):
        if expression == "sleeping":
            # Gently curved closed sleeping crescent lines
            bpy.ops.mesh.primitive_torus_add(
                major_segments=20, minor_segments=8,
                major_radius=0.044 * s, minor_radius=0.011 * s,
                location=(cx + side * 0.125 * s, cy - 0.258 * s, cz + 0.008 * s),
                rotation=(math.radians(82), 0.0, side * math.radians(14))
            )
            eye = bpy.context.active_object
            eye.scale = (1.15, 0.55, 0.72)
            bpy.ops.object.transform_apply(scale=True)
        elif expression == "happy_squint":
            # Happy curved arc eyes (Love / Greeting / Fat Santa)
            eye = _add_ellipsoid(
                (cx + side * 0.128 * s, cy - 0.262 * s, cz + 0.012 * s),
                (0.042 * s, 0.024 * s, 0.022 * s),
                (math.radians(10), side * math.radians(-16), side * math.radians(-18)),
                18, 12
            )
        else:
            # Signature small dark oval/bean eyes peeking over the puffy cheeks
            eye = _add_ellipsoid(
                (cx + side * 0.128 * s, cy - 0.272 * s, cz + 0.015 * s),
                (0.044 * s, 0.032 * s, 0.036 * s),
                (math.radians(12), side * math.radians(-15), side * math.radians(-18)),
                18, 12
            )
        ru.shade_smooth(eye)
        eye.data.materials.append(mats["dark_eye"])
        eye_objs.append(eye)
    bpy.ops.object.select_all(action="DESELECT")
    for eo in eye_objs:
        eo.select_set(True)
    bpy.context.view_layer.objects.active = eye_objs[0]
    bpy.ops.object.join()
    eyes_mesh = bpy.context.active_object
    eyes_mesh.name = "NomPong_Eyes"
    created["eyes"] = eyes_mesh

    # 3. SIGNATURE WHITE OVAL NOSE (never black!) with crisp delicate warm-taupe bezel so it pops cleanly
    nose_rim = _add_ellipsoid(
        (cx, cy - 0.335 * s, cz - 0.038 * s),
        (0.072 * s, 0.034 * s, 0.050 * s),
        (math.radians(8), 0.0, 0.0), 22, 14
    )
    ru.shade_smooth(nose_rim)
    nose_rim.name = "NomPong_NoseRim"
    nose_rim.data.materials.append(mats["nose_rim"])
    created["nose_rim"] = nose_rim

    nose = _add_ellipsoid(
        (cx, cy - 0.347 * s, cz - 0.035 * s),
        (0.064 * s, 0.038 * s, 0.044 * s),
        (math.radians(6), 0.0, 0.0), 24, 16
    )
    ru.shade_smooth(nose)
    nose.name = "NomPong_WhiteNose"
    nose.data.materials.append(mats["white_nose"])
    created["nose"] = nose

    # 4. Cute Curved Upper Mouth Notch & Small Red Tongue
    mouth_parts = []
    for side in (-1.0, 1.0):
        # Curved dark-brown mouth lip sides forming inverted-V smile above tongue
        mouth_parts.append(_add_ellipsoid(
            (cx + side * 0.023 * s, cy - 0.328 * s, cz - 0.125 * s),
            (0.030 * s, 0.016 * s, 0.012 * s),
            (0.0, side * math.radians(-38), side * math.radians(15)), 12, 8
        ))
    # Small dark mouth shadow recess behind tongue
    mouth_parts.append(_add_ellipsoid(
        (cx, cy - 0.320 * s, cz - 0.138 * s),
        (0.036 * s, 0.018 * s, 0.026 * s), (0, 0, 0), 12, 8
    ))
    bpy.ops.object.select_all(action="DESELECT")
    for mp in mouth_parts:
        mp.select_set(True)
    bpy.context.view_layer.objects.active = mouth_parts[0]
    bpy.ops.object.join()
    mouth_mesh = bpy.context.active_object
    mouth_mesh.name = "NomPong_Mouth"
    ru.shade_smooth(mouth_mesh)
    mouth_mesh.data.materials.append(mats["mouth_line"])
    created["mouth"] = mouth_mesh

    tongue = _add_ellipsoid(
        (cx, cy - 0.332 * s, cz - 0.150 * s),
        (0.037 * s, 0.024 * s, 0.038 * s),
        (math.radians(-18), 0.0, 0.0), 18, 12
    )
    ru.shade_smooth(tongue)
    tongue.name = "NomPong_Tongue"
    tongue.data.materials.append(mats["tongue_red"])
    created["tongue"] = tongue

    # 5. Long Drooping Taupe-Brown Floppy Ears (continuous scalloped fur sculpt)
    if include_ears:
        ear_meshes = []
        for side in (-1.0, 1.0):
            eparts = []
            # Main teardrop ear body hanging down & gently flaring outward
            eparts.append(_add_ellipsoid(
                (cx + side * (0.315 * ear_spread) * s, cy + 0.01 * s, cz - 0.055 * s),
                (0.105 * s, 0.115 * s, 0.195 * s),
                (math.radians(6), side * math.radians(-20), side * math.radians(-8))
            ))
            # Lower fuller rounded ear tip
            eparts.append(_add_ellipsoid(
                (cx + side * (0.365 * ear_spread) * s, cy - 0.01 * s, cz - 0.165 * s),
                (0.115 * s, 0.105 * s, 0.115 * s),
                (0.0, side * math.radians(-12), 0.0)
            ))
            # Sculpted scalloped fur tufts along outer ear silhouette
            for k in range(5):
                frac = k / 4.0
                ex = cx + side * (0.315 + 0.085 * frac) * ear_spread * s
                ez = cz + (0.06 - 0.26 * frac) * s
                ey = cy - 0.015 * s
                er = (0.068 + 0.015 * math.sin(frac * math.pi)) * s
                eparts.append(_add_ellipsoid((ex, ey, ez), (er, er * 0.92, er * 1.08), (0, 0, 0), 12, 10))
            ear_m = fuse_and_sculpt_voxel(
                eparts, f"NomPong_Ear_{'R' if side > 0 else 'L'}", mats["taupe_fur"],
                voxel_size=0.015 * s, smooth_iters=6, smooth_factor=0.55, decimate_ratio=0.42
            )
            ear_meshes.append(ear_m)
        bpy.ops.object.select_all(action="DESELECT")
        for em in ear_meshes:
            em.select_set(True)
        bpy.context.view_layer.objects.active = ear_meshes[0]
        bpy.ops.object.join()
        ears_mesh = bpy.context.active_object
        ears_mesh.name = "NomPong_Ears"
        created["ears"] = ears_mesh

    return created


def build_fluffy_tail(mats, loc=(0.28, 0.12, 0.16), scale=1.0, rot=(0, 0, 0)):
    """Sculpts NomPong's cute fluffy taupe-brown tail using fused fur lobes."""
    x, y, z = loc
    s = scale
    parts = [
        _add_ellipsoid((x, y, z), (0.092 * s, 0.088 * s, 0.105 * s), rot),
        _add_ellipsoid((x + 0.035 * s, y + 0.01 * s, z + 0.055 * s), (0.072 * s, 0.072 * s, 0.078 * s)),
        _add_ellipsoid((x + 0.048 * s, y - 0.01 * s, z - 0.018 * s), (0.068 * s, 0.068 * s, 0.072 * s)),
        _add_ellipsoid((x + 0.015 * s, y + 0.038 * s, z + 0.02 * s), (0.068 * s, 0.068 * s, 0.072 * s)),
    ]
    return fuse_and_sculpt_voxel(
        parts, "NomPong_Tail", mats["taupe_fur"],
        voxel_size=0.014 * s, smooth_iters=6, smooth_factor=0.55, decimate_ratio=0.45
    )


def build_rounded_paw(mats, loc, scale=1.0, yaw=0.0, show_toes=True, name="NomPong_Paw"):
    """Builds a chunky rounded plush paw with subtle 3-toe contour."""
    x, y, z = loc
    s = scale
    parts = [
        _add_ellipsoid((x, y, z + 0.065 * s), (0.088 * s, 0.102 * s, 0.072 * s), (0, 0, yaw)),
    ]
    if show_toes:
        for i, tx in enumerate((-0.042, 0.0, 0.042)):
            cy_off = -0.058 if i == 1 else -0.048
            # Rotate offset by yaw
            rx = tx * math.cos(yaw) - cy_off * math.sin(yaw)
            ry = tx * math.sin(yaw) + cy_off * math.cos(yaw)
            parts.append(_add_ellipsoid(
                (x + rx * s, y + ry * s, z + 0.046 * s),
                (0.040 * s, 0.052 * s, 0.044 * s), (0, 0, yaw), 12, 10
            ))
    return fuse_and_sculpt_voxel(
        parts, name, mats["cream_fur"],
        voxel_size=0.012 * s, smooth_iters=5, smooth_factor=0.50, decimate_ratio=0.45
    )


def build_seated_bare_body(mats, scale=1.0):
    """Builds NomPong's cute chubby seated cream-white puppy body + 4 paws + taupe tail."""
    s = scale
    parts = [
        # Round chubby seated torso
        _add_ellipsoid((0.0, 0.02 * s, 0.21 * s), (0.215 * s, 0.210 * s, 0.205 * s)),
        # Soft chest puff
        _add_ellipsoid((0.0, -0.09 * s, 0.24 * s), (0.165 * s, 0.135 * s, 0.145 * s)),
        # Plump haunches (left & right)
        _add_ellipsoid((-0.175 * s, 0.01 * s, 0.135 * s), (0.115 * s, 0.125 * s, 0.115 * s)),
        _add_ellipsoid((0.175 * s, 0.01 * s, 0.135 * s), (0.115 * s, 0.125 * s, 0.115 * s)),
        # Front seated legs descending to paws
        _add_ellipsoid((-0.092 * s, -0.115 * s, 0.145 * s), (0.088 * s, 0.095 * s, 0.135 * s)),
        _add_ellipsoid((0.092 * s, -0.115 * s, 0.145 * s), (0.088 * s, 0.095 * s, 0.135 * s)),
    ]
    # Include all 4 rounded paws cleanly fused into seated cream silhouette
    for px, py, yaw in ((-0.095, -0.165, 0.08), (0.095, -0.165, -0.08), (-0.215, -0.045, 0.35), (0.215, -0.045, -0.35)):
        parts.append(_add_ellipsoid((px * s, py * s, 0.062 * s), (0.085 * s, 0.096 * s, 0.068 * s), (0, 0, yaw)))
        for i, tx in enumerate((-0.036, 0.0, 0.036)):
            cy_off = -0.052 if i == 1 else -0.044
            rx = tx * math.cos(yaw) - cy_off * math.sin(yaw)
            ry = tx * math.sin(yaw) + cy_off * math.cos(yaw)
            parts.append(_add_ellipsoid(
                ((px + rx) * s, (py + ry) * s, 0.042 * s),
                (0.036 * s, 0.046 * s, 0.040 * s), (0, 0, yaw), 12, 8
            ))
    body = fuse_and_sculpt_voxel(
        parts, "NomPong_SeatedBody", mats["cream_fur"],
        voxel_size=0.013 * s, smooth_iters=7, smooth_factor=0.55, decimate_ratio=0.40
    )
    tail = build_fluffy_tail(mats, loc=(0.255 * s, 0.105 * s, 0.145 * s), scale=s)
    return [body, tail]
