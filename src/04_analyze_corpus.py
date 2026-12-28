"""Step 5: Quantitative Analysis & Statistical Test Suite (Tests A-E).

Uses strict data-hygiene separation discovered in dmtcode_v4.2.json:
- Primary human-drawn DMT corpus: `DMT_drawn` (n=73 genuine PNG sketches), stratified into
  `DMT_laser_naive`, `DMT_laser_exposed_unk`, `DMT_closed_eye`, `DMT_other_drawn`, `Sober_baseline`.
- Programmatic site templates: `DMT_site_svgs` (n=18 parsed 3x3 orthogonal lattice SVGs) — analyzed SEPARATELY
  so template orthogonality never contaminates human drawings!
- Vector kinematics subset: `DMT_vector_13` (n=13 / 77 registry_glyphs with non-null stroke_data).
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy.ndimage import distance_transform_edt, gaussian_filter, sobel
from scipy.spatial.distance import jensenshannon
from scipy.stats import mannwhitneyu, wasserstein_distance
from sklearn.cluster import AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.neighbors import NearestNeighbors
from skimage.feature import hog
from skimage.morphology import skeletonize

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
OUT_M = ROOT / "outputs" / "metrics"


def cliffs_delta(x: np.ndarray, y: np.ndarray) -> float:
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if len(x) == 0 or len(y) == 0:
        return float("nan")
    diff = x[:, None] - y[None, :]
    return float((np.sum(diff > 0) - np.sum(diff < 0)) / (len(x) * len(y)))


def prune_spurs(skel: np.ndarray, max_iter: int = 2) -> np.ndarray:
    s = skel.copy().astype(np.uint8)
    h, w = s.shape
    for _ in range(max_iter):
        ys, xs = np.where(s > 0)
        to_del = []
        for y, x in zip(ys, xs):
            y0, y1 = max(0, y - 1), min(h, y + 2)
            x0, x1 = max(0, x - 1), min(w, x + 2)
            if int(s[y0:y1, x0:x1].sum()) - 1 == 1:
                nb_ys, nb_xs = np.where(s[y0:y1, x0:x1] > 0)
                for ny_l, nx_l in zip(nb_ys, nb_xs):
                    ny, nx_c = y0 + ny_l, x0 + nx_l
                    if ny == y and nx_c == x:
                        continue
                    ny0, ny1 = max(0, ny - 1), min(h, ny + 2)
                    nx0, nx1 = max(0, nx_c - 1), min(w, nx_c + 2)
                    if int(s[ny0:ny1, nx0:nx1].sum()) - 1 >= 3:
                        to_del.append((y, x))
        if not to_del:
            break
        for y, x in to_del:
            s[y, x] = 0
    return s.astype(bool)


def build_skeleton_graph(skel: np.ndarray) -> nx.Graph:
    ys, xs = np.where(skel)
    G = nx.Graph()
    coords = set(zip(ys.tolist(), xs.tolist()))
    for y, x in coords:
        G.add_node((y, x))
    for y, x in coords:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if (dy != 0 or dx != 0) and (y + dy, x + dx) in coords:
                    G.add_edge((y, x), (y + dy, x + dx))
    return G


def count_l_corners(G: nx.Graph, angle_deg_thresh: float = 55.0) -> int:
    corners = 0
    visited_deg2 = set()
    for node in list(G.nodes()):
        if G.degree(node) != 2 or node in visited_deg2:
            continue
        nbs = list(G.neighbors(node))
        def walk(start, prev, steps=4):
            cur, p = start, prev
            for _ in range(steps - 1):
                if G.degree(cur) != 2:
                    break
                nxt = [x for x in G.neighbors(cur) if x != p]
                if not nxt:
                    break
                p, cur = cur, nxt[0]
            return cur
        a = walk(nbs[0], node, steps=4)
        b = walk(nbs[1], node, steps=4)
        va = np.array([a[0] - node[0], a[1] - node[1]], dtype=np.float64)
        vb = np.array([b[0] - node[0], b[1] - node[1]], dtype=np.float64)
        na, nb = np.linalg.norm(va), np.linalg.norm(vb)
        if na < 2.2 or nb < 2.2:
            continue
        cos_ang = np.clip(np.dot(va, vb) / (na * nb), -1.0, 1.0)
        bend = 180.0 - math.degrees(math.acos(cos_ang))
        if bend >= angle_deg_thresh:
            corners += 1
            visited_deg2.add(node)
            for nb_node in nbs:
                visited_deg2.add(nb_node)
                for nb2 in G.neighbors(nb_node):
                    if G.degree(nb2) == 2:
                        visited_deg2.add(nb2)
    return corners


def extract_glyph_features(bm: np.ndarray) -> dict:
    b = bm.astype(bool)
    skel = prune_spurs(skeletonize(b), max_iter=2)
    if skel.sum() < 3:
        skel = skeletonize(b)

    G = build_skeleton_graph(skel)
    n_comp = max(1, nx.number_connected_components(G)) if G.number_of_nodes() > 0 else 0
    degs = dict(G.degree())
    endpoints = sum(1 for d in degs.values() if d == 1)

    junc_nodes = [n for n, d in degs.items() if d >= 3]
    t_junc = x_junc = 0
    if junc_nodes:
        sub = G.subgraph(junc_nodes)
        for comp in nx.connected_components(sub):
            ext_deg = sum(1 for u in comp for v in G.neighbors(u) if v not in comp)
            if ext_deg == 3:
                t_junc += 1
            elif ext_deg >= 4:
                x_junc += 1

    l_corners = count_l_corners(G, angle_deg_thresh=55.0)
    cycles = nx.cycle_basis(G)
    closed_loops = sum(1 for c in cycles if len(c) >= 10)
    skel_len = float(skel.sum())
    total_junc = l_corners + t_junc + x_junc + closed_loops
    denom = max(1.0, float(total_junc))

    # Orientation & Orthogonality Index
    sm = gaussian_filter(bm.astype(np.float32), sigma=0.9)
    gx = sobel(sm, axis=1)
    gy = sobel(sm, axis=0)
    mag = np.hypot(gx, gy)
    mask_g = mag > (0.12 * mag.max() + 1e-6)
    if mask_g.sum() > 0:
        ang = (np.degrees(np.arctan2(gy[mask_g], gx[mask_g])) + 90.0) % 180.0
        w = mag[mask_g]
        dist_ortho = np.minimum(np.minimum(np.abs(ang - 0.0), np.abs(ang - 180.0)), np.abs(ang - 90.0))
        dist_diag = np.minimum(np.abs(ang - 45.0), np.abs(ang - 135.0))
        ortho_idx = float(w[dist_ortho <= 15.0].sum() / (w.sum() + 1e-12))
        diag_idx = float(w[dist_diag <= 15.0].sum() / (w.sum() + 1e-12))
        hist8, _ = np.histogram(ang, bins=8, range=(0.0, 180.0), weights=w)
        hist8 = hist8 / (hist8.sum() + 1e-12)
        h_p = hist8[hist8 > 0]
        orient_entropy = float(-np.sum(h_p * np.log2(h_p)))
    else:
        ortho_idx = diag_idx = orient_entropy = 0.0

    # Symmetry IoU (with slight tolerance for hand drawings)
    soft = gaussian_filter(bm.astype(np.float32), sigma=1.1) > 0.25
    def iou_sym(a, b):
        return float(np.logical_and(a, b).sum() / max(1, np.logical_or(a, b).sum()))
    sym_h = iou_sym(soft, np.fliplr(soft))
    sym_v = iou_sym(soft, np.flipud(soft))
    sym_r180 = iou_sym(soft, np.rot90(soft, 2))
    sym_r90 = iou_sym(soft, np.rot90(soft, 1))

    hog_vec = hog(
        gaussian_filter(bm.astype(np.float32), sigma=0.8),
        orientations=8,
        pixels_per_cell=(16, 16),
        cells_per_block=(2, 2),
        feature_vector=True,
    )
    dt = distance_transform_edt(~skel) if skel.sum() > 0 else np.full_like(bm, 64.0, dtype=np.float32)

    return {
        "pixel_density": float(bm.mean()),
        "skel_len": skel_len,
        "n_components": int(n_comp),
        "endpoints": int(endpoints),
        "l_corners": int(l_corners),
        "t_junctions": int(t_junc),
        "x_junctions": int(x_junc),
        "closed_loops": int(closed_loops),
        "total_junctions": int(total_junc),
        "junc_density": float(total_junc / max(1.0, skel_len)),
        "p_L": float(l_corners / denom) if total_junc > 0 else 0.0,
        "p_T": float(t_junc / denom) if total_junc > 0 else 0.0,
        "p_X": float(x_junc / denom) if total_junc > 0 else 0.0,
        "p_loop": float(closed_loops / denom) if total_junc > 0 else 0.0,
        "ortho_index": ortho_idx,
        "diag_index": diag_idx,
        "orient_entropy": orient_entropy,
        "sym_h": sym_h,
        "sym_v": sym_v,
        "sym_r180": sym_r180,
        "sym_r90": sym_r90,
        "sym_max": max(sym_h, sym_v, sym_r180, sym_r90),
        "_hog": hog_vec.astype(np.float32),
        "_skel": skel,
        "_dt": dt.astype(np.float32),
    }


def chamfer_matrix(skels_a, dts_a, skels_b, dts_b) -> np.ndarray:
    na, nb = len(skels_a), len(skels_b)
    D = np.zeros((na, nb), dtype=np.float32)
    pts_a = [np.where(s) for s in skels_a]
    pts_b = [np.where(s) for s in skels_b]
    for i in range(na):
        pa = pts_a[i]
        for j in range(nb):
            pb = pts_b[j]
            d_ab = float(dts_b[j][pa].mean()) if len(pa[0]) > 0 else 32.0
            d_ba = float(dts_a[i][pb].mean()) if len(pb[0]) > 0 else 32.0
            D[i, j] = 0.5 * (d_ab + d_ba)
    return D


def hopkins_statistic(X: np.ndarray, m: int | None = None, seed: int = 42, n_reps: int = 30) -> float:
    rng = np.random.default_rng(seed)
    n, d = X.shape
    if n < 10:
        return float("nan")
    if m is None:
        m = max(4, min(20, n // 4))
    mins, maxs = X.min(axis=0), X.max(axis=0)
    nbrs = NearestNeighbors(n_neighbors=2).fit(X)
    vals = []
    for _ in range(n_reps):
        idx = rng.choice(n, size=m, replace=False)
        U = rng.uniform(mins, maxs, size=(m, d))
        w_dist, _ = nbrs.kneighbors(X[idx], n_neighbors=2)
        u_dist, _ = nbrs.kneighbors(U, n_neighbors=1)
        vals.append(u_dist[:, 0].sum() / (u_dist[:, 0].sum() + w_dist[:, 1].sum() + 1e-12))
    return float(np.mean(vals))


def perm_test_diff(a: np.ndarray, b: np.ndarray, seed: int = 42, n_perm: int = 1000) -> dict:
    obs = float(a.mean() - b.mean())
    pooled = np.concatenate([a, b])
    na = len(a)
    rng = np.random.default_rng(seed)
    ge = 0
    for _ in range(n_perm):
        rng.shuffle(pooled)
        if abs(pooled[:na].mean() - pooled[na:].mean()) >= abs(obs):
            ge += 1
    return {
        "mean_a": round(float(a.mean()), 4),
        "mean_b": round(float(b.mean()), 4),
        "diff": round(obs, 4),
        "perm_p": round(float((ge + 1) / (n_perm + 1)), 5),
    }


def upper_tri(M: np.ndarray) -> np.ndarray:
    return M[np.triu_indices(M.shape[0], k=1)]


def main() -> None:
    OUT_M.mkdir(parents=True, exist_ok=True)

    dmt_json = json.loads((RAW / "dmtcode_v4.2.json").read_text(encoding="utf-8"))
    bm_npz = np.load(PROC / "benchmarks.npz")
    bm_meta = json.loads((PROC / "benchmarks_meta.json").read_text(encoding="utf-8"))
    sp_npz = np.load(PROC / "speckle_glyphs.npz")
    sp_stats = json.loads((PROC / "speckle_sim_stats.json").read_text(encoding="utf-8"))

    trials_df = pd.read_csv(PROC / "trials_parsed.csv")
    bib_df = pd.read_csv(PROC / "bibliography_parsed.csv")
    sym_df = pd.read_csv(PROC / "symbols_metadata.csv")
    rg_df = pd.read_csv(PROC / "registry_glyphs_metadata.csv")

    records, hog_list, skel_list, dt_list = [], [], [], []

    def add_pop(pop_name: str, arr: np.ndarray, extra_list: list[dict] | None = None):
        for i in range(arr.shape[0]):
            ft = extract_glyph_features(arr[i])
            hog_list.append(ft.pop("_hog"))
            skel_list.append(ft.pop("_skel"))
            dt_list.append(ft.pop("_dt"))
            row = {"population": pop_name, "pop_idx": i}
            if extra_list is not None:
                row.update(extra_list[i])
            row.update(ft)
            records.append(row)

    # 1. Primary genuine human-drawn community PNGs (n=73)
    drawn_extras = []
    for m in bm_meta["dmt_drawn_meta"]:
        src = m["source_method"]
        pg = m["priming_group"]
        if m["is_sober_baseline"]:
            subpop = "Sober_baseline"
        elif src == "laser_650nm" and pg == "naive":
            subpop = "DMT_laser_naive"
        elif src == "laser_650nm":
            subpop = "DMT_laser_exposed_unk"
        elif src == "closed_eye":
            subpop = "DMT_closed_eye"
        else:
            subpop = "DMT_other_drawn"
        drawn_extras.append({
            "glyph_id": m["id"],
            "subpop": subpop,
            "source_method": src,
            "priming_group": pg,
            "is_sober_baseline": bool(m["is_sober_baseline"]),
            "recognized_count": int(m["recognized_count"]),
            "not_a_match_count": int(m["not_a_match_count"]),
            "upvote_count": int(m["upvote_count"]),
        })
    add_pop("DMT_drawn", bm_npz["DMT_drawn"], drawn_extras)

    # 2. Programmatic site SVGs (n=18) — STRICTLY SEPARATE!
    svg_extras = [{"glyph_id": m["id"], "subpop": "DMT_site_svgs", "source_method": m["source_method"],
                   "priming_group": m["priming_group"], "is_sober_baseline": bool(m["is_sober_baseline"])}
                  for m in bm_meta["dmt_site_svg_meta"]]
    add_pop("DMT_site_svgs", bm_npz["DMT_site_svgs"], svg_extras)

    # 3. Vector kinematics subset (n=13)
    vec_extras = [{"glyph_id": m["id"], "subpop": "DMT_vector_13", "source_method": m["source"],
                   "is_sober_baseline": bool(m["is_sober_baseline"]), "num_strokes": int(m["num_strokes"]),
                   "duration_ms": float(m["duration_ms"])}
                  for m in bm_meta["dmt_vector_13_meta"]]
    add_pop("DMT_vector_13", bm_npz["DMT_vector_13"], vec_extras)

    # 4. External reference populations
    for key in ["Katakana", "Hebrew", "Latin", "Greek", "Math_Ops", "Random_Strokes"]:
        if key in bm_npz.files and bm_npz[key].shape[0] > 0:
            add_pop(key, bm_npz[key])
    add_pop("Speckle_V1", sp_npz["Speckle_V1"])

    df = pd.DataFrame(records)
    df["subpop"] = df["subpop"].fillna(df["population"])
    df.to_csv(OUT_M / "glyph_features.csv", index=False)
    print(f"Extracted features for {len(df)} total glyphs:")
    print(df["subpop"].value_counts().to_string())

    HOG = np.stack(hog_list, axis=0)
    HOG_norm = HOG / (np.linalg.norm(HOG, axis=1, keepdims=True) + 1e-12)
    SIM_COS = HOG_norm @ HOG_norm.T

    drawn_idx = np.where(df["population"].values == "DMT_drawn")[0]
    svg_idx = np.where(df["population"].values == "DMT_site_svgs")[0]
    vec_idx = np.where(df["population"].values == "DMT_vector_13")[0]

    drawn_skels = [skel_list[i] for i in drawn_idx]
    drawn_dts = [dt_list[i] for i in drawn_idx]
    D_drawn_drawn = chamfer_matrix(drawn_skels, drawn_dts, drawn_skels, drawn_dts)
    D_drawn_svg = chamfer_matrix(drawn_skels, drawn_dts, [skel_list[i] for i in svg_idx], [dt_list[i] for i in svg_idx])

    # ---- TEST A: Priming, Source & Site-Template Confound Audit ----
    print("\n[TEST A] Priming, Source & Site-SVG Template Audit...")
    dmt_df = df.iloc[drawn_idx].copy().reset_index(drop=True)
    svg_df = df.iloc[svg_idx].copy().reset_index(drop=True)

    feat_cols = ["total_junctions", "junc_density", "p_L", "p_T", "p_X", "p_loop", "ortho_index", "sym_max", "orient_entropy", "endpoints", "n_components"]

    def compare_df(df_a, df_b, idx_a, idx_b, label_a, label_b, use_chamfer=None):
        res = {"n_a": int(len(df_a)), "n_b": int(len(df_b)), "label_a": label_a, "label_b": label_b, "metrics": {}}
        if len(df_a) < 3 or len(df_b) < 3:
            res["note"] = "insufficient_sample_size"
            return res
        for col in feat_cols:
            xa = df_a[col].dropna().values
            xb = df_b[col].dropna().values
            u, p = mannwhitneyu(xa, xb, alternative="two-sided")
            res["metrics"][col] = {
                "mean_a": round(float(xa.mean()), 4),
                "mean_b": round(float(xb.mean()), 4),
                "mannwhitney_u": round(float(u), 2),
                "p_value": round(float(p), 5),
                "cliffs_delta": round(cliffs_delta(xa, xb), 4),
            }
        cos_aa = upper_tri(SIM_COS[np.ix_(idx_a, idx_a)])
        cos_bb = upper_tri(SIM_COS[np.ix_(idx_b, idx_b)])
        res["intra_group_hog_cosine"] = perm_test_diff(cos_aa, cos_bb, seed=11)
        if use_chamfer is not None:
            ia_loc, ib_loc = use_chamfer
            res["intra_group_chamfer"] = perm_test_diff(
                upper_tri(D_drawn_drawn[np.ix_(ia_loc, ia_loc)]),
                upper_tri(D_drawn_drawn[np.ix_(ib_loc, ib_loc)]),
                seed=12,
            )
        return res

    m_naive = (dmt_df["priming_group"] == "naive") & (~dmt_df["is_sober_baseline"])
    m_exp = (dmt_df["priming_group"] == "exposed") & (~dmt_df["is_sober_baseline"])
    m_laser = (dmt_df["source_method"] == "laser_650nm") & (~dmt_df["is_sober_baseline"])
    m_ce = (dmt_df["source_method"] == "closed_eye") & (~dmt_df["is_sober_baseline"])
    m_sober = dmt_df["is_sober_baseline"].astype(bool)

    all_tags = []
    for tstr in sym_df["tags"].dropna():
        for t in str(tstr).split(";"):
            tt = t.strip().lower()
            if tt:
                all_tags.append(tt)

    test_a = {
        "data_hygiene_catch": {
            "registry_glyphs_total": int(len(rg_df)),
            "registry_glyphs_with_stroke_data": int(rg_df["usable_vector"].sum()),
            "registry_glyphs_null_stroke_data": int((~rg_df["usable_vector"]).sum()),
            "community_symbols_total": int(len(sym_df)),
            "community_symbols_human_pngs": int(len(dmt_df)),
            "community_symbols_site_3x3_svgs_parsed": int(len(svg_df)),
            "community_symbols_site_decorative_svgs_skipped": 3,
            "note": "Site SVGs are programmatically snapped to a 3x3 orthogonal grid (136/256/376) and MUST be separated from human drawings to avoid artificial orthogonality inflation.",
        },
        "subpop_counts_drawn": dmt_df["subpop"].value_counts().to_dict(),
        "priming_counts_drawn": dmt_df["priming_group"].value_counts().to_dict(),
        "naive_vs_exposed_drawn": compare_df(
            dmt_df[m_naive], dmt_df[m_exp],
            drawn_idx[m_naive.values], drawn_idx[m_exp.values],
            "naive_drawn", "exposed_drawn",
            (np.where(m_naive.values)[0], np.where(m_exp.values)[0]),
        ),
        "laser650_vs_closed_eye_drawn": compare_df(
            dmt_df[m_laser], dmt_df[m_ce],
            drawn_idx[m_laser.values], drawn_idx[m_ce.values],
            "laser_650nm", "closed_eye",
            (np.where(m_laser.values)[0], np.where(m_ce.values)[0]),
        ),
        "laser650_vs_sober_drawn": compare_df(
            dmt_df[m_laser], dmt_df[m_sober],
            drawn_idx[m_laser.values], drawn_idx[m_sober.values],
            "laser_650nm", "sober_baseline",
            (np.where(m_laser.values)[0], np.where(m_sober.values)[0]),
        ),
        "human_drawn_vs_site_svgs_confound": compare_df(
            dmt_df, svg_df, drawn_idx, svg_idx, "DMT_drawn_human", "DMT_site_svgs_template"
        ),
        "community_symbols_audit": {
            "n_symbols": int(len(sym_df)),
            "is_null_report_true": int(sym_df["is_null_report"].sum()),
            "is_sober_baseline_true": int(sym_df["is_sober_baseline"].sum()),
            "prior_exposure_counts": sym_df["prior_exposure"].fillna("missing").value_counts().to_dict(),
            "catalog_exposure_counts": sym_df["catalog_exposure_before_submission"].fillna("missing").value_counts().to_dict(),
            "source_method_counts": sym_df["source_method"].fillna("missing").value_counts().to_dict(),
            "wavelength_counts": sym_df["wavelength"].fillna("missing").value_counts().to_dict(),
            "recognized_count_sum": int(sym_df["recognized_count"].sum()),
            "recognized_count_nonzero": int((sym_df["recognized_count"] > 0).sum()),
            "recognized_count_max": int(sym_df["recognized_count"].max()),
            "not_a_match_sum": int(sym_df["not_a_match_count"].sum()),
            "upvote_sum": int(sym_df["upvote_count"].sum()),
            "top_15_tags": dict(Counter(all_tags).most_common(15)),
        },
    }

    # ---- TEST B: Alphabet / Clustering Convergence ----
    print("[TEST B] Alphabet / Clustering Convergence...")
    cluster_rows = []
    def eval_clustering(name: str, g_idx: np.ndarray, precomp_dist: np.ndarray | None = None):
        X = HOG_norm[g_idx]
        if len(g_idx) < 12:
            return {"name": name, "n": int(len(g_idx)), "note": "too_small"}
        pca_dim = min(12, X.shape[0] - 2, X.shape[1])
        Xp = PCA(n_components=pca_dim, random_state=42).fit_transform(X)
        hop = hopkins_statistic(Xp, seed=42, n_reps=30)
        if precomp_dist is None:
            precomp_dist = np.clip(1.0 - (X @ X.T), 0.0, 2.0)
            np.fill_diagonal(precomp_dist, 0.0)
        best_k, best_sil, sil_k6 = None, -1.0, None
        for k in range(2, min(21, len(g_idx) - 2)):
            cl_avg = AgglomerativeClustering(n_clusters=k, metric="precomputed", linkage="average").fit_predict(precomp_dist)
            cl_ward = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)
            s_avg = float(silhouette_score(precomp_dist, cl_avg, metric="precomputed"))
            s_ward = float(silhouette_score(X, cl_ward, metric="euclidean"))
            cluster_rows.append({"subset": name, "k": k, "sil_average_precomp": round(s_avg, 4), "sil_ward_hog": round(s_ward, 4)})
            if s_ward > best_sil:
                best_sil, best_k = s_ward, k
            if k == 6:
                sil_k6 = round(s_ward, 4)
        return {
            "name": name,
            "n": int(len(g_idx)),
            "hopkins_pca12": round(hop, 4),
            "best_k_ward": int(best_k) if best_k else None,
            "best_silhouette_ward": round(best_sil, 4),
            "silhouette_at_k6_ward": sil_k6,
            "mean_pairwise_cosine": round(float(upper_tri(X @ X.T).mean()), 4),
        }

    test_b = {
        "DMT_drawn_all": eval_clustering("DMT_drawn_all", drawn_idx, D_drawn_drawn),
        "DMT_drawn_laser650": eval_clustering("DMT_drawn_laser650", drawn_idx[m_laser.values]),
        "DMT_drawn_naive": eval_clustering("DMT_drawn_naive", drawn_idx[m_naive.values]),
        "DMT_site_svgs": eval_clustering("DMT_site_svgs", svg_idx),
        "Katakana": eval_clustering("Katakana", np.where(df["population"].values == "Katakana")[0]),
        "Hebrew": eval_clustering("Hebrew", np.where(df["population"].values == "Hebrew")[0]),
        "Math_Ops": eval_clustering("Math_Ops", np.where(df["population"].values == "Math_Ops")[0]),
        "Speckle_V1": eval_clustering("Speckle_V1", np.where(df["population"].values == "Speckle_V1")[0]),
        "Random_Strokes": eval_clustering("Random_Strokes", np.where(df["population"].values == "Random_Strokes")[0]),
    }
    pd.DataFrame(cluster_rows).to_csv(OUT_M / "clustering_metrics.csv", index=False)

    # ---- TEST C: Cross-Population Topology, Geometry & Nearest-Neighbor Matching ----
    print("[TEST C] Cross-Population Distance Matrix & Nearest Matches...")
    pop_order = [
        "DMT_laser_naive", "DMT_laser_exposed_unk", "DMT_closed_eye", "DMT_other_drawn",
        "Sober_baseline", "DMT_site_svgs", "DMT_vector_13",
        "Katakana", "Hebrew", "Latin", "Greek", "Math_Ops", "Speckle_V1", "Random_Strokes"
    ]
    present_pops = [p for p in pop_order if (df["subpop"] == p).sum() >= 3]

    topo_summary = {}
    changizi_vecs = {}
    for p in present_pops:
        sub = df[df["subpop"] == p]
        cv = np.clip([sub["p_L"].mean(), sub["p_T"].mean(), sub["p_X"].mean(), sub["p_loop"].mean()], 1e-6, None)
        cv = cv / cv.sum()
        changizi_vecs[p] = cv
        topo_summary[p] = {
            "n": int(len(sub)),
            "endpoints_mean": round(float(sub["endpoints"].mean()), 3),
            "l_corners_mean": round(float(sub["l_corners"].mean()), 3),
            "t_junctions_mean": round(float(sub["t_junctions"].mean()), 3),
            "x_junctions_mean": round(float(sub["x_junctions"].mean()), 3),
            "closed_loops_mean": round(float(sub["closed_loops"].mean()), 3),
            "junc_density_mean": round(float(sub["junc_density"].mean()), 4),
            "p_L": round(float(cv[0]), 4),
            "p_T": round(float(cv[1]), 4),
            "p_X": round(float(cv[2]), 4),
            "p_loop": round(float(cv[3]), 4),
            "ortho_index_mean": round(float(sub["ortho_index"].mean()), 4),
            "diag_index_mean": round(float(sub["diag_index"].mean()), 4),
            "orient_entropy_mean": round(float(sub["orient_entropy"].mean()), 4),
            "sym_h_mean": round(float(sub["sym_h"].mean()), 4),
            "sym_v_mean": round(float(sub["sym_v"].mean()), 4),
            "sym_r180_mean": round(float(sub["sym_r180"].mean()), 4),
            "sym_max_mean": round(float(sub["sym_max"].mean()), 4),
            "pixel_density_mean": round(float(sub["pixel_density"].mean()), 4),
        }

    jsd_mat = pd.DataFrame(index=present_pops, columns=present_pops, dtype=float)
    for p1 in present_pops:
        for p2 in present_pops:
            jsd_mat.loc[p1, p2] = round(float(jensenshannon(changizi_vecs[p1], changizi_vecs[p2], base=2.0)), 4)
    jsd_mat.to_csv(OUT_M / "cross_population_distances.csv")

    dmt_laser_sub = dmt_df[m_laser]
    cv_all_drawn = np.clip([dmt_df["p_L"].mean(), dmt_df["p_T"].mean(), dmt_df["p_X"].mean(), dmt_df["p_loop"].mean()], 1e-6, None)
    cv_all_drawn /= cv_all_drawn.sum()
    cv_laser_drawn = np.clip([dmt_laser_sub["p_L"].mean(), dmt_laser_sub["p_T"].mean(), dmt_laser_sub["p_X"].mean(), dmt_laser_sub["p_loop"].mean()], 1e-6, None)
    cv_laser_drawn /= cv_laser_drawn.sum()

    dist_vs_laser = {}
    for p in ["DMT_site_svgs", "Katakana", "Hebrew", "Latin", "Greek", "Math_Ops", "Speckle_V1", "Random_Strokes"]:
        if p not in changizi_vecs:
            continue
        sub = df[df["subpop"] == p]
        dist_vs_laser[p] = {
            "jsd_changizi_vs_dmt_drawn_all": round(float(jensenshannon(cv_all_drawn, changizi_vecs[p], base=2.0)), 4),
            "jsd_changizi_vs_dmt_laser": round(float(jensenshannon(cv_laser_drawn, changizi_vecs[p], base=2.0)), 4),
            "wass_ortho_vs_dmt_laser": round(float(wasserstein_distance(dmt_laser_sub["ortho_index"], sub["ortho_index"])), 4),
            "wass_sym_max_vs_dmt_laser": round(float(wasserstein_distance(dmt_laser_sub["sym_max"], sub["sym_max"])), 4),
            "wass_junc_density_vs_dmt_laser": round(float(wasserstein_distance(dmt_laser_sub["junc_density"], sub["junc_density"])), 4),
        }

    # Nearest-neighbor matching for every DMT_drawn glyph against external reference populations ONLY
    ext_pops = ["Katakana", "Hebrew", "Latin", "Greek", "Math_Ops", "Speckle_V1", "Random_Strokes"]
    ref_indices = np.where(df["population"].isin(ext_pops))[0]
    ref_pop_labels = df.iloc[ref_indices]["population"].values
    ref_pop_local = df.iloc[ref_indices]["pop_idx"].values
    D_cham = chamfer_matrix(drawn_skels, drawn_dts, [skel_list[i] for i in ref_indices], [dt_list[i] for i in ref_indices])
    D_hog = 1.0 - (HOG_norm[drawn_idx] @ HOG_norm[ref_indices].T)
    D_blend = 0.5 * ((D_cham - D_cham.mean()) / (D_cham.std() + 1e-8)) + 0.5 * ((D_hog - D_hog.mean()) / (D_hog.std() + 1e-8))

    nn_rows = []
    nn_all = Counter()
    nn_laser = Counter()
    mean_top1_cham = {rp: [] for rp in ext_pops}
    mean_top1_hog = {rp: [] for rp in ext_pops}

    for i_loc in range(len(drawn_idx)):
        r = {
            "glyph_id": dmt_df.loc[i_loc, "glyph_id"],
            "subpop": dmt_df.loc[i_loc, "subpop"],
            "source_method": dmt_df.loc[i_loc, "source_method"],
            "priming_group": dmt_df.loc[i_loc, "priming_group"],
        }
        bj = int(np.argmin(D_blend[i_loc]))
        r["nn_overall_pop"] = str(ref_pop_labels[bj])
        r["nn_overall_idx"] = int(ref_pop_local[bj])
        r["nn_overall_chamfer"] = round(float(D_cham[i_loc, bj]), 3)
        r["nn_overall_hog_cos"] = round(float(1.0 - D_hog[i_loc, bj]), 4)
        nn_all[str(ref_pop_labels[bj])] += 1
        if m_laser.iloc[i_loc]:
            nn_laser[str(ref_pop_labels[bj])] += 1

        for rp in ext_pops:
            rmask = np.where(ref_pop_labels == rp)[0]
            j = rmask[int(np.argmin(D_blend[i_loc, rmask]))]
            r[f"top1_{rp}_idx"] = int(ref_pop_local[j])
            r[f"top1_{rp}_chamfer"] = round(float(D_cham[i_loc, j]), 3)
            r[f"top1_{rp}_hog_cos"] = round(float(1.0 - D_hog[i_loc, j]), 4)
            mean_top1_cham[rp].append(float(D_cham[i_loc, j]))
            mean_top1_hog[rp].append(float(1.0 - D_hog[i_loc, j]))
        nn_rows.append(r)

    pd.DataFrame(nn_rows).to_csv(OUT_M / "nearest_matches.csv", index=False)

    # Size-matched fair check: draw 24 random chars per ref pop (200 trials) -> mean top-1 Chamfer
    rng = np.random.default_rng(42)
    eq_top1_cham = {}
    for rp in ext_pops:
        rmask = np.where(ref_pop_labels == rp)[0]
        means = []
        for _ in range(200):
            pick = rng.choice(rmask, size=24, replace=False)
            means.append(D_cham[:, pick].min(axis=1).mean())
        eq_top1_cham[rp] = round(float(np.mean(means)), 3)

    test_c = {
        "populations_analyzed": present_pops,
        "topology_summary": topo_summary,
        "distances_vs_dmt_laser": dist_vs_laser,
        "reference_pool_sizes": {rp: int((ref_pop_labels == rp).sum()) for rp in ext_pops},
        "nn_overall_winner_share_all_drawn": dict(nn_all),
        "nn_overall_winner_share_laser_only": dict(nn_laser),
        "mean_top1_chamfer_by_ref_all_drawn": {rp: round(float(np.mean(v)), 3) for rp, v in mean_top1_cham.items()},
        "mean_top1_hog_cos_by_ref_all_drawn": {rp: round(float(np.mean(v)), 4) for rp, v in mean_top1_hog.items()},
        "size_matched_n24_mean_top1_chamfer": eq_top1_cham,
        "speckle_sim_stats": sp_stats,
    }

    # ---- TEST D: Information-Theoretic, Rosetta-Stone Sequence & Stroke-Kinematics Audit ----
    print("[TEST D] Rosetta-Stone Sequence, Entropy & Stroke-Kinematics Audit...")
    rg_keys = sorted({k for g in dmt_json.get("registry_glyphs", []) for k in g.keys()})
    sym_keys = sorted({k for s in dmt_json.get("symbols", []) for k in s.keys()})
    seq_kw = ("sequence", "order", "position", "coord", "grid_x", "grid_y", "neighbor", "ngram", "bigram", "sentence", "string")
    rg_seq = [k for k in rg_keys if any(w in k.lower() for w in seq_kw)]
    sym_seq = [k for k in sym_keys if any(w in k.lower() for w in seq_kw)]

    cl6 = AgglomerativeClustering(n_clusters=6, linkage="ward").fit_predict(HOG_norm[drawn_idx])
    cl10 = AgglomerativeClustering(n_clusters=10, linkage="ward").fit_predict(HOG_norm[drawn_idx])
    def shannon_h(counts):
        c = np.array(list(counts.values()), dtype=np.float64)
        p = c / c.sum()
        p = p[p > 0]
        return float(-np.sum(p * np.log2(p)))

    vec_meta_df = pd.DataFrame(bm_meta["dmt_vector_13_meta"])
    test_d = {
        "registry_glyphs_sequence_or_coord_fields": rg_seq,
        "symbols_sequence_or_coord_fields": sym_seq,
        "has_multi_symbol_ordered_sequences": bool(rg_seq or sym_seq),
        "has_multi_observer_co_registered_coordinates": False,
        "ward_k6_cluster_counts_drawn": dict(sorted(Counter(cl6.tolist()).items())),
        "ward_k6_shannon_entropy_bits": round(shannon_h(Counter(cl6.tolist())), 4),
        "ward_k6_normalized_entropy": round(shannon_h(Counter(cl6.tolist())) / math.log2(6), 4),
        "ward_k10_cluster_counts_drawn": dict(sorted(Counter(cl10.tolist()).items())),
        "ward_k10_shannon_entropy_bits": round(shannon_h(Counter(cl10.tolist())), 4),
        "ward_k10_normalized_entropy": round(shannon_h(Counter(cl10.tolist())) / math.log2(10), 4),
        "vector_13_stroke_kinematics": {
            "n": int(len(vec_meta_df)),
            "num_strokes_mean": round(float(vec_meta_df["num_strokes"].mean()), 2),
            "num_strokes_median": round(float(vec_meta_df["num_strokes"].median()), 2),
            "num_strokes_min": int(vec_meta_df["num_strokes"].min()),
            "num_strokes_max": int(vec_meta_df["num_strokes"].max()),
            "duration_ms_median": round(float(vec_meta_df["duration_ms"].median()), 1),
            "duration_ms_mean": round(float(vec_meta_df["duration_ms"].mean()), 1),
        },
        "bigram_entropy_computable": False,
        "zipf_syntax_test_feasible": False,
        "reason": "Open dataset contains isolated single-glyph post-trip sketches only; zero ordered multi-symbol strings, zero spatial coordinate maps, and zero blinded multi-observer co-registrations.",
    }

    # ---- TEST E: Pharmacology, Wavelength & Pre-2020 Timeline ----
    print("[TEST E] Pharmacology, Wavelength & Pre-2020 Timeline Audit...")
    comp_map = ["N,N-DMT", "5-MeO-DMT", "psilocybin", "LSD", "ketamine", "ayahuasca", "mescaline", "salvia", "sober"]
    trial_comp_stats = {}
    for c in comp_map:
        mk = trials_df["compounds"].fillna("").str.lower().str.contains(re.escape(c.lower()), regex=True)
        if mk.sum() > 0:
            sub = trials_df[mk]
            trial_comp_stats[c] = {"n": int(len(sub)), "outcomes": sub["outcome_signal"].value_counts().to_dict()}
    wl_stats = {str(wl): {"n": int(len(sub)), "outcomes": sub["outcome_signal"].value_counts().to_dict()}
                for wl, sub in trials_df.groupby(trials_df["wavelength_flag"].fillna("unspecified"))}

    kw_cols = [c for c in bib_df.columns if c.startswith("kw_")]
    bib_era = {}
    for era in ("pre_2020", "post_2020", "unknown"):
        sub = bib_df[bib_df["era"] == era]
        bib_era[era] = {
            "n": int(len(sub)),
            "full_text_count": int(sub["has_full_text"].sum()),
            "keyword_hits": {c.replace("kw_", ""): int(sub[c].sum()) for c in kw_cols},
        }
    test_e = {
        "n_trials_total": int(len(trials_df)),
        "trial_outcomes_overall": trials_df["outcome_signal"].value_counts().to_dict(),
        "trials_by_compound": trial_comp_stats,
        "trials_by_wavelength": wl_stats,
        "trials_by_authority": trials_df["authority_type"].fillna("missing").value_counts().to_dict(),
        "n_bibliography_total": int(len(bib_df)),
        "bibliography_by_era": bib_era,
        "year_range_bibliography": [
            int(bib_df["year"].dropna().min()) if bib_df["year"].notna().any() else None,
            int(bib_df["year"].dropna().max()) if bib_df["year"].notna().any() else None,
        ],
    }

    summary = {
        "dataset_version": dmt_json.get("version"),
        "dataset_date_modified": dmt_json.get("dateModified"),
        "total_glyphs_analyzed": int(len(df)),
        "test_a_priming_and_bias": test_a,
        "test_b_clustering_and_alphabet": test_b,
        "test_c_topology_and_matching": test_c,
        "test_d_rosetta_stone_information_theory": test_d,
        "test_e_pharmacology_and_timeline": test_e,
    }
    (OUT_M / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== KEY RESULTS SUMMARY ===")
    print("Drawn subpops:", test_a["subpop_counts_drawn"])
    print("Site SVGs ortho vs Human Drawn ortho:",
          test_a["human_drawn_vs_site_svgs_confound"]["metrics"]["ortho_index"])
    print("Naive vs Exposed (intra-group HOG cos):", test_a["naive_vs_exposed_drawn"].get("intra_group_hog_cosine"))
    print("Naive vs Exposed (intra-group Chamfer):", test_a["naive_vs_exposed_drawn"].get("intra_group_chamfer"))
    print("Test B (Hopkins / best Sil / k=6 Sil):")
    for k, v in test_b.items():
        if "hopkins_pca12" in v:
            print(f"  {k:20s}: n={v['n']:3d} | H={v['hopkins_pca12']:.3f} | best_k={v['best_k_ward']:2d} (sil={v['best_silhouette_ward']:.3f}) | sil@k6={v['silhouette_at_k6_ward']:.3f}")
    print("Test C (size-matched n=24 top-1 Chamfer vs DMT_drawn):", test_c["size_matched_n24_mean_top1_chamfer"])
    print("Test C (NN overall winner, laser only):", test_c["nn_overall_winner_share_laser_only"])
    print("Test C (JSD Changizi vs DMT_laser):", {k: v["jsd_changizi_vs_dmt_laser"] for k, v in dist_vs_laser.items()})
    print("Test E (bib by era):", {k: v["n"] for k, v in bib_era.items()})


if __name__ == "__main__":
    main()
