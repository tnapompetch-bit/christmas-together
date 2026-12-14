# Human Visual Review Checklist — Stage 2 Assets

> **Release Gate Policy:** No draft model may be promoted to `APPROVED` or merged to `main` / deployed to production without human visual inspection and completed sign-off below. All score fields are intentionally blank until human review.

---

## 1. Flagship Character Review — NomPong Reindeer (`nompong-reindeer.glb`)

**Reference:** `references/original/nompong_raindeer 1.webp`  
**Inspection Files:**
- Side-by-side comparison: `asset-pipeline/renders/nompong-reindeer-side-by-side.jpg`
- 6-panel validation sheet: `asset-pipeline/renders/nompong-reindeer-validation-sheet.jpg`
- Live 360° WebGL preview: `gallery.html` (`NomPong Reindeer`)

| Criterion | Weight | Score (0–100) | Reviewer Notes |
|---|---:|---:|---|
| Facial fidelity (eyes, spacing, **white oval nose**, muzzle, red tongue) | 30% | ___ | |
| Proportions & silhouette (oversized fluffy head, head-to-body ratio, floppy ears) | 25% | ___ | |
| Costume & accessories (hood, 3-branch antlers, reindeer ears, holly, folded scarf, golden keyhole bell, cuffs) | 20% | ___ | |
| Colors & materials (palette match, soft matte/satin art-toy finish, brass sheen) | 15% | ___ | |
| Pose (seated posture, rounded paws, taupe tail, conservative rear reconstruction) | 10% | ___ | |
| **Weighted Total (Acceptance Target: ≥ 90 / 100)** | **100%** | **___ / 100** | |

- **Reviewer:** __________________________  
- **Review Date:** _______________________  
- **Decision:** `[ ] APPROVED` · `[ ] REVISE` · `[ ] REJECTED`

---

## 2. Premium Bauble & Classic Ornament Collection (10 Models)

**Inspection Files:**
- Refined bauble 6-panel sheet: `asset-pipeline/renders/classic-bauble-validation-sheet.jpg`
- Full classic contact sheet: `asset-pipeline/renders/classic-collection-sheet.jpg`
- Live 360° WebGL inspection: `gallery.html` → `Classic Christmas`

| Criterion | Score (0–100) | Reviewer Notes |
|---|---:|---|
| Geometry & silhouette quality (ribbed body, bevels, facets, non-primitive craftsmanship) | ___ | |
| PBR materials & reflections (cranberry enamel, gold filigree relief, brass, crystal glass) | ___ | |
| UV & seam consistency (verify zero vertical seam artifact on `classic-bauble` side view) | ___ | |
| Hanging hardware & anchor alignment (`Y = 0` loop top, natural branch hang) | ___ | |
| Visual cohesion across all 10 classic designs | ___ | |

- **Reviewer:** __________________________  
- **Review Date:** _______________________  
- **Decision:** `[ ] APPROVED` · `[ ] REVISE`

---

## 3. Remaining 8 NomPong 3D Variants & Original Artwork / QR

**Inspection Files:** `asset-pipeline/renders/nompong-collection-sheet.jpg`, `index.html` (`Artwork & QR` tab & `▣ QR` modal)

- [ ] `nompong-original` — recognizable seated character, white oval nose, floppy taupe ears
- [ ] `nompong-santa-hat` — plush Santa hat, fleece brim, holly, flush brass loop
- [ ] `nompong-fat-santa` — oversized exposed belly, snug belt & buckle, Santa suit
- [ ] `nompong-sleeping` — cozy lying pose, closed sleeping eyes, Santa hat, flush loop
- [ ] `nompong-greeting` — cheerful waving paw pose
- [ ] `nompong-gift` — playful reclining pose with red/gold gift box
- [ ] `nompong-star` — standing pose holding golden star
- [ ] `nompong-love` — heart-hugging pose with visible sculpted paw-pad details
- [ ] `Free wallpaper.png` QR modal scanned successfully with mobile phone camera
- [ ] Publication clearance confirmed before copying any private/copyrighted artwork to public repo
