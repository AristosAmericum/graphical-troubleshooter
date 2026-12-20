# Research: Can Sam's Local Tooling Generate 3D Meshes for the Demo?

Read-only inspection of `~/Developer/ImageTo3DMesh` and `~/Developer/Hunyuan3D-2.1`, 2026-08-21.
Question: could either turn a Tesla manual illustration into an inspectable mesh for the graphical-troubleshooter demo?

**Verdict: not for phase 1. `viable = false.`**

## 1. ImageTo3DMesh — it's an empty scaffold

Path: `/Users/user/Developer/ImageTo3DMesh`

- `app.py` (both outer and inner copies) is a 7-line FastAPI hello-world returning `{"Hello": "World!"}`. There is **no mesh-generation code anywhere in the repo** — no model calls, no Hunyuan import, no 3D library.
- It is a HuggingFace Spaces Docker template: `Dockerfile` is the stock HF `python:3.9` + `pip install fastapi uvicorn` + `uvicorn app:app --port 7860` recipe. Inner `imageTo3D/` is a clone of HF Space `Clownalope/imageTo3D` with two commits ("initial commit", "Add application file"); the outer directory is a git repo with zero commits and all files untracked. Outer `requirement.txt` contains a vim artifact (`XXfastapi:wq`) — it was never even installed from.
- **Not wired to Hunyuan3D or any backend.** It is a project intention, not a tool. Nothing to run.

## 2. Hunyuan3D-2.1 — real tool, wrong hardware, wrong input

Path: `/Users/user/Developer/Hunyuan3D-2.1` (clone of Tencent's HF Space; reference only per folder-map rules — untouched).

### What it is
Two-stage image→3D pipeline:
1. **Shape** — `Hunyuan3DDiTFlowMatchingPipeline` (3.3B flow-matching DiT, fp16 variant, `tencent/Hunyuan3D-2.1` from HF Hub, weights not yet downloaded locally — HF cache is empty). Upstream states **10 GB VRAM** for shape.
2. **Texture** — `Hunyuan3DPaintPipeline` (2B PBR multiview model). **21 GB VRAM**; 29 GB for both.

- **Input:** a single RGBA image (RGB inputs go through `rembg` background removal). `demo.py` is exactly `image → mesh.export('demo.glb') → paint → textured GLB`.
- **Output:** GLB via trimesh (OBJ trivially exportable from there).

### Hardware reality on this machine (Apple M1, 16 GB RAM, macOS)
- Upstream tested on an **A100, Python 3.10, torch 2.5.1+cu124**. `requirements.txt` pins `cupy-cuda12x`; repo root ships `custom_rasterizer-0.1-cp310-cp310-linux_x86_64.whl` — a Linux x86_64 wheel, unusable on macOS arm64.
- **Texture stage is CUDA-only in practice**: needs the `custom_rasterizer` CUDA extension (`rasterizer_gpu.cu`) plus a DifferentiableRenderer compile. Not runnable on this Mac, and Docker-on-Mac gives no NVIDIA GPU, so containerizing doesn't help.
- **Shape stage on Apple Silicon is contemplated but marginal**: `gradio_app.py:897` falls back to `mc_algo='mc'` (skimage marching cubes, CPU) when `device` is `cpu`/`mps` instead of the CUDA `dmc` path, so shape-only on MPS is an upstream-acknowledged path. But: 3.3B fp16 ≈ 6.6 GB weights + DINOv2 encoder + VAE + volume-decode grid pushes hard against 16 GB unified memory; local Python is Homebrew **3.14.2 with no torch installed** (pinned deps need a fresh 3.10/3.11 venv); shape weights are a multi-GB download; and even when it works, community experience is minutes-to-tens-of-minutes per mesh on MPS, untextured, with unverified MPS op coverage. Days of setup for a maybe.

### Input mismatch — the deeper problem
Hunyuan3D is trained on photo-like object images with clean silhouettes. Tesla manual illustrations are **grayscale line-art**: exploded views, arrows, callout numbers, multiple parts per figure. Feeding those in would produce blobby, wrong meshes — not an "inspectable window regulator." Worse, the corpus **never downloaded image bytes** — only `service.tesla.com` URLs (e.g., the Window Regulator Motor R&R page has exactly 1 non-icon image, remote). Getting inputs means a new fetch pass, and DEMO-PLAN explicitly lists image download as a phase-1 non-goal.

## 3. Assessment for the demo

| Option | Feasible here? | Quality | Effort |
|---|---|---|---|
| ImageTo3DMesh | No — empty stub | n/a | Would be a from-scratch build |
| Hunyuan3D shape-only, M1/MPS | Marginal (16 GB ceiling, unverified) | Poor on line-art input, untextured | Days |
| Hunyuan3D full (shape+texture) | No — CUDA/Linux only, 29 GB VRAM | n/a locally | Requires rented GPU |

**Phase 1 needs none of this.** The demo is a static Sigma.js graph (symptom → fault → check → procedure) served on homeserver:8080; 3D visualization appears nowhere in the DEMO-PLAN milestones and "image download" is an explicit non-goal. Mesh generation is a solution without a phase-1 problem.

**If 3D ever becomes a pitch moment (phase 4 stretch, at most):** (a) run Hunyuan3D shape-only on a rented CUDA box or the public HF Space and hand-curate one or two hero meshes offline — noting that manual illustrations remain bad inputs; a photo of a real regulator would work better; (b) use an openly licensed GLB (e.g., CC-licensed door/regulator model) in `<model-viewer>`; or (c) skip 3D — the graph *is* the product. None of these belong in phase 1.
