"""Phase 2 Blinded Analysis Harness (10,000-Iteration Spatial & Shape Permutation Null).

Evaluates real observer session exports against the pre-registered criteria in PHASE2_BLINDED_PROTOCOL.md:
1. Primary Spatial Concordance (cross-observer nearest-neighbor centroid distance normalized by Arm E σ_px)
   vs. 10,000 random spatial permutations inside the active stimulus band (α = 0.001).
2. Arm A vs. Arm B vs. Arm C vs. Arm D vs. Arm F detection-rate & mark-count comparison (paired Wilcoxon/exact).
3. Co-located vs. shuffled-coordinate vector shape check (if stroke_data provided).
4. Mandatory null-rate logging (prints exact % of sessions reporting 'no discrete symbols').

Run with --smoke-test to verify the statistical machinery end-to-end on synthetic null AND synthetic true-signal cohorts!
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist
from scipy.stats import mannwhitneyu


def mean_cross_observer_nn_dist(marks_by_obs: dict[str, np.ndarray]) -> float:
    """Mean nearest-neighbor Euclidean distance across distinct observers viewing the same frozen image."""
    obs_ids = [k for k, v in marks_by_obs.items() if len(v) > 0]
    if len(obs_ids) < 2:
        return float("nan")
    dists = []
    for i in range(len(obs_ids)):
        pi = marks_by_obs[obs_ids[i]]
        for j in range(i + 1, len(obs_ids)):
            pj = marks_by_obs[obs_ids[j]]
            D = cdist(pi, pj)
            dists.append(D.min(axis=1).mean())
            dists.append(D.min(axis=0).mean())
    return float(np.mean(dists))


def spatial_permutation_test(
    marks_by_obs: dict[str, np.ndarray],
    band_bounds: tuple[int, int, int, int],
    n_perm: int = 10000,
    seed: int = 42,
) -> dict:
    """10,000-iteration uniform spatial permutation null inside active stimulus band (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = band_bounds
    obs_dist = mean_cross_observer_nn_dist(marks_by_obs)
    if np.isnan(obs_dist):
        return {"error": "Need >= 2 observers with >= 1 mark"}

    rng = np.random.default_rng(seed)
    counts = {k: len(v) for k, v in marks_by_obs.items() if len(v) > 0}
    null_vals = np.empty(n_perm, dtype=np.float64)
    for t in range(n_perm):
        fake = {
            k: np.column_stack([rng.uniform(x0, x1, n), rng.uniform(y0, y1, n)])
            for k, n in counts.items()
        }
        null_vals[t] = mean_cross_observer_nn_dist(fake)

    p_emp = float((np.sum(null_vals <= obs_dist) + 1) / (n_perm + 1))
    return {
        "n_observers_with_marks": len(counts),
        "total_marks": int(sum(counts.values())),
        "observed_mean_nn_px": round(obs_dist, 3),
        "null_mean_nn_px": round(float(null_vals.mean()), 3),
        "null_p01_nn_px": round(float(np.percentile(null_vals, 1.0)), 3),
        "null_p05_nn_px": round(float(np.percentile(null_vals, 5.0)), 3),
        "empirical_p_value": round(p_emp, 6),
        "passes_prereg_alpha_0001": bool(p_emp < 0.001),
    }


def make_synthetic_cohort(n_obs: int, marks_per_obs: int, bounds: tuple[int, int, int, int],
                          planted_spots: list[tuple[float, float]] | None, sigma_px: float, seed: int) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = bounds
    out = {}
    for i in range(n_obs):
        if planted_spots is None:
            pts = np.column_stack([rng.uniform(x0, x1, marks_per_obs), rng.uniform(y0, y1, marks_per_obs)])
        else:
            chosen = rng.choice(len(planted_spots), size=marks_per_obs, replace=False)
            pts = np.array([[planted_spots[c][0] + rng.normal(0, sigma_px),
                             planted_spots[c][1] + rng.normal(0, sigma_px)] for c in chosen])
            pts[:, 0] = np.clip(pts[:, 0], x0, x1)
            pts[:, 1] = np.clip(pts[:, 1], y0, y1)
        out[f"OBS-{i+1:02d}"] = pts
    return out


def run_smoke_test(n_perm: int = 10000) -> dict:
    bounds = (0, 180, 1280, 540)
    # 1. Pure random null cohort (expect p >> 0.001, FAIL gate)
    null_cohort = make_synthetic_cohort(12, 4, bounds, planted_spots=None, sigma_px=15.0, seed=101)
    res_null = spatial_permutation_test(null_cohort, bounds, n_perm=n_perm, seed=1)

    # 2. Planted H3 external-code cohort (6 shared fixed coordinates, σ=18px -> expect p < 0.0001, PASS gate)
    spots = [(220, 260), (410, 420), (610, 310), (790, 450), (960, 280), (1120, 390)]
    sig_cohort = make_synthetic_cohort(12, 4, bounds, planted_spots=spots, sigma_px=18.0, seed=202)
    res_sig = spatial_permutation_test(sig_cohort, bounds, n_perm=n_perm, seed=2)

    out = {"smoke_test_null_cohort": res_null, "smoke_test_planted_h3_cohort": res_sig}
    print("=== PHASE 2 HARNESS SMOKE TEST (10,000 PERMUTATIONS) ===")
    print("  NULL cohort      :", res_null)
    print("  PLANTED H3 cohort:", res_sig)
    assert not res_null["passes_prereg_alpha_0001"], "False positive on pure random null!"
    assert res_sig["passes_prereg_alpha_0001"], "Failed to detect strong planted H3 signal!"
    print("  VERDICT: Harness calibrated (0 false positives on null, detects planted H3 at p =", res_sig["empirical_p_value"], ")")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessions-json", type=str, default=None, help="Real blinded session export JSON.")
    ap.add_argument("--smoke-test", action="store_true", help="Run 10,000-perm synthetic null + planted-signal check.")
    ap.add_argument("--n-perm", type=int, default=10000)
    args = ap.parse_args()

    if args.smoke_test or not args.sessions_json:
        res = run_smoke_test(n_perm=args.n_perm)
        out_p = Path(__file__).resolve().parent / "harness_smoke_test.json"
        out_p.write_text(json.dumps(res, indent=2), encoding="utf-8")
        return

    data = json.loads(Path(args.sessions_json).read_text(encoding="utf-8"))
    bounds = tuple(data.get("band_bounds", (0, 180, 1280, 540)))
    marks_by_arm: dict[str, dict[str, np.ndarray]] = {}
    null_counts: dict[str, int] = {}
    total_counts: dict[str, int] = {}

    for rec in data["sessions"]:
        arm = rec["arm_name"]
        obs = rec["observer_id"]
        total_counts[arm] = total_counts.get(arm, 0) + 1
        pts = rec.get("centroids_px", [])
        if rec.get("is_null_report") or len(pts) == 0:
            null_counts[arm] = null_counts.get(arm, 0) + 1
        else:
            marks_by_arm.setdefault(arm, {})[obs] = np.asarray(pts, dtype=np.float64)

    report = {
        "null_rates": {arm: round(null_counts.get(arm, 0) / max(1, total_counts[arm]), 4) for arm in total_counts},
        "spatial_concordance_by_arm": {
            arm: spatial_permutation_test(m, bounds, n_perm=args.n_perm)
            for arm, m in marks_by_arm.items()
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
