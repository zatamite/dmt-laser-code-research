# Phase 2 Pre-Registered Blinded Experimental Protocol

**Purpose:** Fix the fatal methodological confounds found in Danny Goler's *IPI Letters* (2025) pilot note and the unpublished Apple Vision Pro + 6-symbol radial-menu prototype described on *Shawn Ryan Show* #320 (`R0BDoAH1cQs`). Every parameter below is designed so the outcome **cleanly separates** H0 (priming/selection), H1a (laser speckle + V1/VWFA contour-junction capture), H1b (innate biological mind-language / shared discrete symbols), H2 (cortical/mathematical geometric invariants), and H3 (external information-bearing code).

---

## 1. Why Existing Protocols Fail to Decide Anything

| Flaw in Pilot / Vision Pro Prototype | Consequence | Fix in Phase 2 |
| --- | --- | --- |
| **Forced-choice 6-symbol radial menu** (`SRS #320`, `04:21–06:00`) | Anchors responses onto 6 researcher-chosen shapes; destroys null/novel discovery | **Freehand vector trace** (gaze/pinch or stylus canvas with timestamped `(x, y, t)`) + explicit `"no symbols seen"` button |
| **No participant priming stratification** | Community corpus shows significantly tighter convergence among exposed vs. naive drawings (`p = 0.001`) | **Pre-enrollment screening** into strictly **Unprimed Naive** (never saw TikTok/SRS/dmtcode) vs. **Exposed** cohorts |
| **No negative / null reporting denominator** | `dmtcode.com` v4.2 has **`0 / 94`** null reports logged | **Pre-registered mandatory logging** of every session including zero-symbol and incomplete trials |
| **Live diffused wall laser only** | Confounds optical speckle, surface roughness, subsurface skin scattering (650 nm penetrates skin 2–4 mm), and live head parallax | **2D OLED VR display** with 5 within-subject blinded static image arms |
| **No positive calibration control** | Cannot distinguish "subject sees no code" from "subject is too impaired to click accurately" | **Embedded faint calibration glyphs** at known pixel coordinates |
| **No spatial permutation null** | Raw "two people saw a symbol near the top" lacks false-positive rate | **10,000-iteration spatial & shape permutation test**, pre-registered α = 0.001 |

---

## 2. Five Within-Subject Blinded Stimulus Arms (Static 2D OLED / VR)

All arms are matched to identical mean luminance, angular subtense (e.g., 30° × 12° horizontal band), viewing distance, and display color channel (650 nm equivalent narrowband red vs. grayscale luminance-matched control block). Order randomized and **double-blinded** (experimenter administering the prompt does not know which arm is active).

1. **Arm A — Real 650 nm Laser Speckle Photograph:** Uncompressed 16-bit RAW photograph of a real <1 mW Class 2 diffused 650 nm laser band on matte white drywall (no compression ringing, exact native sensor MTF).
2. **Arm B — Phase-Scrambled Power-Spectrum Control:** Exact 2D Fourier amplitude spectrum of Arm A paired with randomized Fourier phases (identical spatial frequencies and contrast distribution, zero local physical contour phase structure).
   - *Diagnostic test:* If real physical information exists in the photograph (H3), Arm A >> Arm B. If **any** high-contrast micro-texture matching V1 spatial frequency works (H1a), Arm A ≈ Arm B.
3. **Arm C — Synthetic Goodman FFT Speckle:** Purely computer-generated fully developed coherent speckle (`C = 1.00`, matched pupil aperture D / (λz) grain size to Arm A).
   - *Diagnostic test:* If pure math speckle produces identical symbol reports to a real laser photo, the phenomenon requires zero physical wall or quantum interaction.
4. **Arm D — Incoherent Smooth Wall Control:** Luminance-matched photograph of a non-coherent red LED diffused bar on the same wall (`C ≈ 0.001–0.01`).
   - *Diagnostic test:* Tests whether coherent high-contrast speckle is necessary (H1a predicts Arm D << Arms A/B/C).
5. **Arm E — Positive Calibration Control:** Arm D overlaid with 3 faint, low-contrast ground-truth geometric glyphs at known randomized coordinates (e.g., luminance contrast just above perceptual threshold).
   - *Diagnostic test:* Quantifies each participant's true motor-reporting spatial error (σ_px) and recall rate *while in the altered state*, preventing false negatives from motor/attentional impairment.

**Optional Arm F (Real-World Physics Check):** Same physical laser band projected through a **rotating diffuser** (time-averaging speckle contrast down to C < 0.05) vs. **stationary diffuser** (`C ≈ 1.0`). Directly falsifies or confirms whether coherent speckle is the physical carrier vs. raw wavelength alone.

