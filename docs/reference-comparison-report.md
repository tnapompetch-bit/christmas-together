# Reference Integrity & Character Comparison Report

## 1. Authoritative Original Reference Integrity (SHA-256 Verified)

All five original attachments from `C:\Users\Tanakrit\Downloads\christmas-asset-benchmark\christmas-asset-benchmark\references\original\` were verified byte-for-byte against `reports/reference-manifest.json`:

| Original Filename | Resolution | Bytes | SHA-256 Match |
|---|---|---|---|
| `nompong_christmas_2 1.webp` | 1536 × 1024 | 260,372 | PASS (`d849e5c0...`) |
| `nompong_fat 1.webp` | 1346 × 1168 | 189,632 | PASS (`d7270710...`) |
| `nompong_santa 1.webp` | 1326 × 1187 | 132,992 | PASS (`45e1b961...`) |
| `nompong_raindeer 1.webp` | 1307 × 1203 | 200,458 | PASS (`f3c8b6a2...`) |
| `Free wallpaper.png` | 1656 × 1656 | 61,930 | PASS (`24ecf356...`) |

**QR Readability Verification:** `Free wallpaper.png` was decoded cleanly with `cv2.QRCodeDetector` (`found=True`, intact quiet zone, exact 1656×1656 resolution preserved). Private/original artwork copies live only in `.gitignore`-excluded local paths (`asset-pipeline/source-references/` and `assets/local-artwork/`) and are never committed to Git.

---

## 2. Flagship Model: NomPong Reindeer (`nompong-reindeer.glb`)

**Authoritative Source:** `references/original/nompong_raindeer 1.webp`  
**Blender Source:** `asset-pipeline/blend/nompong-reindeer.blend`  
**Comparison Visuals (local renders):**
- `asset-pipeline/renders/nompong-reindeer-side-by-side.jpg`
- `asset-pipeline/renders/nompong-reindeer-validation-sheet.jpg` (Reference + Front + Three-Quarter + Left + Right + Back)
- `assets/thumbnails/nompong-reindeer.png` (rendered from re-imported exported GLB)

### Iterative Sculpting & Self-Review Log

- **Iteration 1 (initial sculpt):** Continuous Voxel-Remeshed plush anatomy established, but side-by-side visual review caught three major fidelity defects: (1) tan hood dome protruded forward across NomPong's cream forehead and clipped the fleece arch, (2) floppy taupe ears were too far back under the hood, (3) overall silhouette was too vertically compressed and triangle count was high (63,324 tris).
- **Iteration 2 (structural correction):** Boolean-carved the front face cavity out of `Reindeer_Hood` so NomPong's oversized cream forehead and continuous scalloped fleece arch sit unobstructed; pulled long scalloped taupe ears forward to frame both cheeks; adjusted proportions toward reference `W/H ≈ 0.74`; enlarged the 3-branch rounded antlers, holly leaves/berries, wrist fleece cuffs, seated paws, and golden keyhole bell.
- **Iteration 3 (flagship polish):** Brought the **white oval nose** (`#FFFFFF`) and delicate warm-taupe shadow bezel slightly forward so the white nose pops unmistakably against the cream muzzle; enlarged and rounded the dark glossy eyes slightly above the puffy cheek ridge; warmed the fleece trim palette (`#F3DEC5`) relative to the cream fur (`#FFF6EE`) to match the illustration's value contrast; replaced the thick top stem with a sleek minimal brass hanging bail + crown bead; reduced geometry to `35,216 tris` / `738.1 KB` GLB.

### Preserved Features vs. Conservatively Inferred Details

| Feature | Reference Fidelity | Notes |
|---|---|---|
| Oversized fluffy cream-white head & wide cloud muzzle | Preserved (Voxel Remesh continuous organic clay sculpt) | No overlapping raw spheres |
| White oval nose (NOT black) | Preserved (`#FFFFFF` + warm-taupe contour bezel) | Clearly legible from front & 3/4 angles |
| Small dark eyes & eye spacing | Preserved (`#231510`, glossy catchlights tucked over cheeks) | Matches warm expression |
| Small red tongue & curved mouth notch | Preserved (`#EE4E41` + `#4A2F24`) | Clean 3D volume |
| Long drooping taupe-brown floppy ears | Preserved (`#AC8773`, scalloped fur silhouette) | Emerge cleanly below hood arch |
| Reindeer hood, 3-branch antlers, reindeer ears, mini red nose & holly | Preserved | Holly correctly placed on viewer's right (`+X`) |
| Red folded scarf, fringed tail & golden keyhole bell | Preserved | Scarf tail & taupe tail on viewer's right (`+X`) |
| Rear hood dome, back of scarf, rear onesie & rear paws | **Conservatively inferred** | Not shown in 2D front reference; modeled smoothly to match front art-toy volume |

---

## 3. Remaining 8 NomPong Variants (`nompong-collection-sheet.jpg`)

All eight cropped references (`nompong-original`, `nompong-santa-hat`, `nompong-fat-santa`, `nompong-sleeping`, `nompong-greeting`, `nompong-gift`, `nompong-star`, `nompong-love`) share the same sculpted NomPong facial anatomy (`build_nompong_base.py`) while preserving pose-specific silhouettes:
- **Fat Santa:** Preserves oversized exposed round belly with cute `x` bellybutton, open red fleece-trimmed jacket, snug dark-brown belt + gold buckle, and Santa hat.
- **Love:** Preserves seated heart-hugging pose and **sculpted taupe paw-pad details** (central pad + 3 toe beans) on both hind paws.
- **Sleeping / Greeting / Gift / Star:** Preserve lying sleepy pose with closed crescent eyes, raised waving paw, reclining gift-hugging pose, and standing star-holding pose.
- Visual review caught floating hanging loops on the 3 tilted Santa-hat variants (`santa-hat`, `fat-santa`, `sleeping`) and an overly wide Fat Santa belt on the first pass; all three were rebuilt and visually verified with flush crown-attached brass loops and snug belt fit.

**Human Approval Status:** `DRAFT_AWAITING_HUMAN_APPROVAL` — no automated approval or synthetic similarity score is claimed.
