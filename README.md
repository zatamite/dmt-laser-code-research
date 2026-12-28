# DMT Laser "Code of Reality" — Empirical & Computational Research Pipeline (Track A)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/zatamite/dmt-laser-code-research/blob/main/colab/phase1b_gpu_clip_dinov2_speckle_null.ipynb)

CPU-only, reproducible open-data investigation into the **DMT 650 nm laser "code" phenomenon** popularized by Danny Goler (*Shawn Ryan Show* #320, clip `R0BDoAH1cQs`).

- **1-Click Colab L4 / A100 / H100 (Phase 1B):** [Open `phase1b_gpu_clip_dinov2_speckle_null.ipynb` in Colab](https://colab.research.google.com/github/zatamite/dmt-laser-code-research/blob/main/colab/phase1b_gpu_clip_dinov2_speckle_null.ipynb) — auto-fetches `benchmarks.npz` & `benchmarks_meta.json` directly from GitHub, **auto-tunes VRAM batch sizes for L4 (24 GB) / A100 / H100**, **auto-saves all outputs to Google Drive** (`/content/drive/MyDrive/DMT_Laser_Research/phase1b_outputs/`), flushes FUSE cache, and **auto-disconnects the runtime** (`runtime.unassign()`).
- **Dedicated Google Drive Workspace:** [`DMT_Laser_Research`](https://drive.google.com/drive/folders/1EIPt4vBW2P5j-kM6M2wcJNm4_bhNOhlU) (`phase1b_outputs/`, `track_a_reports/`, `track_b_divergent/`)
- **Google NotebookLM Workspace:** [DMT Laser Code Research (Track A + Divergent Track B)](https://notebook.google.com/notebook/58408bf5-89aa-4f65-b3c4-0c7877dfbcda)
- **Separate Independent Divergent Study (Track B):** [`zatamite/dmt-visible-language-divergent`](https://github.com/zatamite/dmt-visible-language-divergent) — maintained in its own isolated Git repository (closed-eye counter-examples, Paleolithic/entoptic sign families, symmetry eigenmodes, and forensic D₄ twin hunt).

## Core Documents & Visual Plates

- **Public Plain-English Paper (Zenodo Preprint Package):** [The_DMT_Laser_Code_Explained.md](paper/The_DMT_Laser_Code_Explained.md) · [PDF (`12` pages)](paper/The_DMT_Laser_Code_Explained.pdf) · [Zenodo Upload Guide](paper/ZENODO_UPLOAD_GUIDE.md) · [`CITATION.cff`](CITATION.cff) · [`.zenodo.json`](.zenodo.json)
- **Clean 42-Drawing / Burst-Removed Neural Audit:** [`outputs/metrics/clean_neural_audit.json`](outputs/metrics/clean_neural_audit.json) (`src/07_clean_neural_audit.py`)
- **Technical Whitepaper (H0–H3 Matrix & Full Source Index):** [REPORT_THESIS_AND_ROSETTA_VERDICT.md](REPORT_THESIS_AND_ROSETTA_VERDICT.md)
- **Pre-Registered Blinded Experimental Redesign:** [PHASE2_BLINDED_PROTOCOL.md](PHASE2_BLINDED_PROTOCOL.md)
- **Phase 2 Blinded Stimulus Kit (`Arm A–F` + 10k-Perm Harness):** [`phase2_stimulus_kit/`](phase2_stimulus_kit/)
- **Visual Evidence Plates:**
  - [`fig01_corpus_overview_and_bias.png`](outputs/figures/fig01_corpus_overview_and_bias.png) — Trials, bibliography shift, `0/94` null-report bias & recognition consensus
  - [`fig02_dmt_glyph_atlas_stratified.png`](outputs/figures/fig02_dmt_glyph_atlas_stratified.png) — All 73 human-drawn DMT PNGs vs. 18 programmatic site 3×3 lattice SVGs
  - [`fig03_speckle_to_glyph_pipeline.png`](outputs/figures/fig03_speckle_to_glyph_pipeline.png) — Goodman 650 nm coherent speckle (`C = 0.990`) → V1 Gabor skeletons vs. real DMT laser drawings
  - [`fig04_changizi_topology_and_scripts.png`](outputs/figures/fig04_changizi_topology_and_scripts.png) — Changizi junction profiles, JSD heatmap, orthogonality artifact & symmetry
  - [`fig05_embedding_clustering_and_nearest_matches.png`](outputs/figures/fig05_embedding_clustering_and_nearest_matches.png) — 2D PCA, silhouette curve (`k=2..20`), and nearest Katakana/Math/Speckle matches
  - [`fig06_phase2_arms_verification.png`](outputs/figures/fig06_phase2_arms_verification.png) — Phase 2 Arms A–F, exact Arm A vs. B Fourier PSD match (`rel-L2 = 8.73e-10`), and Goodman vs. Gaussian PDF check
  - [`fig_phase1b_clip_dinov2_speckle_null.png`](outputs/figures/fig_phase1b_clip_dinov2_speckle_null.png) — **Phase 1B (L4 Complete):** CLIP ViT-L/14 max cosine across `100,352` GPU Goodman 650 nm speckle-V1 crops (`phase1b_summary.json`)

## Two Questions Examined Strictly

1. **Mechanism ("Why is it happening?"):** Coherent 650 nm laser speckle optics (Goodman statistics), the Apple Vision Pro static-photo test, 5-HT2A vs. NMDA neuropharmacology, Bressloff–Cowan V1 cortical geometry, and Changizi et al. (2006) natural-scene contour junctions vs. priming/selection bias.
2. **Decipherment ("Rosetta Stone — language, math, or visual primitives?"):** Quantitative topological, geometric, clustering, information-theoretic, and nearest-neighbor comparison of the open CC-BY-4.0 `dmtcode.com` v4.2 corpus (`73` human-drawn PNGs, `18` separate programmatic 3×3 site SVGs, `13/77` vector `registry_glyphs` with `stroke_data`) against real writing systems (Japanese Katakana, Hebrew, Latin, Greek), mathematical operators, synthetic speckle-V1 ridge skeletons, and matched random-stroke null controls.

## Local Reproduction (100% CPU-Only)

```powershell
.venv\Scripts\python.exe src\01_ingest_data.py
.venv\Scripts\python.exe src\02_generate_benchmarks.py
.venv\Scripts\python.exe src\03_speckle_v1_sim.py
.venv\Scripts\python.exe src\04_analyze_corpus.py
.venv\Scripts\python.exe src\05_render_plates.py
.venv\Scripts\python.exe src\06_build_phase2_arms.py
.venv\Scripts\python.exe phase2_stimulus_kit\analyze_phase2_session.py --smoke-test
```

## Data License & Attribution

- `data/raw/dmtcode_v4.2.json` is licensed under **CC-BY-4.0** (https://creativecommons.org/licenses/by/4.0/).
- `data/raw/goler_2025_ipi_letters.pdf` is archived for research analysis from *IPI Letters* (Vol. 3, Issue 1, 2025).
