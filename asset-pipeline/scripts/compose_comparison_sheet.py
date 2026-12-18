"""
Composites a side-by-side Visual Quality Gate Comparison Sheet and 360-degree Turntable Strip
for any NomPong character candidate rendered by render_nompong_gate.py.

Usage:
  py asset-pipeline/scripts/compose_comparison_sheet.py --char nompong-reindeer --tag baseline-v1
"""

import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(r"C:\Users\Tanakrit\.gemini\antigravity\scratch\christmas-together")
VIEWS_ROOT = REPO_ROOT / "asset-pipeline" / "source-references" / "nompong-v2"
RENDERS_ROOT = REPO_ROOT / "asset-pipeline" / "renders" / "v2-gate"


def load_on_white(path: Path, size: int) -> Image.Image:
    im = Image.open(path).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    bg = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    bg.alpha_composite(im)
    return bg.convert("RGB")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--char", required=True)
    p.add_argument("--tag", required=True)
    args = p.parse_args()

    render_dir = RENDERS_ROOT / f"{args.char}-{args.tag}"
    ref_dir = VIEWS_ROOT / args.char
    metrics = json.loads((render_dir / "metrics.json").read_text(encoding="utf-8"))

    try:
        font_h = ImageFont.truetype("arialbd.ttf", 22)
        font_m = ImageFont.truetype("arialbd.ttf", 16)
        font_s = ImageFont.truetype("arial.ttf", 14)
    except Exception:
        font_h = font_m = font_s = ImageFont.load_default()

    # 1. Comparison Sheet: Row 1 = 4 Ref Views (+ empty/info slot), Row 2 = 4 Ortho 3D Renders (+ 3/4 Hero)
    cell = 420
    pad = 12
    header_h = 84
    sub_h = 30
    cols = 5
    w = cols * cell + (cols + 1) * pad
    h = header_h + 2 * (sub_h + cell + pad) + pad

    sheet = Image.new("RGB", (w, h), (245, 241, 235))
    draw = ImageDraw.Draw(sheet)

    draw.rectangle((0, 0, w, header_h), fill=(26, 58, 44))
    draw.text((20, 14), f"VISUAL QUALITY GATE: {args.char}  [{args.tag}]", fill=(255, 237, 194), font=font_h)
    stat_line = (
        f"Triangles: {metrics['triangles']:,}  |  Materials: {metrics['materialCount']}  |  "
        f"GLB: {metrics['fileSizeKB']} KB  |  Textures: {len(metrics['textures'])}  |  "
        f"Top Anchor Y: {metrics['hangingAnchorTopY']}"
    )
    draw.text((20, 48), stat_line, fill=(224, 238, 230), font=font_s)

    ref_order = [("FRONT REF", "front.png"), ("LEFT REF", "left.png"), ("BACK REF", "back.png"), ("RIGHT REF", "right.png")]
    ren_order = [
        ("ORTHO FRONT", "ortho_front.png"),
        ("ORTHO LEFT", "ortho_left.png"),
        ("ORTHO BACK", "ortho_back.png"),
        ("ORTHO RIGHT", "ortho_right.png"),
        ("3/4 HERO", "persp_3q.png"),
    ]

    # Row 1: References + Metadata Card
    y1 = header_h + pad
    for i, (label, fname) in enumerate(ref_order):
        x = pad + i * (cell + pad)
        draw.rectangle((x, y1, x + cell, y1 + sub_h), fill=(52, 92, 72))
        draw.text((x + 12, y1 + 6), label, fill=(255, 255, 255), font=font_m)
        im = Image.open(ref_dir / fname).convert("RGB").resize((cell, cell), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y1 + sub_h))

    # Info card in slot 5 of row 1
    ix = pad + 4 * (cell + pad)
    draw.rectangle((ix, y1, ix + cell, y1 + sub_h), fill=(94, 72, 56))
    draw.text((ix + 12, y1 + 6), "ASSET TELEMETRY & RUBRIC", fill=(255, 255, 255), font=font_m)
    draw.rectangle((ix, y1 + sub_h, ix + cell, y1 + sub_h + cell), fill=(255, 252, 247), outline=(218, 206, 192), width=2)
    lines = [
        f"Candidate: {args.tag}",
        f"Triangles: {metrics['triangles']:,}",
        f"  (Target: 10,000 - 30,000)",
        f"Materials: {metrics['materialCount']}",
        f"Textures: {len(metrics['textures'])}",
        f"GLB Size: {metrics['fileSizeKB']} KB",
        f"  (Target: 1 - 5 MB)",
        f"Dims (XYZ): {metrics['dimensionsXYZ']}",
        f"Top Anchor Y: {metrics['hangingAnchorTopY']}",
        "",
        "Quality Gate Weights (Target >= 85/100):",
        " - Identity & Face: 30%",
        " - Proportions & Silhouette: 25%",
        " - Costume & Accessories: 15%",
        " - Fur Geometry & Materials: 15%",
        " - Multi-View Consistency: 10%",
        " - Web Performance: 5%",
    ]
    for li, txt in enumerate(lines):
        draw.text((ix + 16, y1 + sub_h + 14 + li * 22), txt, fill=(58, 48, 42), font=font_s)

    # Row 2: Orthographic 3D Renders + 3/4 Hero
    y2 = y1 + sub_h + cell + pad
    for i, (label, fname) in enumerate(ren_order):
        x = pad + i * (cell + pad)
        draw.rectangle((x, y2, x + cell, y2 + sub_h), fill=(42, 64, 88))
        draw.text((x + 12, y2 + 6), label, fill=(255, 255, 255), font=font_m)
        im = load_on_white(render_dir / fname, cell)
        sheet.paste(im, (x, y2 + sub_h))

    out_comp = render_dir / "comparison_sheet.jpg"
    sheet.save(out_comp, "JPEG", quality=92)

    # 2. 360-degree Turntable Strip (2 rows x 4 angles)
    tt_dir = render_dir / "turntable_frames"
    tt_cell = 360
    tt_w = 4 * tt_cell + 5 * pad
    tt_h = 54 + 2 * (tt_cell + pad) + pad
    tt_sheet = Image.new("RGB", (tt_w, tt_h), (245, 241, 235))
    td = ImageDraw.Draw(tt_sheet)
    td.rectangle((0, 0, tt_w, 54), fill=(26, 58, 44))
    td.text((18, 15), f"360-DEGREE TURNTABLE PREVIEW: {args.char} [{args.tag}]", fill=(255, 237, 194), font=font_h)
    for i in range(8):
        fp = tt_dir / f"tt_{i:02d}.png"
        if not fp.exists():
            continue
        im = load_on_white(fp, tt_cell)
        r, c = divmod(i, 4)
        x = pad + c * (tt_cell + pad)
        y = 54 + pad + r * (tt_cell + pad)
        tt_sheet.paste(im, (x, y))
        td.rectangle((x + 8, y + 8, x + 78, y + 32), fill=(26, 58, 44))
        td.text((x + 16, y + 12), f"{i * 45:03d} deg", fill=(255, 237, 194), font=font_s)

    out_tt = render_dir / "turntable_sheet.jpg"
    tt_sheet.save(out_tt, "JPEG", quality=90)
    print(f"Comparison sheet: {out_comp}")
    print(f"Turntable sheet:  {out_tt}")


if __name__ == "__main__":
    main()
