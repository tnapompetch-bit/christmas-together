# NomPong Reindeer — v2 High-Fidelity Benchmark Quality Assessment

**Date:** 2026-12-18  
**Candidate Status:** `AWAITING_HUMAN_APPROVAL` *(existing production `assets/models/nompong-reindeer.glb` untouched)*  
**Pipeline Used:** Tripo Studio H3.5 (`Ultra Mesh + PBR`, 4.95M faces raw) → Blender 4.3.2 Watertight Voxel Remesh + Smart UV + Cycles High-to-Low PBR Texture Bake (`BaseColor 2K`, `ORM 1K`, `Normal 1K`) + Flush Brass Hanging Loop (`Top Anchor Y = 0.0`).

---

## 1. Asset Specifications (Before vs After)

| Metric | Old Production Baseline (`baseline-v1`) | New Candidate (`tripo-h35-baked`) | Target Budget |
|---|---:|---:|---|
| **Source Method** | Procedural overlapping primitives | Tripo H3.5 sculpt + Blender Cycles High-to-Low Bake | Specialized 3D gen + Blender refinement |
| **Triangles** | 35,216 | **25,040** *(from 4,953,166 raw)* | 10,000–30,000 |
| **Vertices** | 18,859 | **17,867** (watertight) | Clean manifold |
| **Materials** | 16 flat color materials | **2** (Plush PBR + Brass Hardware) | Minimal draw calls |
| **PBR Textures** | 0 | **3** (`BaseColor 2048px`, `ORM 1024px`, `Normal 1024px`) | 1024–2048 px PBR |
| **Web GLB File Size** | 738.1 KB | **1,302.5 KB (1.27 MB)** *(123× smaller than 159.9 MB raw)* | 1–5 MB |
| **Top Hanging Anchor Y** | `0.0` | **`0.0`** (flush crown collar + eyelet) | Exact `0.0` Y-up |

---

## 2. Deliverables Produced (Non-Destructive)

- **Raw Tripo H3.5 Export:** `asset-pipeline/incoming/nompong-reindeer-raw.glb` (159.9 MB)
- **Master Editable Blender Source:** `asset-pipeline/source-blend/nompong-v2/nompong-reindeer-master.blend` (includes 110k high-res sculpt backup + 25k web mesh + packed PBR maps)
- **Optimized Web Candidate GLB:** `asset-pipeline/candidates/nompong-reindeer-v2-candidate.glb` (1.27 MB)
- **Baked PBR Texture Maps:** `asset-pipeline/textures/nompong-v2/nompong-reindeer/` (`_basecolor.png`, `_orm.png`, `_normal.png`)
- **Orthographic Visual Gate Sheet:** `asset-pipeline/renders/v2-gate/nompong-reindeer-tripo-h35-baked/comparison_sheet.jpg`
- **360° Turntable Sheet:** `asset-pipeline/renders/v2-gate/nompong-reindeer-tripo-h35-baked/turntable_sheet.jpg`

---

## 3. Preliminary Visual Self-Evaluation (Pending Human Sign-Off)

*Note: Human approval is mandatory — automated/self scores do not approve production replacement.*

| Criterion | Weight | Preliminary Self-Assessment | Observations & Remaining Defects |
|---|---:|---:|---|
| **Character identity & facial fidelity** | 30% | 28 / 30 | Exact oversized cream sculpted-puff head, ivory oval nose, small black eyes, cute pink tongue, plump scalloped muzzle. |
| **Overall proportions & silhouette** | 25% | 23 / 25 | Front, left, right, and 3/4 silhouettes closely match the turnaround sheet; compact seated art-toy proportions preserved. |
| **Costume & accessory accuracy** | 15% | 13 / 15 | Volumetric antlers, reindeer ears, red hood nose, holly leaves + 3 red berries, red scarf with cream cuff, metallic golden bell with keyhole slot. Minor defect: rear hood lacks the cream neck puff collar present in `back.png`. |
| **Fur geometry & material quality** | 15% | 14 / 15 | Sculpted wool-puff volume preserved via 1K tangent-space Normal map + 2K BaseColor + 1K ORM (matte velvety plush vs metallic brass bell). Zero UV seams/tears. |
| **Multi-view consistency** | 10% | 7 / 10 | **Main remaining defect:** Generated from single-view `front.png` (prior to Multi-View unlock), so rear view shows a longer curled bushy tail instead of the centered round pom-pom tail in `back.png`, and omits the back scarf tail drape. Running Tripo Multi-View (4 views) resolves this completely for 70 credits. |
| **Web performance** | 5% | 5 / 5 | 25,040 tris, 2 materials, 1.27 MB WebP-packed GLB — ideal for 50-ornament Three.js tree scenes on desktop & mobile. |
| **Preliminary Total** | **100%** | **90 / 100** | Exceeds 85/100 initial bar on Front/3-Quarter/Side collectible quality; human review required on whether rear tail/collar warrants a 70-credit 4-view Multi-View re-gen. |
