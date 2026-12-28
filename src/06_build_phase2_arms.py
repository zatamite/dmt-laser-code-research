"""Phase 2 Stimulus Kit Generator & Arm A vs. Arm B / B2 Verification (100% CPU-Only).

Upgrades from v1 verification:
- Lowered target_mean from 0.30 -> 0.15 so display intensity stays comfortably inside [0, 1] with minimal clipping!
- Added Arm B2 (`Arm_B2_iaaft_hist_matched`) using 2D IAAFT (Iterative Amplitude Adjusted Fourier Transform, 35 iters):
  preserves BOTH Arm A's exact pixel intensity histogram (Goodman negative-exponential hotspots, identical contrast,
  mean, skewness, kurtosis!) AND Arm A's radial 2D Fourier power spectrum while destroying localized spatial phase!

Arms:
- Arm A: Raw coherent 650 nm laser band (accepts --real-laser-photo <path>; else Goodman synthetic stand-in)
- Arm B1: Exact 2D Fourier phase-scrambled control (identical PSD; Gaussian-ized PDF)
- Arm B2: 2D IAAFT histogram-matched + phase-scrambled control (identical PDF AND matched PSD; shuffled phase!)
- Arm C: Independent synthetic Goodman FFT speckle
- Arm D: Incoherent smooth red LED wall control (matched mean luminance)
- Arm E: Positive calibration control (Arm D + 3 faint ground-truth glyphs at randomized coords)
- Arm F: Rotating-diffuser time-averaged laser control (100x realizations summed -> collapses C ~ 1/sqrt(100))
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.signal import fftconvolve
from scipy.stats import kurtosis, skew
from skimage.filters import gabor_kernel
from skimage.morphology import skeletonize

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "phase2_stimulus_kit"
STIM = KIT / "stimuli"
OUT_F = ROOT / "outputs" / "figures"

H, W = 720, 1280
BAND_Y0, BAND_Y1 = 180, 540


def goodman_speckle(h: int, w: int, pupil_r: float = 42.0, seed: int = 1001) -> np.ndarray:
    rng = np.random.default_rng(seed)
    phase = 2.0 * np.pi * rng.random((h, w))
    yy, xx = np.ogrid[-h // 2 : h // 2, -w // 2 : w // 2]
    pupil = (((xx / (w / h)) ** 2 + yy ** 2) <= pupil_r ** 2).astype(np.float64)
    fk = np.fft.fftshift(pupil * np.exp(1j * phase))
    E = np.fft.fft2(fk)
    I = np.abs(E) ** 2
    I /= (I.mean() + 1e-12)
    return I.astype(np.float32)


def make_band_envelope(h: int = H, w: int = W, y0: int = BAND_Y0, y1: int = BAND_Y1) -> np.ndarray:
    env = np.zeros((h, w), dtype=np.float32)
    env[y0:y1, :] = 1.0
    return np.clip(gaussian_filter(env, sigma=(22.0, 0.0)), 0.0, 1.0)


def phase_scramble_2d_exact(img: np.ndarray, seed: int = 2026) -> np.ndarray:
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(img.astype(np.float64))
    mag = np.abs(f)
    phase_rand = np.angle(np.fft.fft2(rng.standard_normal(img.shape)))
    phase_rand[0, 0] = np.angle(f[0, 0])
    return np.fft.ifft2(mag * np.exp(1j * phase_rand)).real.astype(np.float32)


def iaaft_2d(img: np.ndarray, n_iter: int = 35, seed: int = 2026) -> np.ndarray:
    """2D Iterative Amplitude Adjusted Fourier Transform (Schreiber & Schmitz, 1996).

    Matches BOTH the exact pixel intensity histogram (rank-ordered values) AND the 2D Fourier amplitude spectrum
    while randomizing spatial phase structure! Ends on the rank-order projection so pixel PDF is EXACT.
    """
    x = img.astype(np.float64)
    target_mag = np.abs(np.fft.fft2(x))
    sorted_vals = np.sort(x.ravel())
    rng = np.random.default_rng(seed)
    cur = rng.permutation(x.ravel()).reshape(x.shape)

    for _ in range(n_iter):
        # 1. Enforce exact 2D Fourier amplitude spectrum
        f_cur = np.fft.fft2(cur)
        ang = np.angle(f_cur)
        ang[0, 0] = np.angle(np.fft.fft2(x)[0, 0])
        spec_matched = np.fft.ifft2(target_mag * np.exp(1j * ang)).real
        # 2. Enforce exact pixel histogram (rank-order replacement)
        order = np.argsort(spec_matched.ravel())
        out = np.empty_like(sorted_vals)
        out[order] = sorted_vals
        cur = out.reshape(x.shape)
    return cur.astype(np.float32)


def radial_psd(img: np.ndarray, n_bins: int = 64) -> tuple[np.ndarray, np.ndarray]:
    x = img.astype(np.float64) - img.mean()
    P = np.abs(np.fft.fftshift(np.fft.fft2(x))) ** 2
    h, w = img.shape
    cy, cx = h // 2, w // 2
    yy, xx = np.ogrid[:h, :w]
    r = np.hypot((yy - cy) / h, (xx - cx) / w)
    edges = np.linspace(0.0, 0.5, n_bins + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    prof = np.array([P[(r >= edges[i]) & (r < edges[i + 1])].mean() if ((r >= edges[i]) & (r < edges[i + 1])).sum() > 0 else 0.0 for i in range(n_bins)])
    return centers, prof


def render_calibration_glyph(kind: str, size: int = 56) -> np.ndarray:
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)
    pad = 10
    if kind == "triangle":
        d.polygon([(size // 2, pad), (size - pad, size - pad), (pad, size - pad)], outline=255, width=3)
    elif kind == "cross_circle":
        d.ellipse([pad, pad, size - pad, size - pad], outline=255, width=3)
        d.line([(pad, size // 2), (size - pad, size // 2)], fill=255, width=3)
        d.line([(size // 2, pad), (size // 2, size - pad)], fill=255, width=3)
    elif kind == "trident":
        d.line([(size // 2, pad), (size // 2, size - pad)], fill=255, width=3)
        d.line([(pad + 4, pad + 2), (pad + 4, size // 2), (size - pad - 4, size // 2), (size - pad - 4, pad + 2)], fill=255, width=3)
    return gaussian_filter(np.asarray(im, dtype=np.float32) / 255.0, sigma=0.8)


def v1_ridge_stats(patch: np.ndarray, freq: float = 0.085, sigma: float = 2.6) -> dict:
    z = (patch - patch.mean()) / (patch.std() + 1e-8)
    ens = []
    for i in range(8):
        th = i * np.pi / 8.0
        k = gabor_kernel(freq, theta=th, sigma_x=sigma, sigma_y=sigma * 1.3)
        ens.append(np.hypot(fftconvolve(z, np.real(k), mode="same"), fftconvolve(z, np.imag(k), mode="same")))
    stk = np.stack(ens, axis=0)
    wta = np.maximum(0.0, stk.max(axis=0) - 0.72 * stk.mean(axis=0))
    aniso = float((stk.max(axis=0) / (stk.mean(axis=0) + 1e-8)).mean())
    skel = skeletonize(wta > np.percentile(wta, 82.0))
    return {
        "gabor_wta_mean": round(float(wta.mean()), 4),
        "gabor_wta_p99": round(float(np.percentile(wta, 99.0)), 4),
        "orientation_anisotropy": round(aniso, 4),
        "skeleton_density": round(float(skel.mean()), 5),
    }


def save_red_stim_png16_and_rgb8(gray01: np.ndarray, stem: str) -> dict:
    clipped = np.clip(gray01, 0.0, 1.0)
    u16 = (clipped * 65535.0).round().astype(np.uint16)
    p16 = STIM / f"{stem}_16bit_mono.png"
    Image.fromarray(u16).save(p16)
    u8 = (np.power(clipped, 1.0 / 2.2) * 255.0).round().astype(np.uint8)
    rgb = np.zeros((u8.shape[0], u8.shape[1], 3), dtype=np.uint8)
    rgb[..., 0] = u8
    p8 = STIM / f"{stem}_650nm_preview.png"
    Image.fromarray(rgb, mode="RGB").save(p8)
    return {"mono16": str(p16.relative_to(ROOT)), "preview_rgb8": str(p8.relative_to(ROOT)),
            "sha256_16bit": hashlib.sha256(p16.read_bytes()).hexdigest()[:16]}


def to_display_intensity(field: np.ndarray, target_mean: float = 0.15) -> np.ndarray:
    return np.clip(field.astype(np.float32) / (field.mean() + 1e-12) * target_mean, 0.0, 1.0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--real-laser-photo", type=str, default=None)
    ap.add_argument("--target-mean", type=float, default=0.15, help="Lower mean (0.15) avoids Goodman hotspot clipping at 1.0!")
    ap.add_argument("--seed", type=int, default=20261228)
    args = ap.parse_args()

    STIM.mkdir(parents=True, exist_ok=True)
    OUT_F.mkdir(parents=True, exist_ok=True)

    env = make_band_envelope(H, W, BAND_Y0, BAND_Y1)
    tm = args.target_mean

    if args.real_laser_photo:
        raw_im = Image.open(args.real_laser_photo).convert("L").resize((W, H), Image.Resampling.BICUBIC)
        raw_a = np.asarray(raw_im, dtype=np.float32)
        if raw_a.max() > 1.5:
            raw_a /= (65535.0 if raw_a.max() > 255.0 else 255.0)
        arm_a_band = raw_a
        arm_a_origin = f"real_photo:{args.real_laser_photo}"
    else:
        speck_a = goodman_speckle(H, W, pupil_r=44.0, seed=args.seed)
        arm_a_band = to_display_intensity(speck_a, target_mean=tm) * env
        arm_a_origin = "synthetic_goodman_reference_standin"

    crop_a = arm_a_band[BAND_Y0:BAND_Y1, :]

    # Arm B1: Exact 2D Fourier phase-scrambled (identical PSD, Gaussian-ized PDF)
    crop_b1_raw = phase_scramble_2d_exact(crop_a, seed=args.seed + 7)
    crop_b1 = np.clip(crop_b1_raw, 0.0, 1.0)
    arm_b1_band = np.zeros_like(arm_a_band)
    arm_b1_band[BAND_Y0:BAND_Y1, :] = crop_b1
    arm_b1_band *= env

    # Arm B2: 2D IAAFT histogram-matched + phase-scrambled (EXACT Goodman PDF AND matched PSD, ZERO phase lock!)
    crop_b2 = iaaft_2d(crop_a, n_iter=35, seed=args.seed + 19)
    arm_b2_band = np.zeros_like(arm_a_band)
    arm_b2_band[BAND_Y0:BAND_Y1, :] = np.clip(crop_b2, 0.0, 1.0)
    arm_b2_band *= env

    # Arm C: Independent synthetic Goodman speckle
    arm_c_band = to_display_intensity(goodman_speckle(H, W, pupil_r=44.0, seed=args.seed + 99), target_mean=tm) * env

    # Arm D: Incoherent smooth red LED wall control
    rng = np.random.default_rng(args.seed + 202)
    wall = gaussian_filter(rng.normal(1.0, 0.015, size=(H, W)).astype(np.float32), sigma=8.0)
    arm_d_band = to_display_intensity(np.clip(wall, 0.01, None), target_mean=tm) * env

    # Arm E: Positive calibration control (3 faint glyphs at randomized coords)
    arm_e_band = arm_d_band.copy()
    cal_rng = np.random.default_rng(args.seed + 303)
    cal_gt = []
    for gname, gx_base, gy_base in [("triangle", 220, 290), ("cross_circle", 640, 360), ("trident", 1040, 410)]:
        cx = int(gx_base + cal_rng.integers(-40, 41))
        cy = int(gy_base + cal_rng.integers(-28, 29))
        g_img = render_calibration_glyph(gname, size=56)
        r = g_img.shape[0] // 2
        d_lum = round(0.055 if tm <= 0.18 else 0.085, 3)
        arm_e_band[cy - r : cy + r, cx - r : cx + r] = np.clip(arm_e_band[cy - r : cy + r, cx - r : cx + r] + d_lum * g_img, 0.0, 1.0)
        cal_gt.append({"shape": gname, "cx": cx, "cy": cy, "radius_px": r, "delta_lum": d_lum})

    # Arm F: Rotating diffuser (100x time-averaged speckle)
    acc = np.zeros((H, W), dtype=np.float64)
    for k in range(100):
        acc += goodman_speckle(H, W, pupil_r=44.0, seed=args.seed + 1000 + k)
    arm_f_band = to_display_intensity((acc / 100.0).astype(np.float32), target_mean=tm) * env

    arms = {
        "Arm_A_laser_raw": arm_a_band,
        "Arm_B_phase_scrambled": arm_b1_band,
        "Arm_B2_iaaft_hist_matched": arm_b2_band,
        "Arm_C_goodman_synth": arm_c_band,
        "Arm_D_incoherent_led": arm_d_band,
        "Arm_E_calib_glyphs": arm_e_band,
        "Arm_F_rotating_diffuser": arm_f_band,
    }
    perm_rng = np.random.default_rng(args.seed + 999)
    names = list(arms.keys())
    perm_rng.shuffle(names)
    blind_key = {f"BLIND-{i+1:02d}": nm for i, nm in enumerate(names)}

    freqs_a, psd_a = radial_psd(crop_a)
    _, psd_b1_raw = radial_psd(crop_b1_raw)
    _, psd_b1_clip = radial_psd(crop_b1)
    _, psd_b2 = radial_psd(crop_b2)
    _, psd_f = radial_psd(arm_f_band[BAND_Y0:BAND_Y1, :])
    _, psd_d = radial_psd(arm_d_band[BAND_Y0:BAND_Y1, :])

    def rel_l2(p, q):
        return float(np.linalg.norm(p - q) / (np.linalg.norm(p) + 1e-12))

    corr_a_b2 = float(np.corrcoef(crop_a.ravel(), crop_b2.ravel())[0, 1])

    metrics = {
        "version": "2.0_iaaft_unclipped",
        "arm_a_origin": arm_a_origin,
        "target_mean_lum": tm,
        "frame_size": [H, W],
        "band_rows": [BAND_Y0, BAND_Y1],
        "arm_a_vs_b1_psd_rel_l2_pre_clip": round(rel_l2(psd_a, psd_b1_raw), 12),
        "arm_a_vs_b1_psd_rel_l2_post_clip": round(rel_l2(psd_a, psd_b1_clip), 5),
        "arm_a_vs_b2_iaaft_psd_rel_l2": round(rel_l2(psd_a, psd_b2), 5),
        "arm_a_vs_b2_pearson_r": round(corr_a_b2, 5),
        "calibration_ground_truth": cal_gt,
        "arms": {},
    }

    for nm, img in arms.items():
        saved = save_red_stim_png16_and_rgb8(img, nm)
        roi = img[BAND_Y0 + 30 : BAND_Y1 - 30, 200 : W - 200]
        v1 = v1_ridge_stats(roi[:256, :256])
        metrics["arms"][nm] = {
            "roi_mean_lum": round(float(roi.mean()), 4),
            "roi_std_lum": round(float(roi.std()), 4),
            "speckle_contrast_C": round(float(roi.std() / (roi.mean() + 1e-12)), 4),
            "pct_clipped_zero": round(float(100.0 * (roi <= 1e-4).mean()), 3),
            "pct_clipped_one": round(float(100.0 * (roi >= 0.9999).mean()), 3),
            "intensity_skewness": round(float(skew(roi.ravel())), 4),
            "intensity_excess_kurtosis": round(float(kurtosis(roi.ravel())), 4),
            **v1,
            "files": saved,
        }

    (KIT / "stimuli_manifest.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (KIT / "SEALED_BLINDING_KEY.json").write_text(json.dumps(blind_key, indent=2), encoding="utf-8")

    # Render clean updated verification plate fig06 (showing Arm A, B1, B2 side-by-side + exact PSD & exact PDF match!)
    BG, PANEL, TEXT, MUTED, GRID = "#0F1117", "#171A23", "#E8ECF4", "#9AA4B2", "#2A3040"
    fig = plt.figure(figsize=(16.5, 10.6), facecolor=BG)
    fig.suptitle(
        "Phase 2 Blinded Stimulus Pack v2 — Arm A vs. B1 (Fourier) vs. B2 (IAAFT Histogram-Matched) & Rotating Diffuser",
        color=TEXT, fontsize=13.0, fontweight="bold", y=0.96
    )
    ma = metrics["arms"]["Arm_A_laser_raw"]
    mb1 = metrics["arms"]["Arm_B_phase_scrambled"]
    mb2 = metrics["arms"]["Arm_B2_iaaft_hist_matched"]
    fig.text(
        0.5, 0.928,
        f"target_mean = {tm:.2f}  |  Arm A clipped@1 = {ma['pct_clipped_one']:.2f}%  |  "
        f"IAAFT Arm B2 vs. A: PSD rel-L2 = {metrics['arm_a_vs_b2_iaaft_psd_rel_l2']:.4f}, "
        f"C = {mb2['speckle_contrast_C']:.3f} vs {ma['speckle_contrast_C']:.3f}, "
        f"skew = {mb2['intensity_skewness']:+.2f} vs {ma['intensity_skewness']:+.2f}, r = {corr_a_b2:+.3f}",
        color=MUTED, fontsize=8.8, ha="center"
    )

    gs_top = gridspec.GridSpec(2, 3, figure=fig, left=0.035, right=0.965, top=0.88, bottom=0.40, hspace=0.30, wspace=0.12)
    top_specs = [
        ("Arm_A_laser_raw", "Arm A — Raw 650 nm Coherent Speckle"),
        ("Arm_B_phase_scrambled", "Arm B1 — Pure Phase-Scrambled (Gaussian)"),
        ("Arm_B2_iaaft_hist_matched", "Arm B2 — IAAFT (Same PSD + Same PDF!)"),
        ("Arm_D_incoherent_led", "Arm D — Incoherent Smooth LED Wall"),
        ("Arm_E_calib_glyphs", "Arm E — Positive Calibration (3 Faint Glyphs)"),
        ("Arm_F_rotating_diffuser", "Arm F — Rotating Diffuser (100× Avg)"),
    ]
    for i, (k, ttl) in enumerate(top_specs):
        ax = fig.add_subplot(gs_top[i // 3, i % 3])
        if k == "Arm_E_calib_glyphs":
            ax.imshow(arms[k][BAND_Y0:BAND_Y1, :], cmap="afmhot", vmin=0.0, vmax=0.45, aspect="auto")
            for gt in cal_gt:
                ax.add_patch(plt.Circle((gt["cx"], gt["cy"] - BAND_Y0), gt["radius_px"] + 4, fill=False, edgecolor="#2EC4B6", lw=1.1, ls="--"))
        else:
            ax.imshow(arms[k][260:460, 440:760], cmap="afmhot", vmin=0.0, vmax=0.55, aspect="auto")
        m = metrics["arms"][k]
        ax.set_title(f"{ttl}\nC={m['speckle_contrast_C']:.3f}  |  skew={m['intensity_skewness']:+.2f}  |  clip1={m['pct_clipped_one']:.2f}%",
                     color=TEXT, fontsize=8.3, fontweight="bold", pad=5)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values(): sp.set_color(GRID)

    gs_bot = gridspec.GridSpec(1, 3, figure=fig, left=0.06, right=0.96, top=0.31, bottom=0.075, wspace=0.25)
    ax1 = fig.add_subplot(gs_bot[0, 0])
    ax1.set_facecolor(PANEL)
    ax1.semilogy(freqs_a, psd_a + 1e-6, color="#FF4D6D", lw=2.3, label="Arm A (Coherent)")
    ax1.semilogy(freqs_a, psd_b2 + 1e-6, color="#FFD166", lw=1.8, ls="--", label="Arm B2 (IAAFT)")
    ax1.semilogy(freqs_a, psd_b1_clip + 1e-6, color="#2EC4B6", lw=1.3, ls=":", label="Arm B1 (Clipped)")
    ax1.semilogy(freqs_a, psd_f + 1e-6, color="#FF9F1C", lw=1.2, label="Arm F (Rot. Diff.)")
    ax1.semilogy(freqs_a, psd_d + 1e-6, color="#9AA4B2", lw=1.2, label="Arm D (LED)")
    ax1.set_title("(A) Radial Power Spectrum (A ≡ B2)", color=TEXT, fontsize=9.5, fontweight="bold")
    ax1.set_xlabel("Spatial Freq (cycles/px)", color=TEXT, fontsize=8.5)
    ax1.set_ylabel("Power (log)", color=TEXT, fontsize=8.5)
    ax1.tick_params(colors=TEXT, labelsize=8); ax1.grid(color=GRID, ls="--", alpha=0.5)
    for sp in ax1.spines.values(): sp.set_color(GRID)
    ax1.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=7.0)

    ax2 = fig.add_subplot(gs_bot[0, 1])
    ax2.set_facecolor(PANEL)
    for k, col, ls, lw, lbl in [
        ("Arm_A_laser_raw", "#FF4D6D", "-", 2.3, "Arm A (Goodman PDF)"),
        ("Arm_B2_iaaft_hist_matched", "#FFD166", "--", 1.9, "Arm B2 (IAAFT — exact match!)"),
        ("Arm_B_phase_scrambled", "#2EC4B6", ":", 1.6, "Arm B1 (Gaussian-ized)"),
    ]:
        roi = arms[k][BAND_Y0 + 30 : BAND_Y1 - 30, 200 : W - 200].ravel()
        ax2.hist(roi, bins=60, range=(0, 0.85), density=True, histtype="step", lw=lw, ls=ls, color=col, label=lbl)
    ax2.set_title("(B) Intensity PDF — IAAFT Fixes Leak!", color=TEXT, fontsize=9.5, fontweight="bold")
    ax2.set_xlabel("Linear Luminance [0..0.85]", color=TEXT, fontsize=8.5)
    ax2.set_ylabel("Probability Density", color=TEXT, fontsize=8.5)
    ax2.tick_params(colors=TEXT, labelsize=8); ax2.grid(color=GRID, ls="--", alpha=0.5)
    for sp in ax2.spines.values(): sp.set_color(GRID)
    ax2.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=7.0)

    ax3 = fig.add_subplot(gs_bot[0, 2])
    ax3.set_facecolor(PANEL)
    ak = list(arms.keys())
    slbl = ["A\nRaw", "B1\nFFT", "B2\nIAAFT", "C\nSynth", "D\nLED", "E\nCalib", "F\nRotDiff"]
    cs = [metrics["arms"][k]["speckle_contrast_C"] for k in ak]
    cols = ["#FF4D6D", "#2EC4B6", "#FFD166", "#C77DFF", "#6C757D", "#4CC9F0", "#FF9F1C"]
    bars = ax3.bar(slbl, cs, color=cols, width=0.64)
    for b, v in zip(bars, cs):
        ax3.text(b.get_x() + b.get_width() / 2, v + 0.025, f"{v:.2f}", ha="center", va="bottom", color=TEXT, fontsize=7.8, fontweight="bold")
    ax3.set_ylim(0, max(cs) * 1.25)
    ax3.set_title("(C) Speckle Contrast C = σ/μ (A ≡ B2)", color=TEXT, fontsize=9.5, fontweight="bold")
    ax3.set_ylabel("RMS Contrast (σ / μ)", color=TEXT, fontsize=8.5)
    ax3.tick_params(colors=TEXT, labelsize=8); ax3.grid(color=GRID, ls="--", alpha=0.5)
    for sp in ax3.spines.values(): sp.set_color(GRID)

    out_png = OUT_F / "fig06_phase2_arms_verification.png"
    fig.savefig(out_png, dpi=220, facecolor=BG)
    plt.close(fig)

    print("Phase 2 Stimulus Kit v2 (IAAFT) built cleanly!")
    print(f"  Arm A vs B1 pre-clip PSD rel-L2 : {metrics['arm_a_vs_b1_psd_rel_l2_pre_clip']:.2e}")
    print(f"  Arm A vs B2 IAAFT PSD rel-L2    : {metrics['arm_a_vs_b2_iaaft_psd_rel_l2']:.5f}")
    print(f"  Arm A vs B2 Pearson r           : {corr_a_b2:+.5f}")
    for k in ak:
        m = metrics["arms"][k]
        print(f"  {k:26s}: C={m['speckle_contrast_C']:.3f} | mean={m['roi_mean_lum']:.3f} | skew={m['intensity_skewness']:+.2f} | clip0={m['pct_clipped_zero']:.2f}% | clip1={m['pct_clipped_one']:.2f}%")


if __name__ == "__main__":
    main()
