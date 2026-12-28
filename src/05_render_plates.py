"""Step 6: Render 5 publication-grade visual evidence plates (200-220 DPI) in outputs/figures/."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter
from skimage.feature import hog
from sklearn.decomposition import PCA

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT_M = ROOT / "outputs" / "metrics"
OUT_F = ROOT / "outputs" / "figures"

BG = "#0F1117"
PANEL = "#171A23"
TEXT = "#E8ECF4"
MUTED = "#9AA4B2"
GRID = "#2A3040"
PAL = {
    "DMT_laser_naive": "#FF4D6D",
    "DMT_laser_exposed_unk": "#FF9F1C",
    "DMT_closed_eye": "#C77DFF",
    "DMT_other_drawn": "#4CC9F0",
    "Sober_baseline": "#A0AEC0",
    "DMT_site_svgs": "#FF006E",
    "DMT_vector_13": "#3A86FF",
    "Katakana": "#2EC4B6",
    "Hebrew": "#F72585",
    "Latin": "#72EFDD",
    "Greek": "#80ED99",
    "Math_Ops": "#FFD166",
    "Speckle_V1": "#EF476F",
    "Random_Strokes": "#6C757D",
}


def style_ax(ax):
    ax.set_facecolor(PANEL)
    ax.tick_params(colors=TEXT, labelsize=8.3)
    for sp in ax.spines.values():
        sp.set_color(GRID)
    ax.grid(color=GRID, linestyle="--", linewidth=0.5, alpha=0.55)
    ax.title.set_color(TEXT)
    ax.xaxis.label.set_color(TEXT)
    ax.yaxis.label.set_color(TEXT)


def fig01_corpus_overview_and_bias(summary: dict, sym: pd.DataFrame):
    fig = plt.figure(figsize=(15.5, 10.2), facecolor=BG)
    gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.35, wspace=0.25, left=0.07, right=0.96, top=0.885, bottom=0.08)

    sa = summary["test_a_priming_and_bias"]["community_symbols_audit"]
    te = summary["test_e_pharmacology_and_timeline"]
    dh = summary["test_a_priming_and_bias"]["data_hygiene_catch"]
    fig.suptitle(
        "DMT Laser 'Code of Reality' — Open Corpus Overview & Data-Hygiene Audit (dmtcode.com v4.2)",
        color=TEXT, fontsize=14, fontweight="bold", y=0.955
    )
    fig.text(
        0.5, 0.922,
        f"{te['n_trials_total']} trials  |  {te['n_bibliography_total']} bibliography records  |  "
        f"{sa['n_symbols']} symbols ({dh['community_symbols_human_pngs']} human PNGs + {dh['community_symbols_site_3x3_svgs_parsed']} site SVGs + 3 decorative)  |  "
        f"{dh['registry_glyphs_with_stroke_data']}/{dh['registry_glyphs_total']} registry_glyphs carry stroke_data",
        color=MUTED, fontsize=8.8, ha="center"
    )

    # (A) Trials by compound
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1)
    tc = te["trials_by_compound"]
    comps = sorted(tc.keys(), key=lambda c: tc[c]["n"], reverse=True)[:8]
    y_pos = np.arange(len(comps))
    pos_v = np.array([tc[c]["outcomes"].get("positive_report", 0) for c in comps])
    neg_v = np.array([tc[c]["outcomes"].get("null_or_negative", 0) for c in comps])
    unk_v = np.array([tc[c]["n"] for c in comps]) - pos_v - neg_v
    ax1.barh(y_pos, pos_v, color="#2EC4B6", label="Positive report signal")
    ax1.barh(y_pos, neg_v, left=pos_v, color="#FF4D6D", label="Null / negative signal")
    ax1.barh(y_pos, unk_v, left=pos_v + neg_v, color="#4A5568", label="Other / unspecified")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(comps, fontsize=9)
    ax1.invert_yaxis()
    ax1.set_xlabel("Documented Trial / Experiment Mentions")
    ax1.set_title("(A) Trials by Compound & Outcome Signal", fontweight="bold", pad=8)
    ax1.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=8, loc="lower right")

    # (B) Pre-2020 vs Post-2020 bibliography keyword shift
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2)
    era = te["bibliography_by_era"]
    kws = ["laser", "code", "glyph", "visible_language", "form_constant", "entoptic", "simulation", "5_meo", "ketamine", "speckle"]
    n_pre = max(1, era["pre_2020"]["n"])
    n_post = max(1, era["post_2020"]["n"])
    r_pre = [100.0 * era["pre_2020"]["keyword_hits"].get(k, 0) / n_pre for k in kws]
    r_post = [100.0 * era["post_2020"]["keyword_hits"].get(k, 0) / n_post for k in kws]
    x = np.arange(len(kws))
    w = 0.38
    ax2.bar(x - w/2, r_pre, width=w, color="#4CC9F0", label=f"Pre-2020 (n={era['pre_2020']['n']})")
    ax2.bar(x + w/2, r_post, width=w, color="#FF9F1C", label=f"Post-2020 (n={era['post_2020']['n']})")
    ax2.set_xticks(x)
    ax2.set_xticklabels([k.replace("_", "\n") for k in kws], fontsize=7.5)
    ax2.set_ylabel("% of Bibliography Entries Mentioning Term")
    ax2.set_title("(B) Pre-2020 vs. Post-2020 Literature Shift", fontweight="bold", pad=8)
    ax2.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=8)

    # (C) Community registry priming & null-report bias
    ax3 = fig.add_subplot(gs[1, 0])
    style_ax(ax3)
    pe = sa["prior_exposure_counts"]
    cats = ["Naive\n(no prior exp.)", "Exposed /\nprimed", "Priming\nmissing", "Sober\nbaseline", "Null report\n(no code!)"]
    vals = [pe.get("naive", 0), pe.get("exposed", 0), pe.get("missing", 0), sa["is_sober_baseline_true"], sa["is_null_report_true"]]
    bars = ax3.bar(cats, vals, color=["#2EC4B6", "#FF9F1C", "#6C757D", "#A0AEC0", "#FF4D6D"], width=0.62)
    for b, v in zip(bars, vals):
        ax3.text(b.get_x() + b.get_width()/2, v + 1.0, f"{v}", ha="center", va="bottom", color=TEXT, fontsize=9, fontweight="bold")
    ax3.set_ylabel("Count (out of 94 symbols)")
    ax3.set_ylim(0, max(vals) + 12)
    ax3.set_title(f"(C) Community Registry Bias Audit ({sa['is_null_report_true']} Null Reports Logged)", fontweight="bold", pad=8)

    # (D) Recognized vs Not-a-match consensus
    ax4 = fig.add_subplot(gs[1, 1])
    style_ax(ax4)
    rng = np.random.default_rng(7)
    rec = sym["recognized_count"].values + rng.uniform(-0.12, 0.12, len(sym))
    nam = sym["not_a_match_count"].values + rng.uniform(-0.12, 0.12, len(sym))
    sc_c = ["#2EC4B6" if p == "naive" else ("#FF9F1C" if p == "exposed" else "#6C757D")
            for p in sym["prior_exposure"].fillna("missing")]
    ax4.scatter(rec, nam, c=sc_c, s=44, alpha=0.85, edgecolors="#FFFFFF", linewidths=0.4)
    ax4.set_xlabel("Community 'Recognized' Count (jittered)")
    ax4.set_ylabel("Community 'Not a Match' Count (jittered)")
    ax4.set_title(
        f"(D) Community Recognition Votes ({sa['recognized_count_sum']} rec / {sa['not_a_match_sum']} miss, {sa['recognized_count_nonzero']}/94 >0)",
        fontweight="bold", pad=8
    )
    for lbl, col in [("Naive", "#2EC4B6"), ("Exposed", "#FF9F1C"), ("Missing", "#6C757D")]:
        ax4.scatter([], [], c=col, label=lbl, s=36)
    ax4.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=8, loc="upper right")

    fig.savefig(OUT_F / "fig01_corpus_overview_and_bias.png", dpi=220, facecolor=BG)
    plt.close(fig)


def fig02_dmt_glyph_atlas_stratified(bm_npz, bm_meta: dict):
    drawn_bms = bm_npz["DMT_drawn"]
    drawn_meta = bm_meta["dmt_drawn_meta"]
    svg_bms = bm_npz["DMT_site_svgs"]
    svg_meta = bm_meta["dmt_site_svg_meta"]

    groups = [
        ("Human-Drawn: 650 nm Laser — Naive (unprimed)", drawn_bms, drawn_meta,
         lambda m: not m["is_sober_baseline"] and m["source_method"] == "laser_650nm" and m["priming_group"] == "naive", "#FF4D6D"),
        ("Human-Drawn: 650 nm Laser — Exposed / Unknown", drawn_bms, drawn_meta,
         lambda m: not m["is_sober_baseline"] and m["source_method"] == "laser_650nm" and m["priming_group"] != "naive", "#FF9F1C"),
        ("Human-Drawn: Closed-Eye DMT", drawn_bms, drawn_meta,
         lambda m: not m["is_sober_baseline"] and m["source_method"] == "closed_eye", "#C77DFF"),
        ("Human-Drawn: Other / Open-Eye / Unstated DMT", drawn_bms, drawn_meta,
         lambda m: not m["is_sober_baseline"] and m["source_method"] not in ("laser_650nm", "closed_eye"), "#4CC9F0"),
        ("Human-Drawn: Sober Baseline Controls", drawn_bms, drawn_meta,
         lambda m: m["is_sober_baseline"], "#A0AEC0"),
        ("SEPARATE — Programmatic Site 3x3 Orthogonal Lattice SVGs (NOT human sketches!)", svg_bms, svg_meta,
         lambda m: True, "#FF006E"),
    ]
    ncols = 11
    rows_layout = []
    for title, arr, meta_list, pred, col in groups:
        idxs = [i for i, m in enumerate(meta_list) if pred(m)]
        nrows = max(1, int(np.ceil(len(idxs) / ncols)))
        rows_layout.append((title, arr, meta_list, idxs, col, nrows))

    total_rows = sum(r[5] for r in rows_layout)
    fig = plt.figure(figsize=(15.5, 1.55 * total_rows + 1.55), facecolor=BG)
    fig.suptitle(
        "Complete Stratified Atlas: 73 Human-Drawn DMT PNGs vs. 18 Programmatic Site 3×3 Lattice SVGs",
        color=TEXT, fontsize=14, fontweight="bold", y=0.985
    )
    fig.text(
        0.5, 0.964,
        "Normalized 64×64, uniform ~3 px thinned strokes  |  Labels: id[:5] · priming (N=naive, E=exposed, ?=missing) · r=recognized votes",
        color=MUTED, fontsize=8.8, ha="center"
    )

    outer = gridspec.GridSpec(len(rows_layout), 1, figure=fig, height_ratios=[r[5] for r in rows_layout],
                              hspace=0.50, left=0.025, right=0.975, top=0.935, bottom=0.02)
    for gi, (title, arr, meta_list, idxs, col, nrows) in enumerate(rows_layout):
        inner = gridspec.GridSpecFromSubplotSpec(nrows, ncols, subplot_spec=outer[gi], wspace=0.14, hspace=0.28)
        pos = outer[gi].get_position(fig)
        fig.text(pos.x0, pos.y1 + 0.009, f"{title}  (n = {len(idxs)})", color=col, fontsize=10.2, fontweight="bold")
        for k, idx in enumerate(idxs):
            r, c = divmod(k, ncols)
            ax = fig.add_subplot(inner[r, c])
            ax.set_facecolor("#11141C")
            ax.imshow(arr[idx], cmap="gray", vmin=0, vmax=1, interpolation="nearest")
            ax.set_xticks([]); ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_color(col)
                sp.set_linewidth(0.85)
            m = meta_list[idx]
            pg_s = "N" if m["priming_group"] == "naive" else ("E" if m["priming_group"] == "exposed" else "?")
            ax.set_title(f"{m['id'][:5]}·{pg_s}·r{m['recognized_count']}", color=MUTED, fontsize=6.4, pad=1.8)

    fig.savefig(OUT_F / "fig02_dmt_glyph_atlas_stratified.png", dpi=190, facecolor=BG)
    plt.close(fig)


def fig03_speckle_to_glyph_pipeline(sp_npz, bm_npz, bm_meta: dict, sp_stats: dict):
    fig = plt.figure(figsize=(15.5, 9.6), facecolor=BG)
    fig.suptitle(
        "Hypothesis H1 Physics Test: 650 nm Coherent Laser Speckle → V1 Gabor Ridge Skeletons vs. Real DMT Drawings",
        color=TEXT, fontsize=13.2, fontweight="bold", y=0.96
    )
    fig.text(
        0.5, 0.928,
        f"Goodman speckle contrast C = {sp_stats['goodman_speckle_contrast_mean']:.3f} vs. incoherent wall C = {sp_stats['incoherent_control_contrast']:.4f} "
        f"({sp_stats['contrast_ratio_coherent_vs_incoherent']:.1f}×)  |  "
        f"Static-photo repeat IoU = {sp_stats['static_photo_repeat_iou']:.3f} vs. drifting phase IoU = {sp_stats['large_phase_drift_iou']:.3f}",
        color=MUTED, fontsize=9, ha="center"
    )

    top_gs = gridspec.GridSpec(1, 4, figure=fig, left=0.04, right=0.96, top=0.87, bottom=0.52, wspace=0.14)
    field = sp_npz["example_speckle_field"]
    incoh = sp_npz["example_incoherent_field"]
    wta = sp_npz["example_gabor_wta"]
    skel = sp_npz["example_skeleton_full"]
    sl = slice(160, 340)

    panels = [
        (incoh[sl, sl], "1. Incoherent Wall Control\n(Smooth LED, C = 0.0014)", "inferno", (0.95, 1.05)),
        (np.log1p(2.2 * field[sl, sl]), "2. 650 nm Coherent Laser Speckle\n(Goodman FFT, C = 0.990)", "afmhot", None),
        (wta[sl, sl], "3. V1 Gabor Orientation Energy\n(8-orient WTA, 5-HT2A gain)", "magma", None),
        (skel[sl, sl], "4. Thinned Ridge Skeleton\n(Candidate Glyph Primitives)", "gray", (0, 1)),
    ]
    for i, (img, ttl, cmap, vlim) in enumerate(panels):
        ax = fig.add_subplot(top_gs[0, i])
        ax.imshow(img, cmap=cmap, vmin=vlim[0] if vlim else None, vmax=vlim[1] if vlim else None, interpolation="nearest")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values(): sp.set_color(GRID)
        ax.set_title(ttl, color=TEXT, fontsize=9.3, fontweight="bold", pad=6)

    bot_gs = gridspec.GridSpec(1, 2, figure=fig, left=0.04, right=0.96, top=0.43, bottom=0.05, wspace=0.10)
    sp_bms = sp_npz["Speckle_V1"]
    dmt_bms = bm_npz["DMT_drawn"]
    laser_idx = [i for i, m in enumerate(bm_meta["dmt_drawn_meta"]) if m["source_method"] == "laser_650nm" and not m["is_sober_baseline"]]
    sp_pick = np.linspace(0, len(sp_bms) - 1, 16, dtype=int)
    dl_pick = [laser_idx[k] for k in np.linspace(0, len(laser_idx) - 1, min(16, len(laser_idx)), dtype=int)]
    fig.text(0.26, 0.453, f"5. Synthetic 650 nm Speckle-V1 Candidates ({len(sp_pick)} / {len(sp_bms)} generated)", color="#EF476F", fontsize=10, fontweight="bold", ha="center")
    fig.text(0.74, 0.453, f"6. Real Human-Drawn 650 nm Laser DMT PNGs ({len(dl_pick)} / {len(laser_idx)} non-sober)", color="#2EC4B6", fontsize=10, fontweight="bold", ha="center")

    g_left = gridspec.GridSpecFromSubplotSpec(2, 8, subplot_spec=bot_gs[0, 0], wspace=0.10, hspace=0.12)
    for k, idx in enumerate(sp_pick):
        ax = fig.add_subplot(g_left[k // 8, k % 8])
        ax.imshow(sp_bms[idx], cmap="Reds", vmin=0, vmax=1.2, interpolation="nearest")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values(): sp.set_color("#EF476F"); sp.set_linewidth(0.7)

    g_right = gridspec.GridSpecFromSubplotSpec(2, 8, subplot_spec=bot_gs[0, 1], wspace=0.10, hspace=0.12)
    for k, idx in enumerate(dl_pick):
        ax = fig.add_subplot(g_right[k // 8, k % 8])
        ax.imshow(dmt_bms[idx], cmap="GnBu", vmin=0, vmax=1.2, interpolation="nearest")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values(): sp.set_color("#2EC4B6"); sp.set_linewidth(0.7)

    fig.savefig(OUT_F / "fig03_speckle_to_glyph_pipeline.png", dpi=220, facecolor=BG)
    plt.close(fig)


def fig04_changizi_topology_and_scripts(summary: dict, df: pd.DataFrame):
    ts = summary["test_c_topology_and_matching"]["topology_summary"]
    pops = summary["test_c_topology_and_matching"]["populations_analyzed"]
    jsd = pd.read_csv(OUT_M / "cross_population_distances.csv", index_col=0)

    fig = plt.figure(figsize=(16.5, 11.0), facecolor=BG)
    gs = gridspec.GridSpec(2, 2, figure=fig, width_ratios=[1.15, 1.0], height_ratios=[1.0, 1.0],
                           left=0.12, right=0.96, top=0.89, bottom=0.09, hspace=0.46, wspace=0.28)
    fig.suptitle(
        "Quantitative Topology & Geometry: Changizi Junctions, Site-SVG Orthogonality Artifact & Script Divergence",
        color=TEXT, fontsize=13.3, fontweight="bold", y=0.955
    )

    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1)
    y = np.arange(len(pops))
    pL = np.array([ts[p]["p_L"] for p in pops])
    pT = np.array([ts[p]["p_T"] for p in pops])
    pX = np.array([ts[p]["p_X"] for p in pops])
    pO = np.array([ts[p]["p_loop"] for p in pops])
    ax1.barh(y, pL, color="#4CC9F0", label="L-corners (≥55°)")
    ax1.barh(y, pT, left=pL, color="#FF9F1C", label="T / Y-junctions")
    ax1.barh(y, pX, left=pL + pT, color="#FF4D6D", label="X-junctions (4+)")
    ax1.barh(y, pO, left=pL + pT + pX, color="#2EC4B6", label="Closed loops")
    ax1.set_yticks(y)
    ax1.set_yticklabels([f"{p} (n={ts[p]['n']})" for p in pops], fontsize=7.8)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 1.0)
    ax1.set_xlabel("Proportion of Junction Features")
    ax1.set_title("(A) Changizi et al. (2006) Topological Junction Profile", fontweight="bold", pad=8)
    ax1.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.19), ncol=4)

    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2)
    im = ax2.imshow(jsd.values, cmap="viridis_r", vmin=0.0, vmax=0.70, aspect="auto")
    ax2.set_xticks(np.arange(len(jsd.columns)))
    ax2.set_yticks(np.arange(len(jsd.index)))
    ax2.set_xticklabels(jsd.columns, rotation=42, ha="right", fontsize=7.2)
    ax2.set_yticklabels(jsd.index, fontsize=7.2)
    for i in range(jsd.shape[0]):
        for j in range(jsd.shape[1]):
            val = jsd.values[i, j]
            ax2.text(j, i, f"{val:.2f}", ha="center", va="center", color="white" if val > 0.34 else "black", fontsize=5.5)
    cbar = fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    cbar.ax.tick_params(colors=TEXT, labelsize=8)
    cbar.set_label("JSD (bits, 0 = identical)", color=TEXT, fontsize=8.5)
    ax2.set_title("(B) Changizi Junction JSD Heatmap", fontweight="bold", pad=8)

    ax3 = fig.add_subplot(gs[1, 0])
    style_ax(ax3)
    data_o = [df.loc[df["subpop"] == p, "ortho_index"].values for p in pops]
    bp = ax3.boxplot(data_o, patch_artist=True, showfliers=False, medianprops={"color": "#FFFFFF", "linewidth": 1.4})
    for patch, p in zip(bp["boxes"], pops):
        patch.set_facecolor(PAL.get(p, "#6C757D"))
        patch.set_alpha(0.84)
        patch.set_edgecolor(TEXT)
    ax3.set_xticks(np.arange(1, len(pops) + 1))
    ax3.set_xticklabels(pops, rotation=40, ha="right", fontsize=7.5)
    ax3.set_ylabel("Orthogonality Index (0°/90° ±15° share)")
    ax3.set_title("(C) Grid Alignment — Note Programmatic Site SVGs vs. Human PNGs!", fontweight="bold", pad=8)

    ax4 = fig.add_subplot(gs[1, 1])
    style_ax(ax4)
    data_s = [df.loc[df["subpop"] == p, "sym_max"].values for p in pops]
    bp2 = ax4.boxplot(data_s, patch_artist=True, showfliers=False, medianprops={"color": "#FFFFFF", "linewidth": 1.4})
    for patch, p in zip(bp2["boxes"], pops):
        patch.set_facecolor(PAL.get(p, "#6C757D"))
        patch.set_alpha(0.84)
        patch.set_edgecolor(TEXT)
    ax4.set_xticks(np.arange(1, len(pops) + 1))
    ax4.set_xticklabels(pops, rotation=40, ha="right", fontsize=7.5)
    ax4.set_ylabel("Max Symmetry IoU (H / V / 90° / 180°)")
    ax4.set_title("(D) Structural Symmetry Across Populations", fontweight="bold", pad=8)

    fig.savefig(OUT_F / "fig04_changizi_topology_and_scripts.png", dpi=220, facecolor=BG)
    plt.close(fig)


def fig05_embedding_clustering_and_nearest_matches(summary: dict, df: pd.DataFrame, bm_npz, sp_npz, bm_meta: dict):
    def get_hogs(arr):
        out = []
        for i in range(arr.shape[0]):
            v = hog(gaussian_filter(arr[i].astype(np.float32), sigma=0.8), orientations=8,
                    pixels_per_cell=(16, 16), cells_per_block=(2, 2), feature_vector=True)
            out.append(v / (np.linalg.norm(v) + 1e-12))
        return np.stack(out, axis=0)

    pop_hogs, pop_bms = {}, {}
    for k in ["DMT_drawn", "DMT_site_svgs", "Katakana", "Hebrew", "Math_Ops", "Random_Strokes"]:
        pop_hogs[k] = get_hogs(bm_npz[k])
        pop_bms[k] = bm_npz[k]
    pop_hogs["Speckle_V1"] = get_hogs(sp_npz["Speckle_V1"])
    pop_bms["Speckle_V1"] = sp_npz["Speckle_V1"]

    pca = PCA(n_components=2, random_state=42).fit(np.vstack(list(pop_hogs.values())))

    fig = plt.figure(figsize=(16.2, 11.4), facecolor=BG)
    gs = gridspec.GridSpec(2, 2, figure=fig, height_ratios=[1.0, 1.06], hspace=0.34, wspace=0.22,
                           left=0.06, right=0.96, top=0.90, bottom=0.04)
    fig.suptitle(
        "Rosetta-Stone Structure Test: Shape-Space Embedding, Silhouette Curve (k=2..20) & Nearest Matches",
        color=TEXT, fontsize=13.4, fontweight="bold", y=0.96
    )

    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1)
    for k in ["Random_Strokes", "Speckle_V1", "Katakana", "Hebrew", "Math_Ops"]:
        Z = pca.transform(pop_hogs[k])
        ax1.scatter(Z[:, 0], Z[:, 1], c=PAL[k], s=24, alpha=0.42, label=f"{k} (n={len(Z)})", edgecolors="none")
    Zsvg = pca.transform(pop_hogs["DMT_site_svgs"])
    ax1.scatter(Zsvg[:, 0], Zsvg[:, 1], c=PAL["DMT_site_svgs"], marker="P", s=58, alpha=0.9, label=f"DMT_site_svgs (n={len(Zsvg)})", edgecolors="#FFFFFF", linewidths=0.4, zorder=4)

    Zd = pca.transform(pop_hogs["DMT_drawn"])
    dmt_sub = df[df["population"] == "DMT_drawn"].reset_index(drop=True)
    for sp_name, marker, sz in [
        ("DMT_laser_naive", "o", 68),
        ("DMT_laser_exposed_unk", "^", 66),
        ("DMT_closed_eye", "s", 46),
        ("DMT_other_drawn", "d", 36),
        ("Sober_baseline", "x", 55),
    ]:
        mk = (dmt_sub["subpop"] == sp_name).values
        if mk.sum() > 0:
            kw_edge = {} if marker == "x" else {"edgecolors": "#FFFFFF", "linewidths": 0.45}
            ax1.scatter(Zd[mk, 0], Zd[mk, 1], c=PAL[sp_name], marker=marker, s=sz,
                        label=f"{sp_name} (n={mk.sum()})", zorder=5, **kw_edge)
    ev = pca.explained_variance_ratio_
    ax1.set_xlabel(f"PC1 ({100*ev[0]:.1f}% var)")
    ax1.set_ylabel(f"PC2 ({100*ev[1]:.1f}% var)")
    ax1.set_title("(A) 2D PCA of HOG Perceptual Shape Space", fontweight="bold", pad=8)
    ax1.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=6.4, ncol=2, loc="best")

    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2)
    cl_df = pd.read_csv(OUT_M / "clustering_metrics.csv")
    tb = summary["test_b_clustering_and_alphabet"]
    plot_subs = [
        ("DMT_drawn_all", "#FF4D6D", 2.4, "-"),
        ("DMT_drawn_laser650", "#FF9F1C", 2.0, "--"),
        ("DMT_site_svgs", "#FF006E", 1.8, "-."),
        ("Katakana", "#2EC4B6", 2.0, "-"),
        ("Hebrew", "#F72585", 1.6, "-"),
        ("Math_Ops", "#FFD166", 1.8, "-"),
        ("Speckle_V1", "#EF476F", 1.5, ":"),
        ("Random_Strokes", "#9AA4B2", 1.5, ":"),
    ]
    for sname, col, lw, ls in plot_subs:
        sub = cl_df[cl_df["subset"] == sname].sort_values("k")
        if len(sub) == 0:
            continue
        hop = tb.get(sname, {}).get("hopkins_pca12", float("nan"))
        ax2.plot(sub["k"], sub["sil_ward_hog"], color=col, linewidth=lw, linestyle=ls, marker="o", markersize=3.2,
                 label=f"{sname} (H={hop:.2f})")
    ax2.axvline(6, color="#FFFFFF", linestyle="--", linewidth=1.0, alpha=0.55)
    ax2.text(6.25, ax2.get_ylim()[1] * 0.96, "k=6\n(Goler menu)", color=TEXT, fontsize=7.5, va="top")
    ax2.set_xlabel("Number of Clusters (k)")
    ax2.set_ylabel("Mean Silhouette Score (Ward, HOG)")
    ax2.set_title("(B) Discrete-Alphabet Test: Silhouette Curve & Hopkins (H)", fontweight="bold", pad=8)
    ax2.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=6.9, loc="upper right", ncol=2)

    # (C) 12 real NON-SOBER human-drawn 650nm laser DMT PNGs vs. nearest Katakana, Math_Ops, Speckle-V1
    nn = pd.read_csv(OUT_M / "nearest_matches.csv")
    laser_nn = nn[(nn["source_method"] == "laser_650nm") & (nn["subpop"] != "Sober_baseline")].head(12).reset_index(drop=True)
    dmt_id_to_idx = {m["id"]: i for i, m in enumerate(bm_meta["dmt_drawn_meta"])}
    fig.text(
        0.5, 0.466,
        f"(C) Top-1 Nearest Quantitative Match per Comparator — {len(laser_nn)} Non-Sober Human-Drawn 650 nm Laser DMT PNGs  (c = symmetric Chamfer px, lower = closer)",
        color=TEXT, fontsize=9.8, fontweight="bold", ha="center"
    )

    sub_gs = gridspec.GridSpecFromSubplotSpec(4, 12, subplot_spec=gs[1, :], wspace=0.14, hspace=0.22)
    row_specs = [
        ("DMT Laser\n(Human PNG)", "#2EC4B6", "GnBu"),
        ("Nearest\nKatakana", "#4CC9F0", "PuBu"),
        ("Nearest\nMath_Ops", "#FFD166", "YlOrBr"),
        ("Nearest\nSpeckle-V1", "#EF476F", "Reds"),
    ]
    for ri, (rlbl, col, cmap) in enumerate(row_specs):
        for ci in range(len(laser_nn)):
            row = laser_nn.iloc[ci]
            ax = fig.add_subplot(sub_gs[ri, ci])
            if ri == 0:
                img = pop_bms["DMT_drawn"][dmt_id_to_idx[row["glyph_id"]]]
                pg_s = "N" if row["priming_group"] == "naive" else ("E" if row["priming_group"] == "exposed" else "?")
                lbl = f"{row['glyph_id'][:5]} ({pg_s})"
            elif ri == 1:
                img = pop_bms["Katakana"][int(row["top1_Katakana_idx"])]
                lbl = f"c={row['top1_Katakana_chamfer']:.1f}"
            elif ri == 2:
                img = pop_bms["Math_Ops"][int(row["top1_Math_Ops_idx"])]
                lbl = f"c={row['top1_Math_Ops_chamfer']:.1f}"
            else:
                img = pop_bms["Speckle_V1"][int(row["top1_Speckle_V1_idx"])]
                lbl = f"c={row['top1_Speckle_V1_chamfer']:.1f}"
            ax.imshow(img, cmap=cmap, vmin=0, vmax=1.25, interpolation="nearest")
            ax.set_xticks([]); ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_color(col)
                sp.set_linewidth(0.85)
            ax.set_title(lbl, color=MUTED, fontsize=6.5, pad=1.8)
            if ci == 0:
                ax.set_ylabel(rlbl, color=col, fontsize=7.5, fontweight="bold", labelpad=5)

    fig.savefig(OUT_F / "fig05_embedding_clustering_and_nearest_matches.png", dpi=220, facecolor=BG)
    plt.close(fig)


def main() -> None:
    OUT_F.mkdir(parents=True, exist_ok=True)
    summary = json.loads((OUT_M / "analysis_summary.json").read_text(encoding="utf-8"))
    sym = pd.read_csv(PROC / "symbols_metadata.csv")
    df = pd.read_csv(OUT_M / "glyph_features.csv")
    bm_npz = np.load(PROC / "benchmarks.npz")
    bm_meta = json.loads((PROC / "benchmarks_meta.json").read_text(encoding="utf-8"))
    sp_npz = np.load(PROC / "speckle_glyphs.npz")
    sp_stats = json.loads((PROC / "speckle_sim_stats.json").read_text(encoding="utf-8"))

    print("Rendering fig01..fig05...")
    fig01_corpus_overview_and_bias(summary, sym)
    fig02_dmt_glyph_atlas_stratified(bm_npz, bm_meta)
    fig03_speckle_to_glyph_pipeline(sp_npz, bm_npz, bm_meta, sp_stats)
    fig04_changizi_topology_and_scripts(summary, df)
    fig05_embedding_clustering_and_nearest_matches(summary, df, bm_npz, sp_npz, bm_meta)
    print("All 5 figures saved cleanly to", OUT_F)


if __name__ == "__main__":
    main()
