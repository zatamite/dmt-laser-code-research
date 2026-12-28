"""Step 7 (Item 1): Forensically Clean 36-Session Neural Audit on Phase 1B CLIP ViT-L/14 & DINOv2-Large Embeddings.

Re-checks Track A's headline Phase 1B results AFTER applying Track B's forensic hygiene catch:
- Removes the 21-drawing single-submitter burst (2026-10-18, 16:51-18:01 UTC) decomposing one waking-note sheet
- Removes 6 sober baselines (including whiteboard laser cross & '1488 mm' troll)
- Removes sleep/hypnopompic, non-DMT psychedelics, and desktop Earth-image notes
- Recovers legacy priming_* tags from entries where prior_exposure was null
- Tests BOTH raw (n=73), strict clean active-DMT (burst removed), AND sensitivity (+1 representative burst glyph)
- Runs 10,000-iteration permutation priming tests AND 2,000-draw Random_Strokes twin-null tests in CLIP & DINOv2 space!
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT_M = ROOT / "outputs" / "metrics"


def upper_tri(M: np.ndarray) -> np.ndarray:
    return M[np.triu_indices(M.shape[0], k=1)]


def cliffs_delta(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) == 0 or len(y) == 0:
        return float("nan")
    diff = x[:, None] - y[None, :]
    return float((np.sum(diff > 0) - np.sum(diff < 0)) / (len(x) * len(y)))


def perm_cos_test(E: np.ndarray, m_a: np.ndarray, m_b: np.ndarray, n_perm: int = 10000, seed: int = 42) -> dict:
    na, nb = int(m_a.sum()), int(m_b.sum())
    if na < 3 or nb < 3:
        return {"n_a": na, "n_b": nb, "note": "insufficient_sample_size"}
    a = upper_tri(E[m_a] @ E[m_a].T)
    b = upper_tri(E[m_b] @ E[m_b].T)
    obs = float(a.mean() - b.mean())
    pool = np.concatenate([a, b])
    rng = np.random.default_rng(seed)
    ge = 0
    for _ in range(n_perm):
        rng.shuffle(pool)
        if abs(pool[:len(a)].mean() - pool[len(a):].mean()) >= abs(obs):
            ge += 1
    return {
        "n_glyphs_a": na,
        "n_glyphs_b": nb,
        "n_pairs_a": int(len(a)),
        "n_pairs_b": int(len(b)),
        "mean_cos_a": round(float(a.mean()), 4),
        "mean_cos_b": round(float(b.mean()), 4),
        "diff_a_minus_b": round(obs, 4),
        "cliffs_delta": round(cliffs_delta(a, b), 4),
        "perm_p_10k": round((ge + 1) / (n_perm + 1), 6),
    }


def twin_top10_vs_random_null(E_sub: np.ndarray, E_rand: np.ndarray, n_draws: int = 2000, seed: int = 77) -> dict:
    n = E_sub.shape[0]
    if n < 6:
        return {"n": n, "note": "too_small"}
    k_top = min(10, n * (n - 1) // 2)
    s_obs = np.sort(upper_tri(E_sub @ E_sub.T))[::-1][:k_top]
    obs_top10 = float(s_obs.mean())
    obs_top1 = float(s_obs[0])

    rng = np.random.default_rng(seed)
    null_top10 = np.empty(n_draws, dtype=np.float64)
    null_top1 = np.empty(n_draws, dtype=np.float64)
    for d in range(n_draws):
        pick = rng.choice(E_rand.shape[0], size=n, replace=False)
        sr = np.sort(upper_tri(E_rand[pick] @ E_rand[pick].T))[::-1][:k_top]
        null_top10[d] = sr.mean()
        null_top1[d] = sr[0]
    p10 = float((np.sum(null_top10 >= obs_top10) + 1) / (n_draws + 1))
    p1 = float((np.sum(null_top1 >= obs_top1) + 1) / (n_draws + 1))
    return {
        "n_glyphs": int(n),
        "k_top": int(k_top),
        "obs_top10_mean_cos": round(obs_top10, 4),
        "null_top10_mean_cos": round(float(null_top10.mean()), 4),
        "null_top10_p95": round(float(np.percentile(null_top10, 95.0)), 4),
        "p_top10_gt_random": round(p10, 5),
        "obs_top1_cos": round(obs_top1, 4),
        "null_top1_mean_cos": round(float(null_top1.mean()), 4),
        "p_top1_gt_random": round(p1, 5),
    }


def main() -> None:
    meta = json.loads((PROC / "benchmarks_meta.json").read_text(encoding="utf-8"))
    sym = pd.read_csv(PROC / "symbols_metadata.csv").set_index("id")
    embs = np.load(PROC / "phase1b_neural_embs.npz")

    dmt_meta = meta["dmt_drawn_meta"]
    n_tot = len(dmt_meta)

    flags_list = []
    priming_raw = []
    priming_recovered = []
    sources = []

    for i, m in enumerate(dmt_meta):
        sid = m["id"]
        sr = sym.loc[sid]
        ca = str(sr["created_at"])
        tags = str(sr["tags"] if pd.notna(sr["tags"]) else "").lower()
        desc = str(sr["description"] if pd.notna(sr["description"]) else "").lower()
        om = str(sr["other_method_text"] if pd.notna(sr["other_method_text"]) else "").lower()
        wl = str(sr["wavelength"] if pd.notna(sr["wavelength"]) else "").lower()
        text_all = f"{desc} {om} {tags}"

        fl = []
        if m["is_sober_baseline"]:
            fl.append("sober")
        if ca.startswith("2026-10-18"):
            fl.append("burst_1018")
        if "1488" in wl or "1488" in text_all:
            fl.append("troll_1488")
        if any(k in f"{om} {tags}" for k in ["sleep", "hypnopompic", "hypnagogic"]):
            fl.append("sleep")
        if any(k in f"{om} {tags} {m['source_method']}" for k in ["psilocybin", "shroom", "mushroom", "other_psychedelic"]):
            fl.append("non_dmt")
        if any(k in f"{desc} {om}" for k in ["erdoberfläche", "without dmt you see only the picture from earth"]):
            fl.append("earth_img")
        flags_list.append(fl)

        pg = m["priming_group"]
        priming_raw.append(pg)
        if pg == "unknown":
            if "priming_none" in tags:
                priming_recovered.append("naive")
            elif any(k in tags for k in ["priming_laser_exposed", "priming_matrix_only", "priming_registry"]):
                priming_recovered.append("exposed")
            else:
                priming_recovered.append("unknown")
        else:
            priming_recovered.append(pg)
        sources.append(m["source_method"])

    is_sober = np.array(["sober" in f for f in flags_list])
    is_burst = np.array(["burst_1018" in f for f in flags_list])
    is_junk = np.array([any(x in f for x in ("troll_1488", "sleep", "non_dmt", "earth_img")) for f in flags_list])
    is_clean_active = (~is_sober) & (~is_burst) & (~is_junk)

    # Sensitivity mask: keep 1 representative glyph from the 2026-10-18 burst (idx=68, composite sheet)
    burst_idxs = np.where(is_burst)[0]
    rep_burst_idx = 68 if (68 in burst_idxs) else (int(burst_idxs[0]) if len(burst_idxs) else -1)
    is_clean_plus1 = is_clean_active.copy()
    if rep_burst_idx >= 0:
        is_clean_plus1[rep_burst_idx] = True

    pg_raw = np.array(priming_raw)
    pg_rec = np.array(priming_recovered)
    src_arr = np.array(sources)

    counts = {
        "n_total_drawn": int(n_tot),
        "n_sober": int(is_sober.sum()),
        "n_burst_2026_10_18": int(is_burst.sum()),
        "n_other_excluded_troll_sleep_nondmt_earth": int((is_junk & ~is_sober & ~is_burst).sum()),
        "n_clean_active_no_burst": int(is_clean_active.sum()),
        "n_clean_active_plus_1_burst_rep": int(is_clean_plus1.sum()),
        "recovered_priming_tags_from_unknown": int(np.sum((pg_raw == "unknown") & (pg_rec != "unknown"))),
        "clean_active_priming_raw": {k: int(((pg_raw == k) & is_clean_active).sum()) for k in ("naive", "exposed", "unknown")},
        "clean_active_priming_recovered": {k: int(((pg_rec == k) & is_clean_active).sum()) for k in ("naive", "exposed", "unknown")},
        "clean_active_sources": {s: int(((src_arr == s) & is_clean_active).sum()) for s in sorted(set(src_arr))},
    }

    results = {"hygiene_counts": counts, "spaces": {}}

    for space, prefix in [("CLIP", "clip_"), ("DINOv2", "dino_")]:
        E = embs[f"{prefix}DMT_drawn"]
        E_rand = embs[f"{prefix}Random_Strokes"]

        # 1. Priming convergence under 4 definitions (raw vs clean vs recovered vs +1 burst)
        priming = {
            "raw_non_sober_original_labels": perm_cos_test(
                E, (pg_raw == "naive") & (~is_sober), (pg_raw == "exposed") & (~is_sober), n_perm=10000, seed=11
            ),
            "clean_active_original_labels": perm_cos_test(
                E, (pg_raw == "naive") & is_clean_active, (pg_raw == "exposed") & is_clean_active, n_perm=10000, seed=12
            ),
            "clean_active_recovered_tags": perm_cos_test(
                E, (pg_rec == "naive") & is_clean_active, (pg_rec == "exposed") & is_clean_active, n_perm=10000, seed=13
            ),
            "clean_plus1_burst_recovered_tags": perm_cos_test(
                E, (pg_rec == "naive") & is_clean_plus1, (pg_rec == "exposed") & is_clean_plus1, n_perm=10000, seed=14
            ),
        }

        # 2. Twin convergence test (top-10 pairwise cosine vs 2,000 matched Random_Strokes draws)
        twins = {
            "raw_all_73": twin_top10_vs_random_null(E, E_rand, n_draws=2000, seed=21),
            "clean_active_no_burst": twin_top10_vs_random_null(E[is_clean_active], E_rand, n_draws=2000, seed=22),
            "clean_active_naive_only_recovered": twin_top10_vs_random_null(
                E[(pg_rec == "naive") & is_clean_active], E_rand, n_draws=2000, seed=23
            ),
        }

        # 3. Clean laser_650nm vs closed_eye parity test
        m_las = (src_arr == "laser_650nm") & is_clean_active
        m_ce = (src_arr == "closed_eye") & is_clean_active
        las_ce = {"n_laser": int(m_las.sum()), "n_closed_eye": int(m_ce.sum())}
        if m_las.sum() >= 3 and m_ce.sum() >= 3:
            c_ll = upper_tri(E[m_las] @ E[m_las].T)
            c_cc = upper_tri(E[m_ce] @ E[m_ce].T)
            c_lc = (E[m_las] @ E[m_ce].T).ravel()
            u, p = mannwhitneyu(c_ll, c_lc, alternative="two-sided")
            las_ce.update({
                "within_laser_mean_cos": round(float(c_ll.mean()), 4),
                "within_closed_eye_mean_cos": round(float(c_cc.mean()), 4),
                "cross_laser_vs_closed_mean_cos": round(float(c_lc.mean()), 4),
                "mwu_p_within_laser_vs_cross": round(float(p), 5),
                "cliffs_d_within_laser_vs_cross": round(cliffs_delta(c_ll, c_lc), 4),
            })

        # 4. Cross-corpus top-1 NN mean cosine on clean active DMT ONLY
        refs = ["Random_Strokes", "Katakana", "Math_Ops", "Hebrew", "Latin", "Greek", "DMT_site_svgs"]
        nn_clean = {
            r: round(float((E[is_clean_active] @ embs[f"{prefix}{r}"].T).max(axis=1).mean()), 4)
            for r in refs if f"{prefix}{r}" in embs.files
        }
        nn_laser_clean = {
            r: round(float((E[m_las] @ embs[f"{prefix}{r}"].T).max(axis=1).mean()), 4)
            for r in refs if f"{prefix}{r}" in embs.files
        }

        results["spaces"][space] = {
            "priming_convergence": priming,
            "twin_test_vs_random_null": twins,
            "laser_vs_closed_eye_clean": las_ce,
            "nn_top1_mean_cos_clean_active": nn_clean,
            "nn_top1_mean_cos_clean_laser": nn_laser_clean,
        }

    out_p = OUT_M / "clean_neural_audit.json"
    out_p.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("=== HYGIENE COUNTS ===")
    print(json.dumps(counts, indent=2))
    for sp in ("CLIP", "DINOv2"):
        s = results["spaces"][sp]
        print(f"\n=== {sp} CLEAN AUDIT ===")
        for k, v in s["priming_convergence"].items():
            print(f"  priming[{k:34s}]: n=({v.get('n_glyphs_a')},{v.get('n_glyphs_b')}) cos=({v.get('mean_cos_a')},{v.get('mean_cos_b')}) diff={v.get('diff_a_minus_b')} p={v.get('perm_p_10k')}")
        for k, v in s["twin_test_vs_random_null"].items():
            if "obs_top10_mean_cos" in v:
                print(f"  twins  [{k:34s}]: n={v['n_glyphs']:2d} top10={v['obs_top10_mean_cos']} vs null={v['null_top10_mean_cos']} p={v['p_top10_gt_random']}")
        print("  laser_vs_closed_clean:", s["laser_vs_closed_eye_clean"])
        print("  nn_clean_active:", s["nn_top1_mean_cos_clean_active"])


if __name__ == "__main__":
    main()
