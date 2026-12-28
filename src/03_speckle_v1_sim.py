"""Step 4: Simulate 650 nm coherent laser speckle (Goodman optics) + V1 Gabor orientation extraction.

Tests Hypothesis H1:
- Coherent laser illumination produces fully developed negative-exponential speckle (contrast C ~ 1.0)
  with crisp high-contrast micro-structure matched to pupil aperture D/(lambda * z).
- Incoherent diffuse wall illumination has negligible speckle contrast (C << 0.1).
- Enhanced V1 orientation-column gain (5-HT2A contrast gain / relaxed priors) + local ridge thinning
  turns speckle interference minima/maxima into sparse, angular, glyph-like ridge skeletons.
- Phase/parallax drift causes live morphing ("shimmering/moving code"), whereas freezing the intensity
  field as a static photograph (Danny Goler's Apple Vision Pro setup) yields 100% static identical glyphs.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter
from skimage.filters import gabor_kernel
from skimage.measure import label, regionprops
from skimage.morphology import remove_small_objects, skeletonize
from scipy.signal import fftconvolve

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"

CANVAS = 64
MARGIN = 0.15


def simulate_goodman_speckle(
    size: int = 512,
    pupil_radius: float = 28.0,
    seed: int = 101,
    phase_shift: float = 0.0,
) -> np.ndarray:
    """Fully developed coherent laser speckle field via 2D FFT of a circular-pupil random phase screen."""
    rng = np.random.default_rng(seed)
    phase = 2.0 * np.pi * rng.random((size, size)) + phase_shift
    # Small tilt/micro-shift if phase_shift != 0 simulates slight eye/head/diffuser movement
    y, x = np.ogrid[-size // 2 : size // 2, -size // 2 : size // 2]
    r2 = x * x + y * y
    pupil = (r2 <= pupil_radius ** 2).astype(np.float64)
    # Optional slight phase-gradient drift for parallax test
    if phase_shift != 0.0:
        phase = phase + phase_shift * np.sin(2 * np.pi * x / size)
    field_k = np.fft.fftshift(pupil * np.exp(1j * phase))
    E = np.fft.fft2(field_k)
    I = np.abs(E) ** 2
    I = I / (I.mean() + 1e-12)
    return I.astype(np.float32)


def simulate_incoherent_control(size: int = 512, sigma: float = 5.0, seed: int = 202) -> np.ndarray:
    """Smooth low-contrast incoherent LED/flashlight wall reflection control."""
    rng = np.random.default_rng(seed)
    wall = rng.normal(1.0, 0.025, size=(size, size))
    wall = gaussian_filter(wall, sigma=sigma)
    wall = np.clip(wall, 0.0, None)
    return wall.astype(np.float32)


def apply_v1_gabor_bank(
    img: np.ndarray,
    n_orient: int = 8,
    frequency: float = 0.085,
    sigma: float = 2.8,
) -> tuple[np.ndarray, np.ndarray]:
    """Apply bank of 8-orientation V1 simple-cell Gabor filters (even + odd energy)."""
    img_z = (img - img.mean()) / (img.std() + 1e-8)
    energies = []
    for i in range(n_orient):
        theta = i * np.pi / n_orient
        k = gabor_kernel(frequency, theta=theta, sigma_x=sigma, sigma_y=sigma * 1.4)
        resp_r = fftconvolve(img_z, np.real(k), mode="same")
        resp_i = fftconvolve(img_z, np.imag(k), mode="same")
        energies.append(np.hypot(resp_r, resp_i))
    stack = np.stack(energies, axis=0)
    max_energy = stack.max(axis=0)
    mean_energy = stack.mean(axis=0)
    # Winner-take-all orientation selectivity (simulates heightened V1 competition under 5-HT2A gain)
    wta = np.maximum(0.0, max_energy - 0.72 * mean_energy)
    return wta.astype(np.float32), max_energy.astype(np.float32)


def normalize_crop_to_glyph(crop_bin: np.ndarray, size: int = CANVAS, margin: float = MARGIN) -> np.ndarray:
    from PIL import Image

    ys, xs = np.where(crop_bin > 0)
    if len(xs) == 0:
        return np.zeros((size, size), dtype=np.uint8)
    x0, x1 = xs.min(), xs.max() + 1
    y0, y1 = ys.min(), ys.max() + 1
    sub = crop_bin[y0:y1, x0:x1].astype(np.uint8)
    ch, cw = sub.shape
    target = max(1, int(round(size * (1.0 - 2.0 * margin))))
    scale = target / max(ch, cw)
    nh = max(1, int(round(ch * scale)))
    nw = max(1, int(round(cw * scale)))
    pil = Image.fromarray((sub * 255).astype(np.uint8), mode="L")
    res = pil.resize((nw, nh), resample=Image.Resampling.BILINEAR)
    canvas = Image.new("L", (size, size), 0)
    canvas.paste(res, ((size - nw) // 2, (size - nh) // 2))
    bw = np.asarray(canvas, dtype=np.float32) > 96.0
    skel = skeletonize(bw)
    struct = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool)
    thick = binary_dilation(skel, structure=struct, iterations=1)
    return thick.astype(np.uint8)


def extract_speckle_glyphs(
    target_n: int = 100,
    target_density_range: tuple[float, float] = (0.045, 0.24),
) -> tuple[np.ndarray, dict]:
    """Generate multiple coherent speckle fields and extract n=target_n glyph-like V1 ridge skeletons."""
    glyphs = []
    example_bundle = {}
    contrast_vals = []
    incoh_contrasts = []

    for f_idx in range(12):
        field = simulate_goodman_speckle(size=512, pupil_radius=26.0, seed=100 + f_idx)
        c_val = float(field.std() / (field.mean() + 1e-12))
        contrast_vals.append(c_val)

        if f_idx == 0:
            incoh = simulate_incoherent_control(size=512, sigma=5.0, seed=999)
            incoh_contrasts.append(float(incoh.std() / (incoh.mean() + 1e-12)))

        # Non-linear compressive retinal transduction (log(1 + k*I)) followed by V1 Gabor bank
        retinal = np.log1p(2.2 * field)
        wta, max_e = apply_v1_gabor_bank(retinal, n_orient=8, frequency=0.075, sigma=3.0)

        # Threshold top-quartile orientation ridges -> thin to skeleton -> extract connected glyph regions
        thr = np.percentile(wta, 79.0)
        binary = wta > thr
        binary = remove_small_objects(binary, min_size=40)
        skel_full = skeletonize(binary)

        if f_idx == 0:
            example_bundle = {
                "speckle_field": field,
                "incoherent_field": incoh,
                "gabor_wta": wta,
                "skeleton_full": skel_full.astype(np.uint8),
            }

        # Dilate briefly to group adjacent micro-ridges into glyph-sized perceptual clusters (like foveal grouping)
        grp_mask = binary_dilation(skel_full, iterations=3)
        lbl = label(grp_mask)
        for prop in regionprops(lbl):
            minr, minc, maxr, maxc = prop.bbox
            h, w = maxr - minr, maxc - minc
            if max(h, w) < 28 or max(h, w) > 110:
                continue
            if minr < 6 or minc < 6 or maxr > 506 or maxc > 506:
                continue
            aspect = max(h, w) / max(1, min(h, w))
            if aspect > 2.6:
                continue
            crop_skel = skel_full[minr:maxr, minc:maxc]
            if crop_skel.sum() < 26 or crop_skel.sum() > 260:
                continue
            bm = normalize_crop_to_glyph(crop_skel)
            dens = float(bm.mean())
            if target_density_range[0] <= dens <= target_density_range[1]:
                glyphs.append(bm)
                if len(glyphs) >= target_n:
                    break
        if len(glyphs) >= target_n:
            break

    # Parallax vs. static photo test (quantifies Vision Pro static-image stability vs. live drifting speckle)
    f_static = simulate_goodman_speckle(size=256, pupil_radius=14.0, seed=777, phase_shift=0.0)
    f_repeat = simulate_goodman_speckle(size=256, pupil_radius=14.0, seed=777, phase_shift=0.0)
    f_drift_sm = simulate_goodman_speckle(size=256, pupil_radius=14.0, seed=777, phase_shift=0.6)
    f_drift_lg = simulate_goodman_speckle(size=256, pupil_radius=14.0, seed=777, phase_shift=2.0)

    def bin_skel(fld):
        w, _ = apply_v1_gabor_bank(np.log1p(2.2 * fld), n_orient=8, frequency=0.075, sigma=3.0)
        return skeletonize(w > np.percentile(w, 79.0))

    s0 = binary_dilation(bin_skel(f_static), iterations=1)
    s_rep = binary_dilation(bin_skel(f_repeat), iterations=1)
    s_sm = binary_dilation(bin_skel(f_drift_sm), iterations=1)
    s_lg = binary_dilation(bin_skel(f_drift_lg), iterations=1)

    def iou(a, b):
        return float(np.logical_and(a, b).sum() / max(1, np.logical_or(a, b).sum()))

    stats = {
        "n_extracted": len(glyphs),
        "goodman_speckle_contrast_mean": round(float(np.mean(contrast_vals)), 4),
        "goodman_speckle_contrast_std": round(float(np.std(contrast_vals)), 4),
        "incoherent_control_contrast": round(float(np.mean(incoh_contrasts)), 4),
        "contrast_ratio_coherent_vs_incoherent": round(
            float(np.mean(contrast_vals) / max(1e-6, np.mean(incoh_contrasts))), 2
        ),
        "static_photo_repeat_iou": round(iou(s0, s_rep), 4),
        "small_phase_drift_iou": round(iou(s0, s_sm), 4),
        "large_phase_drift_iou": round(iou(s0, s_lg), 4),
    }

    arr = np.stack(glyphs, axis=0) if glyphs else np.zeros((0, CANVAS, CANVAS), np.uint8)
    np.savez_compressed(
        PROC / "speckle_glyphs.npz",
        Speckle_V1=arr,
        example_speckle_field=example_bundle["speckle_field"],
        example_incoherent_field=example_bundle["incoherent_field"],
        example_gabor_wta=example_bundle["gabor_wta"],
        example_skeleton_full=example_bundle["skeleton_full"],
    )
    (PROC / "speckle_sim_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return arr, stats


def main() -> None:
    arr, stats = extract_speckle_glyphs(target_n=100)
    print("Speckle-V1 extraction complete:", json.dumps(stats, indent=2))
    if arr.shape[0] < 60:
        raise RuntimeError(f"Expected >= 60 speckle-V1 glyphs, got {arr.shape[0]}")


if __name__ == "__main__":
    main()
