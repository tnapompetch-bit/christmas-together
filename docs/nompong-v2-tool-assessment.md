# NomPong v2 — Environment & Tool Capability Assessment

**Audited:** 2026-12-18 (Local Windows Workstation)  
**Target Repository:** `C:\Users\Tanakrit\.gemini\antigravity\scratch\christmas-together`  
**Reference Source:** `C:\Users\Tanakrit\Downloads\Nompong` (13 PNG turnaround files preserved unaltered)

---

## 1. Workstation Hardware Assessment

| Resource | Measured Value | Implication for 3D Production |
|---|---|---|
| **CPU** | 13th Gen Intel Core i5-1335U | Sufficient for Blender CPU sculpting/remeshing/baking and Cycles/EEVEE renders |
| **GPU** | Intel(R) Iris(R) Xe Graphics (integrated) | **No NVIDIA CUDA GPU (`nvidia-smi` not found)** — local GPU neural 3D inference is not viable |
| **System RAM** | 15.69 GB | Safe for Blender 4.3.2, PIL/OpenCV, and GLB optimization; insufficient for CPU Hunyuan3D-2 |
| **Disk Space** | `C:` 11.69 GB free · `D:` 106.98 GB free | Store `.blend` masters, renders, and working caches cleanly without filling `C:` |

---

## 2. 3D Generation & Modeling Tool Evaluation

| Tool / Option | Current Status | Auth / Licensing | Hardware Compatibility | Verdict for NomPong v2 |
|---|---|---|---|---|
| **Option A: Tripo AI (Multi-View Image-to-3D)** | Available in Antigravity Marketplace (`antigravity-plugins-partners/plugin/tripo-3d`), **not yet installed**; no `TRIPO_API_KEY` env var | Requires Tripo account / API credits (free tier credits available; commercial license per plan) | Cloud API — **100% compatible** (zero local GPU needed) | **PRIMARY RECOMMENDED** — Native 4-view (`front/left/back/right`) Image-to-3D excels at stylized collectible plush/art-toy silhouettes and PBR textures |
| **Option B: Meshy AI (Multi-View Image-to-3D)** | Available in Antigravity Marketplace (`antigravity-plugins-partners/plugin/meshy`), **not yet installed**; no `MESHY_API_KEY` env var | Requires Meshy account / credits | Cloud API — **100% compatible** (zero local GPU needed) | **STRONG ALTERNATIVE** — Multi-view Image-to-3D + PBR texturing + direct GLB export |
| **Option C: ComfyUI + Hunyuan3D (Local & HF Cloud)** | Local `D:\ComfyUI` runs `torch 2.10.0+cpu` (`cuda: False`, 0 3D weights). **Live HF Space tests (2026-12-18):** `tencent/Hunyuan3D-2mv` & `tencent/Hunyuan3D-2` have **Texture Generation disabled** (shape-only); `tencent/Hunyuan3D-2.1` requires **`270s` ZeroGPU** (rejected on Free tier; requires Hugging Face PRO). | Local: open-source; HF Cloud: requires **HF PRO** for textured 2.1 | Local blocked (no CUDA); HF free tier blocked on textured generation | **BLOCKED ON FREE TIER** — Cannot produce textured `.glb` without an NVIDIA GPU or Hugging Face PRO |
| **Option D: Blender 4.3.2 Sculpting & Refinement** | **Installed & verified** at `D:\tools\blender-4.3.2-windows-x64\blender.exe` (`io_scene_gltf2`, `io_scene_fbx` active) | Free & open-source (GPL) | **100% compatible** (background CLI & Python `bpy` verified) | **ESSENTIAL FOR REFINEMENT, BAKING, OPTIMIZATION & RENDERING** — Should refine a generated Tripo/Meshy base mesh rather than building from primitive spheres |
| **Blender MCP** | **Not installed / not connected** (only `supabase_mcp` active) | Optional | N/A | Optional — reproducible Blender Python CLI workflow is fully automated without Blender MCP |
| **Materialiq Add-on** | **Not installed** in Blender 4.3.2 | Commercial add-on (polygoniq); do not purchase without approval | N/A | Not required — custom Blender Principled BSDF plush/velvet/brass PBR shaders + Cycles/baked 1024–2048 px maps cover all collectible plush materials cleanly |
| **Python Mesh & Texture Tooling** | Python 3.13.14 (`PIL`, `cv2`, `numpy`, `requests`, `huggingface_hub` installed; `trimesh`/`pymeshlab`/`open3d` not installed) | Open-source | Compatible | Blender 4.3.2 `bpy` already handles Voxel Remesh, Decimate, Smart UV Project, Cycles PBR texture baking, and Draco/WebGL GLB export natively |

---

## 3. Recommended Production Pipeline (NomPong Reindeer Benchmark First)

1. **Multi-View Extraction (Completed):** All 9 characters extracted from `C:\Users\Tanakrit\Downloads\Nompong` into normalized `1024×1024` `front.png`, `left.png`, `back.png`, `right.png` views with shared ground baseline and SHA-256 manifest (`asset-pipeline/reports/nompong-v2-reference-manifest.json`).
2. **Base Mesh Generation (Requires User Action — Option A or B):**
   - **Fastest in-editor path:** Install **Tripo 3D** (`antigravity-plugins-partners/plugin/tripo-3d`) or **Meshy** (`antigravity-plugins-partners/plugin/meshy`) from the Marketplace card and sign in, so Antigravity can directly submit the 4 normalized views of `nompong-reindeer` and download the raw GLB.
   - **Manual web upload alternative (zero plugin needed):** Upload the 4 extracted images from `asset-pipeline/source-references/nompong-v2/nompong-reindeer/` (`front.png`, `left.png`, `back.png`, `right.png`) to Tripo3D or Meshy web UI (Multi-View Image-to-3D), download the generated GLB, and save it to `asset-pipeline/incoming/nompong-reindeer-raw.glb`.
3. **Blender 4.3.2 Refinement & Optimization (Automated Pipeline Ready):**
   - Import raw GLB into Blender 4.3.2 -> save high-res **Master `.blend`** -> align orientation (+Z front / Y-up), repair artifacts, refine antlers/eyes/muzzle/scarf/bell/fur details, attach brass hanging loop at exact `(0, 0, 0)` top anchor, optimize to `10,000–30,000` triangles, bake/pack `1024–2048 px` PBR textures, export **Web GLB** (`1–5 MB` target).
4. **Orthographic Visual Quality Gate (Automated Script Ready):**
   - Render Front / Back / Left / Right / Three-Quarter + 360° Turntable strip via `asset-pipeline/scripts/render_nompong_gate.py`.
   - Composite side-by-side comparison sheet against the 4 turnaround reference views.
   - Present visual evidence + rubric scorecard for **Human Approval Gate (target ≥ 85/100)** before producing the remaining 8 characters.
