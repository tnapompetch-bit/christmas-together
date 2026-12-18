"""
NomPong High-Fidelity Multi-View Reference Preparation Pipeline.

Reads the authoritative 2x2 turnaround sheets from C:\\Users\\Tanakrit\\Downloads\\Nompong
WITHOUT modifying or overwriting any original file, extracts individual Front, Left, Back,
and Right orthographic views, normalizes framing to consistent 1024x1024 studio squares,
generates a visual contact sheet, and writes a complete SHA-256 reference manifest
documenting duplicates and conflicts vs the original 2D illustrations.
"""

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SOURCE_DIR = Path(r"C:\Users\Tanakrit\Downloads\Nompong")
REPO_ROOT = Path(r"C:\Users\Tanakrit\.gemini\antigravity\scratch\christmas-together")
ORIG_2D_DIR = REPO_ROOT / "asset-pipeline" / "source-references" / "original"
OUT_VIEWS_ROOT = REPO_ROOT / "asset-pipeline" / "source-references" / "nompong-v2"
REPORTS_DIR = REPO_ROOT / "asset-pipeline" / "reports"
DOCS_DIR = REPO_ROOT / "docs"

# Authoritative mapping verified visually across all 13 files in Downloads\Nompong
CHARACTER_SPECS = [
    {
        "id": "nompong-reindeer",
        "displayName": "NomPong Reindeer",
        "benchmark": True,
        "selectedSheet": "Reindeer puppy 3D turnaround sheet-6.png",
        "alternateOrDuplicateSheets": [],
        "original2D": "nompong_raindeer 1.webp",
        "viewQuadrants": {"front": (0, 0), "left": (1, 0), "back": (0, 1), "right": (1, 1)},
        "conflicts": [
            "Antlers: original 2D illustration has 3-pronged antlers; turnaround sheet simplifies to 2-pronged rounded V-antlers.",
            "Scarf end: original 2D has red fringe tassels; turnaround sheet uses a cream fluffy cuff trim.",
            "Hood mouth: original 2D has a tiny 'w' mouth under the red hood nose; turnaround omits it.",
            "Multi-view consistency: Strong across all 4 views (holly & hanging scarf end consistently on character's left)."
        ],
    },
    {
        "id": "nompong-original",
        "displayName": "NomPong Original",
        "benchmark": False,
        "selectedSheet": "Cream Puppy 3D Turnaround Sheet.png",
        "alternateOrDuplicateSheets": ["Cream Puppy 3D Turnaround Sheet-1.png (exact SHA-256 byte duplicate)"],
        "original2D": "nompong_christmas_2 1.webp",
        "viewQuadrants": {"front": (0, 0), "left": (1, 0), "back": (0, 1), "right": (1, 1)},
        "conflicts": [
            "Minimal conflicts; highly faithful to original seated NomPong illustration.",
            "Minor note: front view shows tail peeking out on viewer's right while back view centers tail."
        ],
    },
    {
        "id": "nompong-sleeping",
        "displayName": "NomPong Sleeping Santa",
        "benchmark": False,
        "selectedSheet": "Sleeping Santa Puppy Turnaround Sheet-7.png",
        "alternateOrDuplicateSheets": [],
        "original2D": "nompong_christmas_2 1.webp",
        "viewQuadrants": {"front": (0, 0), "left": (1, 0), "back": (0, 1), "right": (1, 1)},
        "conflicts": [
            "Eyes: original 2D illustration has closed sleeping eyes (curved dashes); turnaround sheet renders open dark eyes. Refine eyes to sleepy closed arcs in Blender if strict 2D match is desired.",
            "Multi-view consistency: Strong across all 4 prone views."
        ],
    },
    {
        "id": "nompong-greeting",
        "displayName": "NomPong Waving",
        "benchmark": False,
        "selectedSheet": "Waving cream puppy turnaround-11.png",
        "alternateOrDuplicateSheets": [],
        "original2D": "nompong_christmas_2 1.webp",
        "viewQuadrants": {"front": (0, 0), "left": (1, 0), "back": (0, 1), "right": (1, 1)},
        "conflicts": [
            "Very faithful pose match (head tilt + character's left paw waving high).",
            "Fur style note: turnaround uses finer shaggy plush strokes rather than scalloped wool puffs; harmonize material roughness & scale with collection in Blender."
        ],
    },
    {
        "id": "nompong-gift",
        "displayName": "NomPong Gift",
        "benchmark": False,
        "selectedSheet": "Puppy Gift Character Turnaround Sheet.png",
        "alternateOrDuplicateSheets": ["Puppy Gift Character Turnaround Sheet-2.png (exact SHA-256 byte duplicate)"],
        "original2D": "nompong_christmas_2 1.webp",
        "viewQuadrants": {"front": (0, 0), "left": (1, 0), "back": (0, 1), "right": (1, 1)},
        "conflicts": [
            "Strong match to original playful side-lying gift pose.",
            "Minor detail: hind foot shows single brown oval pad dot instead of multi-toe paw print."
        ],
    },
    {
        "id": "nompong-star",
        "displayName": "NomPong Star",
        "benchmark": False,
        "selectedSheet": "Fluffy puppy star turnaround sheet-10.png",
        "alternateOrDuplicateSheets": [
            "Puppy with golden star turnaround-4.png (superseded earlier static standing-front pose)"
        ],
        "original2D": "nompong_christmas_2 1.webp",
        "viewQuadrants": {"front": (0, 0), "left": (1, 0), "back": (0, 1), "right": (1, 1)},
        "conflicts": [
            "Selected newer sheet (-10) because it accurately preserves the original joyful upward-reaching standing pose.",
            "Fur style note: finer plush texture (like Waving); harmonize fur finish in Blender.",
            "Aspect ratio: source sheet is 1199x1312 (non-square), normalized cleanly into 1024x1024 views."
        ],
    },
    {
        "id": "nompong-love",
        "displayName": "NomPong Heart",
        "benchmark": False,
        "selectedSheet": "Seated Puppy Heart Turnaround-9.png",
        "alternateOrDuplicateSheets": [],
        "original2D": "nompong_christmas_2 1.webp",
        "viewQuadrants": {"front": (0, 0), "left": (1, 0), "back": (0, 1), "right": (1, 1)},
        "conflicts": [
            "Paw pads: original 2D shows detailed 4-toe + main pad prints on hind feet; turnaround simplifies to a single brown oval dot per foot.",
            "Eyes: original 2D shows happy closed eyes; turnaround renders open dark eyes."
        ],
    },
    {
        "id": "nompong-santa-hat",
        "displayName": "NomPong Santa Hat",
        "benchmark": False,
        "selectedSheet": "Cream Puppy 3D Turnaround Sheet-8.png",
        "alternateOrDuplicateSheets": [
            "Seated Puppy Santa Hat Turnaround-5.png (earlier seated pose, but erroneously duplicates holly leaves onto the back of the Santa hat)"
        ],
        "original2D": "nompong_santa 1.webp",
        "viewQuadrants": {"front": (0, 0), "left": (1, 0), "back": (0, 1), "right": (1, 1)},
        "conflicts": [
            "Filename note: 'Cream Puppy 3D Turnaround Sheet-8.png' is actually a Santa Hat variant (newer timestamp 09:36:59 vs -5 at 09:36:54) with clean back-of-hat view (no duplicate holly on back).",
            "Pose vs original 2D: original nompong_santa 1.webp sits on all four paws like NomPong Original; both -5 and -8 use a seated-upward hind-paw pose (-8 waves one paw, -5 folds both paws in front). Confirm preferred pose before mass production.",
            "Holly berries: turnaround uses 3 red berries; original 2D uses 2 red berries."
        ],
    },
    {
        "id": "nompong-fat-santa",
        "displayName": "NomPong Fat Santa",
        "benchmark": False,
        "selectedSheet": "Santa Puppy 3D Turnaround Sheet-3.png",
        "alternateOrDuplicateSheets": [],
        "original2D": "nompong_fat 1.webp",
        "viewQuadrants": {"front": (0, 0), "left": (1, 0), "back": (0, 1), "right": (1, 1)},
        "conflicts": [
            "Belt placement: original 2D places brown belt + gold buckle BELOW the exposed belly; turnaround places belt + buckle ABOVE the exposed belly. Decide whether to follow turnaround or reposition belt below belly in Blender.",
            "Posture: original 2D leans forward chubbily; turnaround stands symmetrically upright (cleaner for 3D multi-view generation)."
        ],
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_and_normalize_quadrant(img: Image.Image, qx: int, qy: int, out_size: int = 1024, margin_ratio: float = 0.08):
    w, h = img.size
    mx, my = w // 2, h // 2
    x0, x1 = (0, mx) if qx == 0 else (mx, w)
    y0, y1 = (0, my) if qy == 0 else (my, h)
    quad = img.crop((x0, y0, x1, y1)).convert("RGB")

    # Detect non-white subject bounding box cleanly
    arr = np.asarray(quad)
    mask = (arr[:, :, 0] < 246) | (arr[:, :, 1] < 246) | (arr[:, :, 2] < 246)
    ys, xs = np.where(mask)
    if len(xs) == 0 or len(ys) == 0:
        canvas = quad.resize((out_size, out_size), Image.Resampling.LANCZOS)
        return canvas, (0, 0, quad.size[0], quad.size[1])

    bx0, bx1 = int(xs.min()), int(xs.max()) + 1
    by0, by1 = int(ys.min()), int(ys.max()) + 1
    subject = quad.crop((bx0, by0, bx1, by1))

    # Uniformly fit into target square with consistent clean white studio margin
    inner = int(out_size * (1.0 - 2.0 * margin_ratio))
    sw, sh = subject.size
    scale = min(inner / sw, inner / sh)
    nw, nh = max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))
    resized = subject.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", (out_size, out_size), (255, 255, 255))
    ox = (out_size - nw) // 2
    # Bottom-align slightly consistently with margin so all 4 views share ground baseline!
    oy = out_size - int(out_size * margin_ratio) - nh
    oy = max(int(out_size * margin_ratio * 0.5), min(oy, (out_size - nh) // 2 + int(out_size * 0.04)))
    canvas.paste(resized, (ox, oy))
    return canvas, (bx0, by0, bx1, by1)


def main():
    OUT_VIEWS_ROOT.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # Record complete raw source file inventory
    raw_inventory = []
    for p in sorted(SOURCE_DIR.iterdir()):
        if not p.is_file():
            continue
        im = Image.open(p)
        raw_inventory.append({
            "filename": p.name,
            "path": str(p),
            "bytes": p.stat().st_size,
            "width": im.size[0],
            "height": im.size[1],
            "mode": im.mode,
            "sha256": sha256_file(p),
            "lastModified": datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).isoformat(),
        })

    manifest = {
        "schemaVersion": "2.0.0",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "sourceDirectory": str(SOURCE_DIR),
        "extractedRoot": str(OUT_VIEWS_ROOT),
        "rawFileCount": len(raw_inventory),
        "rawFiles": raw_inventory,
        "characters": [],
    }

    # Build visual contact sheet (9 rows x 4 views)
    cell = 240
    label_w = 240
    header_h = 46
    sheet_w = label_w + cell * 4
    sheet_h = header_h + cell * len(CHARACTER_SPECS)
    contact = Image.new("RGB", (sheet_w, sheet_h), (247, 244, 239))
    draw = ImageDraw.Draw(contact)
    try:
        font_title = ImageFont.truetype("arialbd.ttf", 18)
        font_sub = ImageFont.truetype("arial.ttf", 13)
    except Exception:
        font_title = ImageFont.load_default()
        font_sub = font_title

    draw.rectangle((0, 0, sheet_w, header_h), fill=(32, 73, 54))
    draw.text((14, 14), "NomPong v2 (1024px)", fill=(255, 237, 194), font=font_title)
    for col_i, col_label in enumerate(["FRONT", "LEFT", "BACK", "RIGHT"]):
        draw.text((label_w + col_i * cell + 86, 14), col_label, fill=(255, 255, 255), font=font_title)

    for row_i, spec in enumerate(CHARACTER_SPECS):
        src_path = SOURCE_DIR / spec["selectedSheet"]
        assert src_path.exists(), f"Missing reference sheet: {src_path}"
        sheet_img = Image.open(src_path)
        char_dir = OUT_VIEWS_ROOT / spec["id"]
        char_dir.mkdir(parents=True, exist_ok=True)

        # Compute consistent vertical scale across all 4 quadrants of this character
        quad_boxes = {}
        max_dim = 1
        quad_crops = {}
        w, h = sheet_img.size
        mx, my = w // 2, h // 2
        for view_name, (qx, qy) in spec["viewQuadrants"].items():
            x0, x1 = (0, mx) if qx == 0 else (mx, w)
            y0, y1 = (0, my) if qy == 0 else (my, h)
            quad = sheet_img.crop((x0, y0, x1, y1)).convert("RGB")
            arr = np.asarray(quad)
            mask = (arr[:, :, 0] < 246) | (arr[:, :, 1] < 246) | (arr[:, :, 2] < 246)
            ys, xs = np.where(mask)
            bx0, bx1 = int(xs.min()), int(xs.max()) + 1
            by0, by1 = int(ys.min()), int(ys.max()) + 1
            subj = quad.crop((bx0, by0, bx1, by1))
            quad_crops[view_name] = subj
            quad_boxes[view_name] = [bx0, by0, bx1, by1]
            max_dim = max(max_dim, subj.size[0], subj.size[1])

        out_size = 1024
        margin_px = int(out_size * 0.08)
        inner = out_size - 2 * margin_px
        shared_scale = inner / max_dim  # Shared scale across all 4 views preserves true height/width ratios!

        views_meta = {}
        y_row = header_h + row_i * cell
        draw.rectangle((0, y_row, label_w, y_row + cell), fill=(255, 251, 245))
        draw.line((0, y_row, sheet_w, y_row), fill=(220, 210, 198), width=2)
        tag = " *" if spec["benchmark"] else ""
        draw.text((12, y_row + 26), f"{spec['displayName']}{tag}", fill=(32, 73, 54), font=font_title)
        draw.text((12, y_row + 54), f"ID: {spec['id']}", fill=(95, 82, 74), font=font_sub)
        draw.text((12, y_row + 76), f"Src: {spec['selectedSheet'][:28]}", fill=(95, 82, 74), font=font_sub)
        if len(spec["selectedSheet"]) > 28:
            draw.text((12, y_row + 94), f"  {spec['selectedSheet'][28:]}", fill=(95, 82, 74), font=font_sub)
        draw.text((12, y_row + 124), f"Conflicts: {len(spec['conflicts'])}", fill=(160, 62, 48), font=font_sub)

        for col_i, view_name in enumerate(["front", "left", "back", "right"]):
            subj = quad_crops[view_name]
            nw = max(1, int(round(subj.size[0] * shared_scale)))
            nh = max(1, int(round(subj.size[1] * shared_scale)))
            resized = subj.resize((nw, nh), Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", (out_size, out_size), (255, 255, 255))
            ox = (out_size - nw) // 2
            oy = out_size - margin_px - nh  # Shared ground baseline across all 4 views!
            canvas.paste(resized, (ox, oy))

            out_path = char_dir / f"{view_name}.png"
            canvas.save(out_path, "PNG", optimize=True)

            views_meta[view_name] = {
                "path": str(out_path),
                "width": out_size,
                "height": out_size,
                "sourceBBox": quad_boxes[view_name],
                "normalizedSubjectSize": [nw, nh],
                "sha256": sha256_file(out_path),
            }

            thumb = canvas.resize((cell - 12, cell - 12), Image.Resampling.LANCZOS)
            contact.paste(thumb, (label_w + col_i * cell + 6, y_row + 6))

        orig_2d_path = ORIG_2D_DIR / spec["original2D"]
        manifest["characters"].append({
            "id": spec["id"],
            "displayName": spec["displayName"],
            "isBenchmark": spec["benchmark"],
            "selectedSheet": str(src_path),
            "selectedSheetSha256": sha256_file(src_path),
            "alternateOrDuplicateSheets": spec["alternateOrDuplicateSheets"],
            "original2DReference": str(orig_2d_path) if orig_2d_path.exists() else spec["original2D"],
            "sharedNormalizationScale": round(shared_scale, 4),
            "views": views_meta,
            "conflictsAndNotes": spec["conflicts"],
        })

    manifest_path = REPORTS_DIR / "nompong-v2-reference-manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    contact_path = REPORTS_DIR / "nompong-v2-multiview-contact-sheet.jpg"
    contact.save(contact_path, "JPEG", quality=92)

    print(f"Prepared {len(CHARACTER_SPECS)} characters (36 normalized 1024x1024 views).")
    print(f"Manifest: {manifest_path}")
    print(f"Contact sheet: {contact_path}")


if __name__ == "__main__":
    main()
