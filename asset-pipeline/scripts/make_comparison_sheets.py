"""Generates side-by-side reference comparisons and 6-panel multi-angle validation sheets
for visual quality gates and human review.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
RENDER_DIR = REPO_ROOT / "asset-pipeline" / "renders"
REF_ORIG = REPO_ROOT / "asset-pipeline" / "source-references" / "original"
REF_CROP = REPO_ROOT / "asset-pipeline" / "source-references" / "cropped"
THUMBS_DIR = REPO_ROOT / "assets" / "thumbnails"


def fit_on_card(img: Image.Image, size=(512, 512), bg=(244, 236, 226)) -> Image.Image:
    card = Image.new("RGB", size, bg)
    im = img.convert("RGBA")
    # Crop tight around non-transparent content if RGBA has transparency
    bbox = im.getbbox()
    if bbox and im.getchannel("A").getextrema()[0] < 250:
        im = im.crop(bbox)
    pad = int(min(size) * 0.06)
    max_w, max_h = size[0] - pad * 2, size[1] - pad * 2
    scale = min(max_w / max(im.width, 1), max_h / max(im.height, 1))
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    ox = (size[0] - nw) // 2
    oy = (size[1] - nh) // 2
    card.paste(im, (ox, oy), im)
    return card


def draw_label(sheet: Image.Image, text: str, x: int, y: int, w: int):
    d = ImageDraw.Draw(sheet)
    d.rectangle([x, y, x + w, y + 28], fill=(38, 48, 43))
    d.text((x + 10, y + 7), text, fill=(247, 237, 220))


def make_side_by_side(ref_path: Path, front_render: Path, out_path: Path, title_left: str, title_right: str):
    if not ref_path.exists() or not front_render.exists():
        return
    card_w, card_h = 560, 560
    left = fit_on_card(Image.open(ref_path), (card_w, card_h), bg=(244, 236, 226))
    right = fit_on_card(Image.open(front_render), (card_w, card_h), bg=(244, 236, 226))
    sheet = Image.new("RGB", (card_w * 2 + 24, card_h + 44), (28, 36, 33))
    sheet.paste(left, (8, 36))
    sheet.paste(right, (card_w + 16, 36))
    draw_label(sheet, title_left, 8, 6, card_w)
    draw_label(sheet, title_right, card_w + 16, 6, card_w)
    sheet.save(out_path, quality=94)
    print(f"[Compare] Saved {out_path}")


def make_multiangle_sheet(asset_id: str, ref_path: Path | None = None):
    views = [
        ("FRONT", RENDER_DIR / f"{asset_id}-front.png"),
        ("THREE-QUARTER", RENDER_DIR / f"{asset_id}-three-quarter.png"),
        ("LEFT", RENDER_DIR / f"{asset_id}-left.png"),
        ("RIGHT", RENDER_DIR / f"{asset_id}-right.png"),
        ("BACK", RENDER_DIR / f"{asset_id}-back.png"),
    ]
    panels = []
    if ref_path and ref_path.exists():
        panels.append(("AUTHORITATIVE REFERENCE", ref_path))
    else:
        thumb = THUMBS_DIR / f"{asset_id}.png"
        if thumb.exists():
            panels.append(("GLB THUMBNAIL", thumb))
    panels.extend(views)

    cw, ch = 420, 420
    cols = 3
    rows = (len(panels) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (cw + 12) + 12, rows * (ch + 38) + 12), (24, 31, 29))
    for i, (label, path) in enumerate(panels):
        r, c = divmod(i, cols)
        x = 12 + c * (cw + 12)
        y = 12 + r * (ch + 38)
        draw_label(sheet, label, x, y, cw)
        if path.exists():
            card = fit_on_card(Image.open(path), (cw, ch), bg=(242, 234, 224))
            sheet.paste(card, (x, y + 30))
    out_path = RENDER_DIR / f"{asset_id}-validation-sheet.jpg"
    sheet.save(out_path, quality=92)
    print(f"[Sheet] Saved {out_path}")


if __name__ == "__main__":
    make_multiangle_sheet("classic-bauble")
    make_side_by_side(
        REF_ORIG / "nompong_raindeer 1.webp",
        RENDER_DIR / "nompong-reindeer-front.png",
        RENDER_DIR / "nompong-reindeer-side-by-side.jpg",
        "ORIGINAL REFERENCE: nompong_raindeer 1.webp",
        "BLENDER CYCLES FRONT: nompong-reindeer.glb",
    )
    make_multiangle_sheet("nompong-reindeer", REF_ORIG / "nompong_raindeer 1.webp")
