"""Step 2: Ingest and archive primary open-source datasets, papers, and metadata."""

from __future__ import annotations

import base64
import csv
import hashlib
import json
import os
import re
import ssl
import urllib.error
import urllib.request
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
SYM_DIR = RAW / "community_symbols"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    )
}


def fetch_bytes(url: str, timeout: int = 25) -> tuple[bytes, dict]:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(), dict(resp.headers)


def safe_str(val) -> str:
    if val is None:
        return ""
    if isinstance(val, (list, tuple)):
        return "; ".join(str(x) for x in val)
    if isinstance(val, dict):
        return json.dumps(val, ensure_ascii=False)
    return str(val)


def extract_year(item: dict) -> int | None:
    for key in ("source_date", "issue_date", "created_at", "published_at", "date"):
        val = str(item.get(key) or "")
        m = re.search(r"\b(19\d{2}|20\d{2})\b", val)
        if m:
            yr = int(m.group(1))
            if 1900 <= yr <= 2030:
                return yr
    return None


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    SYM_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Fetch dmtcode.com/data.json (v4.2, CC-BY-4.0)
    dmt_path = RAW / "dmtcode_v4.2.json"
    print("[1/4] Fetching https://dmtcode.com/data.json ...")
    raw_bytes, hdrs = fetch_bytes("https://dmtcode.com/data.json", timeout=45)
    dmt_path.write_bytes(raw_bytes)
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    print(f"  Saved {len(raw_bytes):,} bytes | sha256={sha256[:16]}...")

    data = json.loads(raw_bytes.decode("utf-8"))
    print(f"  Version={data.get('version')} | dateModified={data.get('dateModified')}")
    print(f"  Counts={data.get('counts')}")

    items = data.get("items", [])
    symbols = data.get("symbols", [])
    glyphs = data.get("registry_glyphs", [])
    theories = data.get("theories", [])
    events = data.get("events", [])
    articles = data.get("articles", [])

    # Save small metadata snapshot of theories/events/articles counts
    (RAW / "dmtcode_ingest_receipt.json").write_text(
        json.dumps(
            {
                "url": "https://dmtcode.com/data.json",
                "version": data.get("version"),
                "dateModified": data.get("dateModified"),
                "license": data.get("license"),
                "sha256": sha256,
                "bytes": len(raw_bytes),
                "counts": data.get("counts"),
                "actual_lengths": {
                    "items": len(items),
                    "symbols": len(symbols),
                    "registry_glyphs": len(glyphs),
                    "theories": len(theories),
                    "events": len(events),
                    "articles": len(articles),
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 1a. Parse trials (Trial + Experiment or report)
    trial_types = {"Trial", "Experiment or report"}
    trial_items = [x for x in items if x.get("content_type") in trial_types]
    trial_fields = [
        "id", "content_type", "title", "year", "source_date", "compounds",
        "topic", "authority_type", "people", "relation_to_core_question",
        "publication_status", "has_full_text", "wavelength_flag", "outcome_signal",
        "url", "doi", "summary_snippet"
    ]
    with (PROC / "trials_parsed.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=trial_fields)
        w.writeheader()
        for it in trial_items:
            blob = json.dumps(it, ensure_ascii=False).lower()
            wl = ""
            if "650" in blob or "red laser" in blob:
                wl = "650nm_red"
            elif "532" in blob or "green laser" in blob:
                wl = "532nm_green"
            elif "405" in blob or "blue laser" in blob or "violet" in blob:
                wl = "blue_violet"
            elif "ambient" in blob or "sunlight" in blob:
                wl = "ambient"
            elif "closed eye" in blob or "closed-eye" in blob:
                wl = "closed_eye"
            elif "laser" in blob:
                wl = "laser_unspecified"

            # Heuristic outcome classification strictly from text
            outcome = "unknown"
            rel = str(it.get("relation_to_core_question") or "").lower()
            if any(k in blob for k in ["null", "no code", "did not see", "didn't see", "no symbols", "failed to", "negative report", "sober baseline"]):
                outcome = "null_or_negative"
            elif any(k in blob for k in ["saw code", "observed code", "symbols", "katakana", "glyph", "characters", "positive", "confirmed", "replicated"]):
                outcome = "positive_report"
            elif any(k in blob for k in ["partial", "unclear", "ambiguous", "mixed", "inconclusive"]):
                outcome = "inconclusive"

            text_snip = ""
            for k in ("summary", "description", "abstract", "notes", "excerpt", "full_text"):
                if it.get(k):
                    text_snip = str(it[k]).replace("\n", " ")[:300]
                    break

            w.writerow({
                "id": it.get("id", ""),
                "content_type": it.get("content_type", ""),
                "title": it.get("title", ""),
                "year": extract_year(it) or "",
                "source_date": it.get("source_date", ""),
                "compounds": safe_str(it.get("compounds")),
                "topic": safe_str(it.get("topic")),
                "authority_type": safe_str(it.get("authority_type")),
                "people": safe_str(it.get("people")),
                "relation_to_core_question": rel[:200],
                "publication_status": safe_str(it.get("publication_status")),
                "has_full_text": bool(it.get("has_full_text")),
                "wavelength_flag": wl,
                "outcome_signal": outcome,
                "url": it.get("url", ""),
                "doi": it.get("doi", ""),
                "summary_snippet": text_snip,
            })
    print(f"  Wrote trials_parsed.csv (n={len(trial_items)})")

    # 1b. Parse bibliography (everything not Symbol/Trial/Experiment/Article)
    non_bib = {"Symbol", "Trial", "Experiment or report", "Article"}
    bib_items = [x for x in items if x.get("content_type") not in non_bib]
    keywords = [
        "laser", "katakana", "code", "glyph", "visible language", "speckle",
        "form constant", "vwfa", "5-meo", "ketamine", "diffraction",
        "simulation", "entoptic", "kluver", "klüver", "bressloff"
    ]
    bib_fields = [
        "id", "content_type", "title", "year", "era", "source_date",
        "compounds", "topic", "authority_type", "people", "has_full_text",
        "doi", "url"
    ] + [f"kw_{k.replace(' ', '_').replace('-', '_')}" for k in keywords]
    with (PROC / "bibliography_parsed.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=bib_fields)
        w.writeheader()
        for it in bib_items:
            yr = extract_year(it)
            era = "unknown"
            if yr is not None:
                era = "pre_2020" if yr < 2020 else "post_2020"
            # Search ONLY semantic content fields (exclude URLs/page_urls containing 'dmtcode.com'!)
            text_fields = []
            for tk in ("title", "topic", "summary", "description", "abstract", "notes", "excerpt", "full_text"):
                v = it.get(tk)
                if v:
                    text_fields.append(safe_str(v))
            blob = " ".join(text_fields).lower()
            row = {
                "id": it.get("id", ""),
                "content_type": it.get("content_type", ""),
                "title": it.get("title", ""),
                "year": yr or "",
                "era": era,
                "source_date": it.get("source_date", ""),
                "compounds": safe_str(it.get("compounds")),
                "topic": safe_str(it.get("topic")),
                "authority_type": safe_str(it.get("authority_type")),
                "people": safe_str(it.get("people")),
                "has_full_text": bool(it.get("has_full_text")),
                "doi": it.get("doi", ""),
                "url": it.get("url", ""),
            }
            for k in keywords:
                pat = r"\b" + re.escape(k) + r"\b"
                row[f"kw_{k.replace(' ', '_').replace('-', '_')}"] = int(bool(re.search(pat, blob)))
            w.writerow(row)
    print(f"  Wrote bibliography_parsed.csv (n={len(bib_items)})")

    # 1c. Parse community symbols (n=94) + download/decode images
    sym_fields = [
        "id", "description", "tags", "source_method", "wavelength",
        "prior_exposure", "catalog_exposure_before_submission",
        "is_sober_baseline", "is_null_report", "time_since_observation",
        "recognized_count", "not_a_match_count", "upvote_count",
        "evidence_status", "moderation_status", "created_at",
        "image_type", "local_image", "other_method_text"
    ]
    dl_ok = 0
    dl_fail = 0
    svg_count = 0
    with (PROC / "symbols_metadata.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sym_fields)
        w.writeheader()
        for s in symbols:
            sid = str(s.get("id", ""))
            iu = str(s.get("image_url") or "")
            img_type = "none"
            local_img = ""
            if iu.startswith("data:image/png;base64,"):
                img_type = "base64_png"
                try:
                    b = base64.b64decode(iu.split(",", 1)[1])
                    p = SYM_DIR / f"{sid[:12]}.png"
                    p.write_bytes(b)
                    local_img = str(p.relative_to(ROOT))
                    dl_ok += 1
                except Exception:
                    dl_fail += 1
            elif iu.startswith("http"):
                ext = ".png"
                if ".svg" in iu.lower():
                    ext = ".svg"
                    img_type = "remote_svg"
                elif ".jpg" in iu.lower() or ".jpeg" in iu.lower():
                    ext = ".jpg"
                    img_type = "remote_jpg"
                else:
                    img_type = "remote_png"
                p = SYM_DIR / f"{sid[:12]}{ext}"
                if not p.exists():
                    try:
                        b, _ = fetch_bytes(iu, timeout=12)
                        p.write_bytes(b)
                        local_img = str(p.relative_to(ROOT))
                        dl_ok += 1
                    except Exception:
                        dl_fail += 1
                else:
                    local_img = str(p.relative_to(ROOT))
                    dl_ok += 1
            elif iu.endswith(".svg"):
                img_type = "relative_svg"
                svg_count += 1
                try:
                    b, _ = fetch_bytes("https://dmtcode.com" + iu, timeout=10)
                    p = SYM_DIR / f"{sid[:12]}.svg"
                    p.write_bytes(b)
                    local_img = str(p.relative_to(ROOT))
                except Exception:
                    pass

            w.writerow({
                "id": sid,
                "description": str(s.get("description") or "").replace("\n", " "),
                "tags": safe_str(s.get("tags")),
                "source_method": s.get("source_method", ""),
                "wavelength": s.get("wavelength", ""),
                "prior_exposure": "" if s.get("prior_exposure") is None else str(s.get("prior_exposure")),
                "catalog_exposure_before_submission": "" if s.get("catalog_exposure_before_submission") is None else str(s.get("catalog_exposure_before_submission")),
                "is_sober_baseline": bool(s.get("is_sober_baseline")),
                "is_null_report": bool(s.get("is_null_report")),
                "time_since_observation": s.get("time_since_observation") or "",
                "recognized_count": int(s.get("recognized_count") or 0),
                "not_a_match_count": int(s.get("not_a_match_count") or 0),
                "upvote_count": int(s.get("upvote_count") or 0),
                "evidence_status": s.get("evidence_status", ""),
                "moderation_status": s.get("moderation_status", ""),
                "created_at": s.get("created_at", ""),
                "image_type": img_type,
                "local_image": local_img,
                "other_method_text": str(s.get("other_method_text") or "").replace("\n", " "),
            })
    print(f"  Wrote symbols_metadata.csv (n={len(symbols)}) | images_ok={dl_ok} fail={dl_fail} rel_svg={svg_count}")

    # 1d. Parse vector registry_glyphs (n=77)
    rg_fields = [
        "id", "source", "created_at", "prior_exposure",
        "catalog_exposure_before_submission", "priming_group",
        "is_sober_baseline", "is_null_report", "capture_route",
        "time_since_observation", "other_method_text",
        "num_strokes", "num_points", "duration_ms",
        "bbox_w", "bbox_h", "aspect_ratio", "usable_vector"
    ]
    usable_count = 0
    with (PROC / "registry_glyphs_metadata.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rg_fields)
        w.writeheader()
        for g in glyphs:
            sd = g.get("stroke_data") or []
            pts = []
            ts = []
            valid_strokes = 0
            for st in sd:
                if isinstance(st, list) and len(st) >= 1:
                    spts = [(float(p["x"]), float(p["y"])) for p in st if isinstance(p, dict) and "x" in p and "y" in p]
                    if spts:
                        valid_strokes += 1
                        pts.extend(spts)
                        ts.extend([float(p["t"]) for p in st if isinstance(p, dict) and p.get("t") is not None])
            if pts:
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                bw = max(xs) - min(xs)
                bh = max(ys) - min(ys)
                ar = bw / bh if bh > 1e-6 else 0.0
                dur = (max(ts) - min(ts)) if len(ts) >= 2 else 0.0
                usable = len(pts) >= 2 and (bw > 1e-4 or bh > 1e-4)
            else:
                bw = bh = ar = dur = 0.0
                usable = False
            if usable:
                usable_count += 1

            pe = g.get("prior_exposure")
            ce = g.get("catalog_exposure_before_submission")
            if pe is False and ce == "priming_none":
                pg = "naive"
            elif pe is True or (ce is not None and ce != "priming_none"):
                pg = "primed"
            else:
                pg = "unknown"

            w.writerow({
                "id": g.get("id", ""),
                "source": g.get("source", ""),
                "created_at": g.get("created_at", ""),
                "prior_exposure": "" if pe is None else str(pe),
                "catalog_exposure_before_submission": "" if ce is None else str(ce),
                "priming_group": pg,
                "is_sober_baseline": bool(g.get("is_sober_baseline")),
                "is_null_report": bool(g.get("is_null_report")),
                "capture_route": g.get("capture_route") or "",
                "time_since_observation": g.get("time_since_observation") or "",
                "other_method_text": str(g.get("other_method_text") or "").replace("\n", " "),
                "num_strokes": valid_strokes,
                "num_points": len(pts),
                "duration_ms": round(dur, 1),
                "bbox_w": round(bw, 5),
                "bbox_h": round(bh, 5),
                "aspect_ratio": round(ar, 4),
                "usable_vector": usable,
            })
    print(f"  Wrote registry_glyphs_metadata.csv (n={len(glyphs)}, usable_vector={usable_count})")

    # 2. Download Danny Goler IPI Letters 2025 PDF
    print("[2/4] Fetching IPI Letters (2025) pilot paper ...")
    pdf_path = RAW / "goler_2025_ipi_letters.pdf"
    txt_path = RAW / "goler_2025_ipi_letters.txt"
    ipi_status = {}
    for url in [
        "https://ipipublishing.org/index.php/ipil/article/download/158/300",
        "https://ipipublishing.org/index.php/ipil/article/view/158/300",
    ]:
        try:
            b, h = fetch_bytes(url, timeout=25)
            if b[:4] == b"%PDF":
                pdf_path.write_bytes(b)
                reader = PdfReader(str(pdf_path))
                pages_txt = [pg.extract_text() or "" for pg in reader.pages]
                full_txt = "\n\n".join(
                    f"--- PAGE {i+1} ---\n{t}" for i, t in enumerate(pages_txt)
                )
                txt_path.write_text(full_txt, encoding="utf-8")
                ipi_status = {
                    "status": "downloaded_pdf",
                    "url": url,
                    "bytes": len(b),
                    "pages": len(reader.pages),
                    "chars": len(full_txt),
                }
                print(f"  PDF OK: {len(b):,} bytes, {len(reader.pages)} pages, {len(full_txt):,} chars")
                break
            else:
                # Try extracting download link from HTML
                html = b.decode("utf-8", errors="replace")
                m = re.search(r'href="(https://ipipublishing\.org/index\.php/ipil/article/download/158/[^"]+)"', html)
                if m:
                    b2, _ = fetch_bytes(m.group(1), timeout=25)
                    if b2[:4] == b"%PDF":
                        pdf_path.write_bytes(b2)
                        reader = PdfReader(str(pdf_path))
                        pages_txt = [pg.extract_text() or "" for pg in reader.pages]
                        full_txt = "\n\n".join(
                            f"--- PAGE {i+1} ---\n{t}" for i, t in enumerate(pages_txt)
                        )
                        txt_path.write_text(full_txt, encoding="utf-8")
                        ipi_status = {
                            "status": "downloaded_pdf",
                            "url": m.group(1),
                            "bytes": len(b2),
                            "pages": len(reader.pages),
                            "chars": len(full_txt),
                        }
                        print(f"  PDF OK (via link): {len(b2):,} bytes, {len(reader.pages)} pages")
                        break
                ipi_status = {"status": "non_pdf_response", "url": url, "head": html[:200]}
        except Exception as e:
            ipi_status = {"status": "error", "url": url, "error": str(e)}
            print(f"  WARN {url}: {e}")

    # Also capture abstract/metadata from article view page
    try:
        vb_html, _ = fetch_bytes("https://ipipublishing.org/index.php/ipil/article/view/158", timeout=15)
        html = vb_html.decode("utf-8", errors="replace")
        sec = re.findall(r'<meta[^>]+name="(citation_[^"]+)"[^>]+content="([^"]*)"', html)
        ipi_status["meta_tags"] = {k: v for k, v in sec}
    except Exception as e:
        ipi_status["view_error"] = str(e)
    (RAW / "ipi_letters_status.json").write_text(json.dumps(ipi_status, indent=2), encoding="utf-8")

    # 3. Archive veilbreak.ai and codeofreality.org public metadata
    print("[3/4] Archiving veilbreak.ai & codeofreality.org public metadata ...")
    site_meta = {}
    for label, u in [
        ("codeofreality_home", "https://codeofreality.org"),
        ("veilbreak_home", "https://veilbreak.ai"),
        ("veilbreak_experiments", "https://veilbreak.ai/experiments"),
        ("veilbreak_api_access", "https://veilbreak.ai/api-access"),
        ("veilbreak_api_experiments", "https://veilbreak.ai/api/experiments"),
    ]:
        try:
            b, h = fetch_bytes(u, timeout=15)
            txt = b.decode("utf-8", errors="replace")
            title_m = re.findall(r"<title[^>]*>(.*?)</title>", txt, re.I | re.S)
            clean_txt = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", txt, flags=re.I | re.S)
            clean_txt = re.sub(r"\s+", " ", clean_txt).strip()
            site_meta[label] = {
                "url": u,
                "status": 200,
                "bytes": len(b),
                "title": title_m[0].strip() if title_m else "",
                "text_excerpt": clean_txt[:2000],
            }
            print(f"  OK 200 {label} ({len(b):,} bytes)")
        except urllib.error.HTTPError as e:
            site_meta[label] = {"url": u, "status": e.code, "error": str(e)}
            print(f"  HTTP {e.code} {label}")
        except Exception as e:
            site_meta[label] = {"url": u, "status": None, "error": str(e)}
            print(f"  ERR {label}: {e}")

    (RAW / "veilbreak_meta.json").write_text(json.dumps(site_meta, indent=2, ensure_ascii=False), encoding="utf-8")

    # 4. Summarize quick sanity stats (note: only 13/77 registry_glyphs carry stroke_data;
    # primary morphological corpus uses the 73 human-drawn community PNGs + 21 separate site SVGs)
    print("[4/4] Ingestion complete.")
    print(f"  trials={len(trial_items)} | bibliography={len(bib_items)} | symbols={len(symbols)} (png/dl={dl_ok}, site_svg={svg_count}) | registry_glyphs={len(glyphs)} (vector_stroke_data={usable_count})")
    if dl_ok + svg_count < 60:
        raise RuntimeError(f"Too few downloaded community symbol images: {dl_ok + svg_count}")


if __name__ == "__main__":
    main()