---

## 3. Session Procedure & Data Capture (Mandatory Open Schema)

- **Cohorts:** Target minimum `N = 30` strictly **unprimed naive** participants (powered at >80% to detect medium spatial-concordance effect d ≥ 0.55 at α = 0.001 after permutation correction) + separate `N = 30` exposed comparator cohort.
- **Regulatory / Safety Gate:** Must be conducted strictly under **IRB/ethics approval** in a jurisdiction where supervised N,N-DMT administration is legally authorized, with screened healthy volunteers and medical oversight. Zero live lasers above Class 1/2 (<1 mW) aimed near eyes.
- **Response Capture (per trial):**
  - Timestamped gaze fixation + head pose matrix (continuous 60–90 Hz).
  - User-initiated `"mark symbol"` trigger -> logs ROI `(x, y, w, h)` in stimulus pixel coordinates + ±5 s synchronized 64-channel EEG epoch.
  - Immediate post-trial **freehand vector canvas** (`stroke_data`: `[{x, y, t}, ...]`) drawn **before** seeing any symbol catalog or other participants' outputs.
  - Explicit **binary null checkbox**: `"No discrete symbol/code seen in this stimulus window."`
  - Optional **multi-glyph sequence strip** (left-to-right ordered slots) ONLY if the participant spontaneously reports seeing adjacent characters — enabling genuine Shannon bigram entropy H(X_t | X_{t-1}) and Zipf-slope testing!
- **All outputs published raw (CC-BY-4.0)** in a pre-registered repository (OSF / Zenodo), including every null, aborted, and baseline sober session.

---

## 4. Pre-Registered Primary Endpoints & Exact Falsification Rules

1. **Spatial Coordinate Concordance (Tests H3 & H1b):**
   - For every pair of distinct unprimed naive observers viewing the *same* frozen Arm A image, compute mean nearest-neighbor Euclidean distance between marked symbol centroids (normalized by each observer's Arm E calibration error σ_px).
   - Compare against **10,000 random spatial permutations** of observer ROI labels within the active stimulus mask.
   - **Pass threshold:** `p < 0.001` AND effect size ≥ 2× calibration noise.
2. **Vector-Shape Concordance at Matched Coordinates (Tests H3 — "Same Symbol, Same Spot"):**
   - Among spatially co-located marks (distance ≤ 2σ_px across observers), compute rotation-sensitive AND rotation-invariant symmetric Chamfer + DINOv2 cosine similarity.
   - Compare against **shuffled-coordinate pairs** (marks drawn by Observer A at spot 1 vs. Observer B at spot 2).
   - **Critical test for H3:** Co-located pairs MUST beat non-co-located pairs (`p < 0.001`, Holm-Bonferroni corrected). If marks appear everywhere equally regardless of coordinates, it is a global state/priming effect, NOT localized encoded symbols.
3. **Arm A vs. Arm B vs. Arm C vs. Arm D Contrast (Separates Optics vs. Physics):**
   - **Supports H3 (external real-world signal):** Arm A >> Arm B AND Arm A >> Arm C (`p < 0.001`).
   - **Supports H1a (laser speckle + V1/VWFA primitives):** Arm A ≈ Arm B ≈ Arm C >> Arm D (`p < 0.001`), AND rotating-diffuser Arm F collapses symbol detection relative to stationary coherent speckle.
   - **Supports H0 (priming / demand characteristics):** No difference between naive cohort Arms A–D, OR naive cohort null rate >> exposed cohort null rate (`p < 0.001`).
   - **Supports H1b (innate biological discrete mind-language):** Strict unprimed naive drawings yield discrete cluster structure (Hopkins `H > 0.72`, silhouette > 0.35 matching/exceeding real scripts) across both Arm A and closed-eye blocks, **plus** non-trivial conditional sequence entropy drop (`H(X_t | X_{t-1}) < 0.85 * H(X_t)`).
4. **Decipherability / Rosetta Stone Gate:**
   - **Zero decipherment claims** (no "language", "math", or "alien script" labels) may be made unless ordered multi-symbol sequences exist across ≥ 20 unprimed observers with statistically verified cross-observer sequence edit-distance agreement better than permutation chance (`p < 0.001`).
5. **Receptor Pharmacology Control (Optional Block 2):**
   - Double-blind N,N-DMT vs. sub-anesthetic ketamine (NMDA) vs. psilocybin vs. active placebo (niacin/caffeine) on identical Arm A/B/C/D static images to test whether 5-HT2A agonism specifically gates the effect.
