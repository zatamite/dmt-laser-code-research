"""Step 3: Normalize DMT drawn symbols (73 PNGs), separate site SVGs (21), vector subset (13),
and generate Unicode script, math, and random-stroke null benchmarks.

CRITICAL DATA HYGIENE SEPARATION (from dmtcode_v4.2.json audit):
- DMT_drawn (n~73): Genuine human-drawn community PNGs from symbols_metadata.csv.
- DMT_site_svgs (n=21): Programmatic site-hosted 3x3 orthogonal lattice SVGs (/glyph-XX.svg);
  foreground opacity=0.95 paths only (shadow layer and outer frame stripped).
  Kept SEPARATE from DMT_drawn so template orthogonality never contaminates human drawings!
- DMT_vector_13 (n=13): The 13 / 77 registry_glyphs entries that carry non-null timestamped stroke_data.

All bitmaps are standardized to 64x64 binary uint8 arrays with uniform ~3 px stroke thickness
and bounding-box normalization preserving aspect ratio with 15% margin.
"""

from __future__ import annotations

import json
import os
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation
from skimage.morphology import skeletonize

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
SYM_DIR = RAW / "community_symbols"
FONTS_DIR = Path(r"C:\Windows\Fonts")

CANVAS = 64
MARGIN = 0.15
STROKE_WIDTH = 3


def normalize_binary_glyph(arr: np.ndarray, size: int = CANVAS, margin: float = MARGIN) -> np.ndarray:
    """Crop tight bbox of foreground, resize preserving aspect ratio, center on size x size canvas."""
    ys, xs = np.where(arr > 0.5)
    if len(xs) == 0:
        return np.zeros((size, size), dtype=np.uint8)
    x0, x1 = xs.min(), xs.max() + 1
    y0, y1 = ys.min(), ys.max() + 1
    crop = arr[y0:y1, x0:x1]
    ch, cw = crop.shape
    target = max(1, int(round(size * (1.0 - 2.0 * margin))))
    scale = target / max(ch, cw)
    nh = max(1, int(round(ch * scale)))
    nw = max(1, int(round(cw * scale)))
    pil = Image.fromarray((crop * 255).astype(np.uint8), mode="L")
    resized = pil.resize((nw, nh), resample=Image.Resampling.BILINEAR)
    canvas = Image.new("L", (size, size), 0)
    ox = (size - nw) // 2
    oy = (size - nh) // 2
    canvas.paste(resized, (ox, oy))
    return (np.asarray(canvas, dtype=np.float32) > 96.0).astype(np.uint8)


def normalize_stroke_width_via_skeleton(raw_hi: np.ndarray) -> np.ndarray:
    """Normalize bbox to 64x64, skeletonize, and re-dilate with cross kernel (~3 px stroke)."""
    norm = normalize_binary_glyph(raw_hi.astype(np.float32))
    if norm.sum() == 0:
        return norm
    skel = skeletonize(norm.astype(bool))
    struct = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool)
    thick = binary_dilation(skel, structure=struct, iterations=1)
    return thick.astype(np.uint8)


def extract_png_foreground(path: Path) -> np.ndarray:
    """Extract binary foreground mask from community PNG with automatic polarity & alpha handling."""
    im = Image.open(path).convert("RGBA")
    arr = np.asarray(im, dtype=np.float32)
    alpha = arr[..., 3]
    rgb = arr[..., :3]
    gray = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]

    # Case 1: transparent background where alpha carries the strokes
    if alpha.min() < 200 and (alpha < 128).mean() > 0.50 and (alpha > 128).sum() > 20:
        mask = alpha > 128
    else:
        # Composite onto white if partially transparent
        if alpha.min() < 250:
            a_norm = alpha / 255.0
            gray = gray * a_norm + 255.0 * (1.0 - a_norm)
        border = np.concatenate([gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]])
        b_mean = float(np.median(border))
        if b_mean > 128.0:
            # Dark strokes on light background
            thr = min(205.0, max(110.0, b_mean - 45.0))
            mask = gray < thr
        else:
            # Bright strokes on dark background
            thr = max(65.0, min(190.0, b_mean + 45.0))
            mask = gray > thr

    # If tiny speckles on border exist (<0.1% margin strip), clear 2px outer border
    mask[:2, :] = False
    mask[-2:, :] = False
    mask[:, :2] = False
    mask[:, -2:] = False
    return mask.astype(np.uint8)


