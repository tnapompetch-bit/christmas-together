"""Validates all exported GLB models in assets/models/ (triangle counts, materials, textures,
bounding boxes, hanging anchor at Y=0 top of loop, file size) and builds assets/manifest.json.
"""
import json
import struct
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = REPO_ROOT / "assets" / "models"
THUMBS_DIR = REPO_ROOT / "assets" / "thumbnails"
BLEND_DIR = REPO_ROOT / "asset-pipeline" / "blend"
MANIFEST_PATH = REPO_ROOT / "assets" / "manifest.json"


def inspect_glb(glb_path: Path) -> dict:
    raw = glb_path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF":
        raise ValueError(f"Not a valid GLB file: {glb_path}")
    chunk_len, chunk_type = struct.unpack_from("<II", raw, 12)
    doc = json.loads(raw[20:20 + chunk_len].decode("utf-8"))

    accessors = doc.get("accessors", [])
    meshes = doc.get("meshes", [])
    materials = doc.get("materials", [])
    images = doc.get("images", [])

    total_tris = 0
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    mesh_count = len(meshes)

    for m in meshes:
        for prim in m.get("primitives", []):
            if "indices" in prim:
                acc = accessors[prim["indices"]]
                total_tris += acc["count"] // 3
            elif "POSITION" in prim.get("attributes", {}):
                acc = accessors[prim["attributes"]["POSITION"]]
                total_tris += acc["count"] // 3
            pos_idx = prim.get("attributes", {}).get("POSITION")
            if pos_idx is not None:
                pacc = accessors[pos_idx]
                if "min" in pacc and "max" in pacc:
                    for k in range(3):
                        mins[k] = min(mins[k], pacc["min"][k])
                        maxs[k] = max(maxs[k], pacc["max"][k])

    # Inspect embedded PNG/JPEG image sizes if present
    bin_offset = 20 + chunk_len
    bin_data = b""
    if bin_offset + 8 <= len(raw):
        blen, btype = struct.unpack_from("<II", raw, bin_offset)
        bin_data = raw[bin_offset + 8:bin_offset + 8 + blen]

    tex_dims = []
    buffer_views = doc.get("bufferViews", [])
    for img in images:
        bv_idx = img.get("bufferView")
        if bv_idx is not None and bin_data:
            bv = buffer_views[bv_idx]
            off = bv.get("byteOffset", 0)
            chunk = bin_data[off:off + bv["byteLength"]]
            if chunk[:8] == b"\x89PNG\r\n\x1a\n":
                w, h = struct.unpack_from(">II", chunk, 16)
                tex_dims.append([w, h])
            else:
                tex_dims.append([0, 0])

    return {
        "triangles": int(total_tris),
        "mesh_count": int(mesh_count),
        "materials": len(materials),
        "texture_dimensions": tex_dims if tex_dims else None,
        "file_size_bytes": glb_path.stat().st_size,
        "bounds_min": [round(v, 4) for v in mins],
        "bounds_max": [round(v, 4) for v in maxs],
        "anchor_top_y": round(maxs[1], 4),
        "hanging_anchor_valid": abs(maxs[1]) < 0.03 and mins[1] < -0.2,
    }


