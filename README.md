# Christmas Together 🎄 — Stage 2: High-Fidelity 3D Asset Studio

Interactive Three.js Christmas tree decorating experience upgraded with a reproducible Blender 4.3 3D ornament production pipeline, manifest-driven GLB asset catalog, shared model caching, interactive 360° ornament preview, original artwork/QR ornaments, and enhanced personalized employee photo ornaments.

## Branch & Release Status

- **Active Development Branch:** `feat/premium-3d-ornament-collection`
- **Production Gate:** All 19 generated GLB assets are marked `DRAFT_AWAITING_HUMAN_APPROVAL` in `assets/manifest.json`. Do not merge to `main` or deploy to GitHub Pages until human visual review (`docs/human-review-checklist.md`) is completed.
- **Privacy & IP Safety:** Original private NomPong reference files, `Free wallpaper.png`, temporary renders, and uploaded employee photos are excluded via `.gitignore` (`asset-pipeline/source-references/`, `assets/local-artwork/`, `asset-pipeline/renders/`). Employee photos remain strictly local in browser `localStorage`.

## Quick Start (Local Development Server)

Because ES modules and `GLTFLoader` require HTTP serving (not `file://`), run a local static server from the repository root:

```powershell
py -m http.server 8011
```

Then open:
- **Main Christmas Tree App:** `http://localhost:8011/index.html`
- **3D Asset Gallery & 1/50 Clone Benchmark:** `http://localhost:8011/gallery.html`
- **Automated 6-Scenario Scene Benchmark:** `http://localhost:8011/index.html?bench=1`

## Project Structure

- `index.html` — Interactive 3D Christmas tree app preserving V3 scene persistence, drag-and-drop placement, direct repositioning, CTO photo star, plus 4-category catalog (`Classic`, `NomPong 3D`, `Artwork & QR`, `Photos`), single shared 360° WebGL preview, hanging-anchor pendulum swing animation, user ornament rotation, dev-mode toggle, and full-res flat QR scanner modal.
- `gallery.html` — Standalone 3D asset gallery & 1/50 stress benchmark harness for inspecting all GLBs in `assets/manifest.json`.
- `js/assetManager.js` — `GLTFLoader` singleton cache, shared GPU geometry cloning, Hanging Anchor two-group swing rig, and safe non-shared disposal.
- `js/ornamentCatalog.js` — Manifest-driven catalog with full backward compatibility for V3 keys (`ball`, `bell`, `gift`, `snow`, `candy`, `star`, `nompong`, `elf`, `card`, `wreath`).
- `js/previewRenderer.js` — Single shared interactive 360° WebGL preview renderer (mouse & touch).
- `js/photoOrnaments.js` — Personalized employee photo ornaments (`elf`, `card`, `photo-circle`, `photo-bauble`).
- `js/artworkOrnaments.js` — Physical 3D original-artwork ornaments (beveled acrylic charm, illustrated pendant, framed artwork, sticker charm, unaltered QR card).
- `assets/models/*.glb` — 19 optimized Blender 4.3 runtime GLBs (10 Classic Christmas + 9 NomPong 3D).
- `assets/thumbnails/*.png` — 19 real-GLB thumbnails rendered directly from the exported GLBs in Cycles.
- `assets/manifest.json` — Structured asset manifest and catalog source of truth.
- `asset-pipeline/scripts/` — Reproducible Blender 4.3 automation toolkit (`check_environment.py`, `render_utils.py`, `refine_bauble.py`, `build_nompong_base.py`, `build_nompong_reindeer.py`, `build_nompong_variants.py`, `build_classic_ornaments.py`, `make_comparison_sheets.py`, `validate_and_manifest.py`).
- `docs/` — Environment assessment, reference comparison report, visual quality report, real browser performance benchmark report, and human review checklist.

## Reproducing Assets with Blender 4.3 CLI

```powershell
$blender = "D:\tools\blender-4.3.2-windows-x64\blender.exe"
& $blender -b -t 8 -P asset-pipeline/scripts/refine_bauble.py
& $blender -b -t 8 -P asset-pipeline/scripts/build_nompong_reindeer.py
& $blender -b -t 8 -P asset-pipeline/scripts/build_classic_ornaments.py
& $blender -b -t 8 -P asset-pipeline/scripts/build_nompong_variants.py
py asset-pipeline/scripts/make_comparison_sheets.py
py asset-pipeline/scripts/validate_and_manifest.py
```