def parse_and_rasterize_site_svg(path: Path, size: int = 512) -> np.ndarray:
    """Parse programmatic site SVG (/glyph-XX.svg), keeping ONLY opacity=0.95 foreground paths."""
    txt = path.read_text(encoding="utf-8", errors="replace")
    root = ET.fromstring(txt)
    ns_strip = lambda t: t.split("}")[-1] if "}" in t else t

    target_paths = []
    for elem in root.iter():
        if ns_strip(elem.tag) == "g" and elem.attrib.get("opacity", "") in ("0.95", "1", "1.0"):
            for child in elem.iter():
                if ns_strip(child.tag) == "path" and child.attrib.get("d"):
                    target_paths.append(child.attrib["d"])
    # Fallback: pick last <g> with paths if opacity tag differs
    if not target_paths:
        groups = [e for e in root.iter() if ns_strip(e.tag) == "g"]
        if groups:
            for child in groups[-1].iter():
                if ns_strip(child.tag) == "path" and child.attrib.get("d"):
                    target_paths.append(child.attrib["d"])

    img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(img)
    for d_str in target_paths:
        tokens = re.findall(r"[MLml]|-?\d+(?:\.\d+)?", d_str)
        pts = []
        cmd = None
        i = 0
        while i < len(tokens):
            tk = tokens[i]
            if tk in ("M", "L", "m", "l"):
                cmd = tk
                i += 1
                if cmd in ("M", "m") and len(pts) >= 2:
                    draw.line(pts, fill=255, width=10, joint="curve")
                    pts = []
                continue
            if i + 1 < len(tokens):
                x, y = float(tokens[i]), float(tokens[i + 1])
                pts.append((x, y))
                i += 2
            else:
                break
        if len(pts) >= 2:
            draw.line(pts, fill=255, width=10, joint="curve")
            r = 5
            for x, y in (pts[0], pts[-1]):
                draw.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return (np.asarray(img, dtype=np.float32) > 96.0).astype(np.uint8)


def rasterize_stroke_data(stroke_data: list, hi: int = 256) -> np.ndarray:
    """Rasterize vector stroke_data (list of strokes of {x, y, t}) onto a normalized 64x64 binary bitmap."""
    pts_all = []
    strokes_xy = []
    for st in stroke_data or []:
        if not isinstance(st, list):
            continue
        sxy = [(float(p["x"]), float(p["y"])) for p in st if isinstance(p, dict) and "x" in p and "y" in p]
        if sxy:
            strokes_xy.append(sxy)
            pts_all.extend(sxy)
    if len(pts_all) < 2:
        return np.zeros((CANVAS, CANVAS), dtype=np.uint8)

    xs = np.array([p[0] for p in pts_all], dtype=np.float64)
    ys = np.array([p[1] for p in pts_all], dtype=np.float64)
    span = max(xs.max() - xs.min(), ys.max() - ys.min(), 1e-6)
    cx = 0.5 * (xs.min() + xs.max())
    cy = 0.5 * (ys.min() + ys.max())

    target = hi * (1.0 - 2.0 * MARGIN)
    width_hi = max(1, int(round(STROKE_WIDTH * (hi / CANVAS))))
    img = Image.new("L", (hi, hi), 0)
    draw = ImageDraw.Draw(img)

    for sxy in strokes_xy:
        mapped = [
            ((px - cx) / span * target + hi / 2.0, (py - cy) / span * target + hi / 2.0)
            for px, py in sxy
        ]
        if len(mapped) == 1:
            r = width_hi / 2.0
            x, y = mapped[0]
            draw.ellipse([x - r, y - r, x + r, y + r], fill=255)
        else:
            draw.line(mapped, fill=255, width=width_hi, joint="curve")
            r = width_hi / 2.0
            for x, y in (mapped[0], mapped[-1]):
                draw.ellipse([x - r, y - r, x + r, y + r], fill=255)

    return normalize_stroke_width_via_skeleton((np.asarray(img, dtype=np.float32) > 96.0).astype(np.uint8))