CATALOG_SPECS = [
    # Classic Christmas Collection (10 core designs)
    ("classic-bauble", "Premium Bauble", "classic", "ball", "Stage 1 ribbed bauble draft + museum molded glass references", 1.0,
     "Refined in Blender 4.3: welded UV seam normals, 1024px gilded PBR Albedo/ORM/Bump maps, bottom brass finial."),
    ("classic-bell", "Golden Bell", "classic", "bell", "Classic embossed holiday sleigh/church bell direction", 1.0,
     "Lathed flared brass bell with scalloped filigree rim, internal clapper, red velvet bow, and top loop."),
    ("classic-gift", "Gift Box", "classic", "gift", "Classic ribbon-wrapped holiday gift box direction", 0.95,
     "Beveled glossy gift box with separate lid overhang, crossed satin gold ribbons, multi-loop bow, and brass loop."),
    ("classic-snowflake", "Snowflake", "classic", "snow", "Six-fold crystalline winter snowflake ornament", 1.05,
     "Six-fold symmetrical faceted crystal snowflake with layered branches, central ice jewel, and hanging loop."),
    ("classic-gingerbread", "Gingerbread", "classic", None, "Classic frosted gingerbread cookie ornament", 1.0,
     "Sculpted beveled cookie silhouette with raised royal icing trim, gumdrop buttons, bow tie, and smile."),
    ("classic-candy-cane", "Candy Cane", "classic", "candy", "Classic swirled peppermint candy cane ornament", 1.05,
     "Smooth curved cane with UV-mapped glossy peppermint spiral stripes, festive holly bow, and brass loop."),
    ("classic-star", "Golden Star", "classic", "star", "Faceted five-pointed dimensional holiday star", 1.0,
     "Sharp faceted 3D five-point gold star with beveled ridges, recessed center filigree gem, and hanging loop."),
    ("classic-stocking", "Christmas Stocking", "classic", None, "Classic knit holiday stocking with plush cuff", 1.0,
     "Curved organic stocking with sculpted fluffy fleece cuff, heel/toe patches, candy peek-out, and loop."),
    ("classic-nutcracker", "Nutcracker", "classic", None, "Classic painted wooden soldier nutcracker ornament", 1.12,
     "Miniature toy soldier with tall shako hat, sculpted beard/mustache, gold-braided tunic, boots, and loop."),
    ("classic-snow-globe", "Snow Globe", "classic", None, "Miniature holiday glass snow globe ornament", 1.0,
     "Clear refractive glass dome enclosing miniature evergreen tree and snow base atop decorative gold pedestal."),

    # NomPong 3D Collection (Flagship + 8 variants)
    ("nompong-reindeer", "NomPong Reindeer", "nompong-3d", "nompong", "references/original/nompong_raindeer 1.webp", 1.15,
     "Flagship sculpted NomPong Reindeer; side/rear views conservatively reconstructed from front reference."),
    ("nompong-original", "NomPong Original", "nompong-3d", None, "references/cropped/nompong-original.png", 1.10,
     "Seated bare NomPong with sculpted fur clumps, white oval nose, floppy taupe ears, and red tongue."),
    ("nompong-santa-hat", "NomPong Santa Hat", "nompong-3d", None, "references/cropped/nompong-santa-hat.png", 1.12,
     "Seated NomPong wearing plush red Santa hat with cream fleece brim, pom-pom, and holly sprig."),
    ("nompong-fat-santa", "NomPong Fat Santa", "nompong-3d", None, "references/cropped/nompong-fat-santa.png", 1.16,
     "Chubby NomPong Fat Santa preserving oversized exposed belly, red jacket, brown belt with gold buckle, and Santa hat."),
    ("nompong-sleeping", "NomPong Sleeping", "nompong-3d", None, "references/cropped/nompong-sleeping.png", 1.08,
     "Lying sleepy NomPong with resting paws, closed crescent eyes, and red Santa hat."),
    ("nompong-greeting", "NomPong Greeting", "nompong-3d", None, "references/cropped/nompong-greeting.png", 1.12,
     "Seated NomPong happily waving one raised cream paw with cheerful expression."),
    ("nompong-gift", "NomPong Gift", "nompong-3d", None, "references/cropped/nompong-gift.png", 1.10,
     "Playful reclining NomPong resting paws on a red Christmas gift box with golden bow."),
    ("nompong-star", "NomPong Star", "nompong-3d", None, "references/cropped/nompong-star.png", 1.14,
     "Standing NomPong reaching up with both paws holding a glowing golden Christmas star."),
    ("nompong-love", "NomPong Love", "nompong-3d", None, "references/cropped/nompong-love.png", 1.12,
     "Seated NomPong hugging a plump red heart with visible sculpted taupe paw-pad details on hind feet."),
]


def main():
    assets = []
    for asset_id, name, category, legacy_key, source_ref, rec_scale, notes in CATALOG_SPECS:
        glb_path = MODELS_DIR / f"{asset_id}.glb"
        thumb_path = THUMBS_DIR / f"{asset_id}.png"
        blend_path = BLEND_DIR / f"{asset_id}.blend"
        if not glb_path.exists():
            continue
        metrics = inspect_glb(glb_path)
        assets.append({
            "id": asset_id,
            "displayName": name,
            "category": category,
            "legacyKey": legacy_key,
            "sourceReference": source_ref,
            "sourceBlend": f"asset-pipeline/blend/{asset_id}.blend" if blend_path.exists() else None,
            "glbPath": f"./assets/models/{asset_id}.glb",
            "thumbnailPath": f"./assets/thumbnails/{asset_id}.png" if thumb_path.exists() else None,
            "triangles": metrics["triangles"],
            "meshCount": metrics["mesh_count"],
            "materials": metrics["materials"],
            "textureDimensions": metrics["texture_dimensions"],
            "fileSizeBytes": metrics["file_size_bytes"],
            "hangingAnchor": {
                "coordinateSystem": "Three.js Y-up",
                "anchorPoint": [0, 0, 0],
                "boundsMin": metrics["bounds_min"],
                "boundsMax": metrics["bounds_max"],
                "valid": metrics["hanging_anchor_valid"],
            },
            "recommendedScale": rec_scale,
            "visualReviewStatus": "DRAFT_AWAITING_HUMAN_APPROVAL",
            "productionReadiness": "DRAFT",
            "knownLimitations": notes,
        })

    manifest = {
        "schemaVersion": "2.0.0",
        "stage": "Stage 2 — Blender 4.3 Asset Pipeline (Draft pending human visual approval)",
        "hangingAnchorStandard": "Three.js Y-up, origin (0,0,0) at top of hanging loop, geometry hangs below Y <= 0, forward faces +Z.",
        "assetCount": len(assets),
        "assets": assets,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[Manifest] Wrote {len(assets)} assets to {MANIFEST_PATH}")
    for a in assets:
        print(
            f"  {a['id']:22s} | {a['triangles']:6d} tris | {a['materials']:2d} mats | "
            f"{a['fileSizeBytes']/1024:6.1f} KB | anchorY={a['hangingAnchor']['boundsMax'][1]:+.4f} "
            f"valid={a['hangingAnchor']['valid']}"
        )


if __name__ == "__main__":
    main()
