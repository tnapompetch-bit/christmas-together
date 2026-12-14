# Visual Quality & Classic Reference Report

## 1. Premium Bauble Benchmark (`classic-bauble.glb`)

**Stage 1 Handoff Executed:** `tools/import_bauble_blender.py` was executed in Blender 4.3.2 (`premium-bauble-draft.blend` + 4 Cycles renders generated in `Downloads\christmas-asset-benchmark\`).  
**Visual Defect Diagnosed in Stage 1 Draft:** The Stage 1 side-view render revealed a vertical shading discontinuity along the UV wrap seam (`u=0 / u=1`) due to unwelded vertices from `trimesh`, plus uniform dielectric roughness across both cranberry lacquer and gold lines.

**Stage 2 Blender Refinement (`asset-pipeline/scripts/refine_bauble.py`):**
- Welded seam vertices (`bmesh.ops.remove_doubles`) while preserving UV coordinates — completely eliminating the vertical shading seam on LEFT/RIGHT/BACK views (`asset-pipeline/renders/classic-bauble-validation-sheet.jpg`).
- Generated matching 1024×1024 PBR **Albedo**, **ORM** (AO / Roughness / Metallic), and genuine glTF 2.0 **tangent-space Normal Map** (catching and fixing an initial grayscale-bump glTF export issue that turned the re-imported GLB body black).
- Added a subtle bottom brass finial bead to finish the lower pole cleanly.
- Final metrics: `12,744 tris`, `2 materials`, `1024×1024` textures, `660.7 KB` GLB, `anchorY = 0.0000`.

---

## 2. Classic Christmas Ornament Collection (10 Core Designs)

All ten classic ornaments were built in Blender 4.3.2 (`asset-pipeline/scripts/build_classic_ornaments.py` + `refine_bauble.py`) using procedural lathe profiles, curves, bevels, faceted bmesh geometry, Voxel Remesh sculpting, and glTF 2.0 Principled BSDF materials (`asset-pipeline/renders/classic-collection-sheet.jpg`):

| Asset ID | Display Name | Triangles | Materials | GLB Size | Visual Reference Direction & Licensing |
|---|---|---:|---:|---:|---|
| `classic-bauble` | Premium Bauble | 12,744 | 2 | 660.7 KB | Original cranberry/gold design inspired by Smithsonian NMAH (`nmah_310609`) & Corning Museum of Glass (`30288`) historical ribbed glass descriptions (public domain historical craft motifs; no copyrighted photos reproduced). |
| `classic-bell` | Golden Bell | 7,776 | 3 | 177.6 KB | Original lathed brass sleigh/church bell with crimson velvet bow (traditional public-domain holiday motif). |
| `classic-gift` | Gift Box | 6,556 | 2 | 167.9 KB | Original beveled emerald lacquer box with champagne-gold crossed ribbon & multi-loop bow. |
| `classic-snowflake` | Snowflake | 4,836 | 2 | 145.8 KB | Original six-fold symmetrical faceted ice-crystal geometry (mathematical symmetry). |
| `classic-gingerbread` | Gingerbread | 21,338 | 6 | 509.0 KB | Original sculpted royal-icing gingerbread cookie figure with gumdrop buttons & bow tie. |
| `classic-candy-cane` | Candy Cane | 5,204 | 3 | 144.0 KB | Original hooked cane with procedural 512×512 diagonal peppermint spiral texture & crimson bow. |
| `classic-star` | Golden Star | 2,928 | 2 | 83.9 KB | Original faceted 3D five-point gold star with central ruby cabochon medallion. |
| `classic-stocking` | Christmas Stocking | 8,886 | 4 | 188.7 KB | Original curved knit crimson stocking with sculpted cream fleece cuff & peeking holiday accents. |
| `classic-nutcracker` | Nutcracker | 13,240 | 7 | 335.9 KB | Original miniature painted wooden toy soldier with shako hat, mustache, beard & gold braids. |
| `classic-snow-globe` | Snow Globe | 5,672 | 6 | 152.8 KB | Original refractive clear glass dome over miniature pine tree, snow mound & burgundy/gold pedestal. |

All 19 assets (10 Classic + 9 NomPong 3D) pass the automated Hanging Anchor validation (`anchorY = 0.0000 ± 0.0001`, all geometry below `Y <= 0`, Y-up forward `+Z`).

---

## 3. Known Limitations & Future Polish Opportunities

1. **Human Visual Approval Pending:** All 19 models remain marked `DRAFT_AWAITING_HUMAN_APPROVAL` in `assets/manifest.json` until human review scores reach ≥90/100.
2. **Material Slot / Draw Call Consolidation:** Character GLBs (`nompong-*`) currently export 8–16 separate Principled BSDF materials for crisp crispness without UV baking. Baking color/roughness into a single 1024px texture atlas per character in a future pass would cut draw calls by ~5× at 50 simultaneous ornaments.
3. **Triangle Budget Exceptions:** `nompong-reindeer` (35,216 tris), `nompong-fat-santa` (24,386 tris), `nompong-santa-hat` (23,826 tris), `classic-gingerbread` (21,338 tris), and `nompong-love` (20,048 tris) exceed the initial 15,000-triangle soft guideline to preserve smooth Voxel-Remeshed organic fur & costume silhouettes without faceting facial landmarks; all remain well under 1 MB GLB size (`315–738 KB`).
4. **Private Local Artwork Exclusion:** Original 2D NomPong artwork and `Free wallpaper.png` are stored in `.gitignore`-excluded `assets/local-artwork/` for local dev-mode preview only and are not committed to the public Git repository.