def find_font(candidates: list[str]) -> Path | None:
    existing = {f.lower(): FONTS_DIR / f for f in os.listdir(FONTS_DIR)}
    for c in candidates:
        if c.lower() in existing:
            return existing[c.lower()]
    return None


def render_char_raw(ch: str, font_path: Path, font_size: int = 128, box: int = 192) -> np.ndarray:
    font = ImageFont.truetype(str(font_path), font_size)
    img = Image.new("L", (box, box), 0)
    draw = ImageDraw.Draw(img)
    try:
        bbox = draw.textbbox((0, 0), ch, font=font)
    except Exception:
        return np.zeros((box, box), dtype=np.uint8)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if w <= 0 or h <= 0:
        return np.zeros((box, box), dtype=np.uint8)
    draw.text(((box - w) / 2.0 - bbox[0], (box - h) / 2.0 - bbox[1]), ch, fill=255, font=font)
    return (np.asarray(img, dtype=np.float32) > 96.0).astype(np.uint8)


def render_script_set(label: str, chars: list[str], font_candidates: list[str], reject_notdef: bool = True):
    fpath = find_font(font_candidates)
    if fpath is None:
        print(f"  WARN {label}: no font found among {font_candidates}")
        return [], [], ""

    notdef_sigs = []
    if reject_notdef:
        for probe in ("\uFFFF", "\U000F0F0F", "\u0378"):
            raw = render_char_raw(probe, fpath)
            if raw.sum() > 0:
                notdef_sigs.append(normalize_binary_glyph(raw.astype(np.float32)))

    bitmaps, kept = [], []
    for ch in chars:
        raw = render_char_raw(ch, fpath)
        if raw.sum() < 20:
            continue
        norm_check = normalize_binary_glyph(raw.astype(np.float32))
        if norm_check.sum() < 15:
            continue
        if any(
            (np.logical_and(norm_check, nd).sum() / max(1, np.logical_or(norm_check, nd).sum())) > 0.92
            for nd in notdef_sigs
        ):
            continue
        matched = normalize_stroke_width_via_skeleton(raw)
        if matched.sum() < 10:
            continue
        bitmaps.append(matched)
        kept.append(ch)

    if len(bitmaps) >= 5:
        cnt = Counter(b.tobytes() for b in bitmaps)
        most_sig, most_n = cnt.most_common(1)[0]
        if most_n >= 4 and most_n / len(bitmaps) > 0.25:
            new_b, new_k = zip(*[(b, k) for b, k in zip(bitmaps, kept) if b.tobytes() != most_sig])
            print(f"  [{label}] Dropped {most_n} repeated tofu-box bitmaps")
            bitmaps, kept = list(new_b), list(new_k)

    print(f"  [{label}] font={fpath.name} | requested={len(chars)} | kept={len(bitmaps)}")
    return bitmaps, kept, fpath.name


def generate_random_strokes(stroke_counts: list[int], n: int = 100, seed: int = 2026) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    probs = np.array([c for c in stroke_counts if c >= 1], dtype=np.float64)
    if len(probs) == 0:
        probs = np.array([2, 3, 4, 5], dtype=np.float64)
    out = []
    for _ in range(n):
        k = int(rng.choice(probs))
        strokes = []
        for _s in range(k):
            n_seg = int(rng.integers(2, 5))
            x, y = rng.uniform(0.15, 0.85, size=2)
            pts = [{"x": float(x), "y": float(y), "t": 0}]
            for j in range(1, n_seg):
                ang = rng.uniform(0, 2 * np.pi)
                step = rng.uniform(0.12, 0.42)
                x = np.clip(x + step * np.cos(ang), 0.05, 0.95)
                y = np.clip(y + step * np.sin(ang), 0.05, 0.95)
                pts.append({"x": float(x), "y": float(y), "t": j})
            strokes.append(pts)
        bm = rasterize_stroke_data(strokes, hi=256)
        if bm.sum() >= 15:
            out.append(bm)
    return out


