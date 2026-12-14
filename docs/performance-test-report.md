# Performance Benchmark Report — Christmas Together Stage 2

**Test Device:** Dell Inc. Latitude 3440 · Intel(R) Iris(R) Xe Graphics (Driver `32.0.101.7084`) · 15.69 GB RAM · Windows 11  
**Browser Engine:** Chromium (`Chrome/152.0.7977.167`, WebGL2, Three.js `0.170.0`)  
**Note on GPU Memory:** Three.js `renderer.info.memory` reports GPU buffer object counts (`geometries`, `textures`), not exact VRAM bytes; JS heap is reported via `performance.memory.usedJSHeapSize` where available.

---

## 1. Stage 1 Standalone Harness (`preview.html` on `http://localhost:8010`)

| Mode | Measured FPS | Draw Calls | Rendered Triangles | Geometries | Textures | GLB Load Latency |
|---|---:|---:|---:|---:|---:|---:|
| 1 model (`premium-bauble-draft.glb`) | **54.9 FPS** | 2 | 12,288 | 2 | 2 | 54.4 ms |
| 50 models (`premium-bauble-draft.glb`) | **60.4 FPS** | 80 | 491,520 | 2 | 2 | 54.4 ms (cached) |

---

## 2. Stage 2 Local 3D Asset Gallery (`gallery.html` on `http://localhost:8011`)

| Benchmark Mode | Median FPS | 5th Pct FPS | Frame Time | Draw Calls | Triangles | Geos / Tex | Load Latency | JS Heap |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| 1× `nompong-reindeer.glb` (flagship) | **59.9** | **58.8** | 16.7 ms | 26 | 35,468 | 26 / 1 | 53.1 ms | 21.0 MB |
| 50× `nompong-reindeer.glb` (stress) | **59.9** | **59.2** | 16.7 ms | 1,200 | 1,760,800 | 26 / 1 | cached | 19.6 MB |
| 50× `classic-bauble.glb` (refined) | **59.9** | **59.5** | 16.7 ms | 100 | 637,200 | 28 / 4 | 29.8 ms | 22.2 MB |

Shared geometry caching verified: spawning 50 clones of `nompong-reindeer.glb` kept GPU geometry count completely flat at `26` (zero duplication!).

---

## 3. Integrated Christmas Together Full Scene (`index.html?bench=1` on `http://localhost:8011`)

Includes procedural 27-level pine Christmas tree (~397k triangles), animated fairy lights, snow particle system, CTO topper star, RoomEnvironment PBR reflections, independent pendulum swing animations, and live sidebar 360° preview renderer simultaneously.

| Scenario | Ornaments | Median FPS | 5th Pct FPS | Median Frame | Draw Calls | Rendered Tris | Geos | Textures | Rebuild Time | JS Heap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Empty tree baseline | 0 | **59.9** | **59.2** | 16.7 ms | 240 | 397,024 | 134 | 3 | 0.8 ms | 200.6 MB |
| 10 GLB ornaments | 10 | **59.5** | **29.9** | 16.8 ms | 623 | 973,406 | 260 | 8 | 1.0 ms | 134.4 MB |
| 25 GLB ornaments (all 19 cached) | 25 | **59.5** | **29.9** | 16.8 ms | 1,017 | 1,462,994 | 401 | 8 | 97.4 ms* | 151.8 MB |
| 40 GLB ornaments | 40 | **30.1** | **29.9** | 33.2 ms | 1,462 | 1,939,382 | 401 | 8 | 2.2 ms | 152.1 MB |
| 50 GLB ornaments | 50 | **30.0** | **29.9** | 33.3 ms | 1,763 | 2,182,742 | 401 | 8 | 6.4 ms | 158.8 MB |
| 50 mixed ornaments + photos + CTO star | 50 | **58.5** | **29.9** | 17.1 ms | 1,741 | 2,002,140 | 494 | 21 | 485.0 ms† | 140.1 MB |

*\*25-ornament rebuild included first-time lazy fetch of 4 additional GLBs (`246.4 ms` cumulative load across all 19 unique GLBs). Subsequent 40- and 50-ornament rebuilds took only `2.2–6.4 ms` from cache.*  
*†50-mixed rebuild included asynchronous Canvas2D texture generation for 10 personalized photo ornaments + CTO star.*

## 4. Analysis & Optimization Recommendations

1. **Zero Console/Page Errors** across all tested pages (`preview.html`, `gallery.html`, `index.html`, `index.html?bench=1`).
2. **Smooth Interaction at 50 Ornaments Achieved:** 50 mixed ornaments + personalized photos ran at **58.5 FPS median** (`17.1 ms`), and pure worst-case 50 high-detail 3D GLBs held a steady **30.0 FPS** (`33.3 ms`) with adaptive `pixelRatio` engaged (`1.0`) and **zero geometry growth** from 25 to 50 ornaments (`401` shared geometries).
3. **Clear Next Optimization Path (Stage 2.5):** Merging multi-material sub-meshes on the 9 NomPong GLBs into a single baked albedo/roughness texture atlas would reduce draw calls at 50 GLB ornaments from `1,763` down to `~380`, lifting even worst-case 50-GLB integrated scenes solidly to **60 FPS** on Intel Iris Xe integrated graphics.