def main() -> None:
    dmt_json = json.loads((RAW / "dmtcode_v4.2.json").read_text(encoding="utf-8"))
    sym_df = pd.read_csv(PROC / "symbols_metadata.csv")

    # 1. Load & normalize 73 human-drawn community PNGs AND 21 separate programmatic site SVGs
    drawn_bms, drawn_meta = [], []
    svg_bms, svg_meta = [], []
    skipped_png = 0

    for _, row in sym_df.iterrows():
        rel_img = str(row.get("local_image") or "")
        if not rel_img:
            continue
        p = ROOT / rel_img
        if not p.exists():
            continue

        pe = str(row.get("prior_exposure") or "").strip().lower()
        ce = str(row.get("catalog_exposure_before_submission") or "").strip().lower()
        if pe == "naive" or ce == "priming_none":
            pg = "naive"
        elif pe == "exposed" or (ce and ce not in ("nan", "none", "")):
            pg = "exposed"
        else:
            pg = "unknown"

        rec_meta = {
            "id": str(row["id"]),
            "source_method": str(row.get("source_method") or "not_stated"),
            "wavelength": str(row.get("wavelength") or "not_stated"),
            "prior_exposure": pe if pe and pe != "nan" else "missing",
            "catalog_exposure": ce if ce and ce != "nan" else "missing",
            "priming_group": pg,
            "is_sober_baseline": bool(row.get("is_sober_baseline")),
            "recognized_count": int(row.get("recognized_count") or 0),
            "not_a_match_count": int(row.get("not_a_match_count") or 0),
            "upvote_count": int(row.get("upvote_count") or 0),
            "tags": str(row.get("tags") or ""),
            "image_type": str(row.get("image_type") or ""),
            "description": str(row.get("description") or "")[:180],
        }

        if p.suffix.lower() == ".svg":
            raw = parse_and_rasterize_site_svg(p)
            bm = normalize_stroke_width_via_skeleton(raw)
            if bm.sum() >= 10:
                svg_bms.append(bm)
                svg_meta.append(rec_meta)
        else:
            raw = extract_png_foreground(p)
            if raw.sum() < 40:
                skipped_png += 1
                continue
            bm = normalize_stroke_width_via_skeleton(raw)
            if bm.sum() < 12:
                skipped_png += 1
                continue
            drawn_bms.append(bm)
            drawn_meta.append(rec_meta)

    print(f"  [DMT_drawn PNGs] kept={len(drawn_bms)} (skipped={skipped_png})")
    print(f"  [DMT_site_svgs]  kept={len(svg_bms)} (kept strictly SEPARATE from human drawings)")
    if len(drawn_bms) < 60:
        raise RuntimeError(f"Expected >= 60 usable community PNGs, got {len(drawn_bms)}")

    # 2. Rasterize the 13 non-null vector registry_glyphs
    vec_bms, vec_meta, stroke_counts = [], [], []
    for g in dmt_json.get("registry_glyphs", []):
        sd = g.get("stroke_data")
        if not sd:
            continue
        bm = rasterize_stroke_data(sd)
        if bm.sum() < 10:
            continue
        pts = [p for st in sd if isinstance(st, list) for p in st if isinstance(p, dict) and p.get("t") is not None]
        ts = [float(p["t"]) for p in pts]
        dur = (max(ts) - min(ts)) if len(ts) >= 2 else 0.0
        nst = sum(1 for st in sd if isinstance(st, list) and len(st) >= 1)
        stroke_counts.append(nst)
        vec_bms.append(bm)
        vec_meta.append({
            "id": str(g["id"]),
            "source": str(g.get("source") or "unknown"),
            "prior_exposure": g.get("prior_exposure"),
            "catalog_exposure": g.get("catalog_exposure_before_submission"),
            "is_sober_baseline": bool(g.get("is_sober_baseline")),
            "num_strokes": int(nst),
            "duration_ms": round(float(dur), 1),
        })
    print(f"  [DMT_vector_13]  kept={len(vec_bms)} / {len(dmt_json.get('registry_glyphs', []))} registry_glyphs")

    # 3. Unicode writing systems & math notation
    katakana_chars = list("アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン")
    hebrew_chars = [chr(c) for c in range(0x05D0, 0x05EB)]
    latin_chars = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    math_chars = list("∀∃∅∇∈∉∑∏√∞∫∬≈≠≡≤≥⊂⊃⊆⊇⊕⊗⊥⊤⊢⊨∧∨¬⇒⇔ΔΣΩλμψφπ∂")
    greek_chars = list("ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ")
    runic_chars = [chr(c) for c in range(0x16A0, 0x16D0)]
    phoenician_chars = [chr(c) for c in range(0x10900, 0x10916)]

    kata_bm, kata_ch, kata_font = render_script_set("Katakana", katakana_chars, ["YuGothR.ttc", "YuGothM.ttc", "msgothic.ttc", "meiryo.ttc"])
    heb_bm, heb_ch, heb_font = render_script_set("Hebrew", hebrew_chars, ["arial.ttf", "david.ttf", "calibri.ttf"])
    lat_bm, lat_ch, lat_font = render_script_set("Latin", latin_chars, ["arial.ttf", "calibri.ttf"])
    math_bm, math_ch, math_font = render_script_set("Math_Ops", math_chars, ["seguisym.ttf", "cambria.ttc", "arial.ttf"])
    greek_bm, greek_ch, greek_font = render_script_set("Greek", greek_chars, ["arial.ttf", "cambria.ttc"])
    runic_bm, runic_ch, runic_font = render_script_set("Runic", runic_chars, ["seguisym.ttf"])
    phoen_bm, phoen_ch, phoen_font = render_script_set("Phoenician", phoenician_chars, ["seguisym.ttf"])
    ph_name = "Phoenician"
    if len(phoen_bm) == 0:
        aramaic_chars = [chr(c) for c in range(0x10840, 0x10856)]
        phoen_bm, phoen_ch, phoen_font = render_script_set("Aramaic", aramaic_chars, ["seguisym.ttf"])
        ph_name = "Aramaic"

    # 4. Random-stroke null controls
    rand_bm = generate_random_strokes(stroke_counts or [2, 3, 4, 5], n=100, seed=2026)
    print(f"  [Random_Strokes] generated={len(rand_bm)}")

    arrays = {
        "DMT_drawn": np.stack(drawn_bms, axis=0),
        "DMT_site_svgs": np.stack(svg_bms, axis=0),
        "DMT_vector_13": np.stack(vec_bms, axis=0) if vec_bms else np.zeros((0, CANVAS, CANVAS), np.uint8),
        "Katakana": np.stack(kata_bm, axis=0),
        "Hebrew": np.stack(heb_bm, axis=0),
        "Latin": np.stack(lat_bm, axis=0),
        "Math_Ops": np.stack(math_bm, axis=0),
        "Greek": np.stack(greek_bm, axis=0),
        "Random_Strokes": np.stack(rand_bm, axis=0),
    }
    if runic_bm:
        arrays["Runic"] = np.stack(runic_bm, axis=0)
    if phoen_bm:
        arrays[ph_name] = np.stack(phoen_bm, axis=0)

    np.savez_compressed(PROC / "benchmarks.npz", **arrays)

    meta = {
        "canvas": CANVAS,
        "margin": MARGIN,
        "stroke_width": STROKE_WIDTH,
        "counts": {k: int(v.shape[0]) for k, v in arrays.items()},
        "fonts": {
            "Katakana": kata_font,
            "Hebrew": heb_font,
            "Latin": lat_font,
            "Math_Ops": math_font,
            "Greek": greek_font,
            "Runic": runic_font,
            ph_name: phoen_font,
        },
        "labels": {
            "Katakana": kata_ch,
            "Hebrew": heb_ch,
            "Latin": lat_ch,
            "Math_Ops": math_ch,
            "Greek": greek_ch,
            "Runic": runic_ch,
            ph_name: phoen_ch,
        },
        "dmt_drawn_meta": drawn_meta,
        "dmt_site_svg_meta": svg_meta,
        "dmt_vector_13_meta": vec_meta,
    }
    (PROC / "benchmarks_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Saved benchmarks.npz & benchmarks_meta.json")
    print("Counts:", meta["counts"])


if __name__ == "__main__":
    main()
