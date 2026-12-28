# The DMT Laser "Code" Explained: An Independent Audit of the Claims, the Data, and the Physics

**Author:** Peter Farell (`zatamite`)  
**Date:** December 28, 2026 | **License:** CC-BY-4.0  
**Open Code & Data:** [Track A — Optics, Data Audit & Test Kit](https://github.com/zatamite/dmt-laser-code-research) · [Track B — Independent Divergent Study](https://github.com/zatamite/dmt-visible-language-divergent)

---

## Plain-English Summary

Over the past year, a viral clip from the *Shawn Ryan Show* (#320, with an opening excerpt from #253) spread an extraordinary claim: shine a diffused hardware-store red laser onto a wall, take DMT, and you can supposedly see persistent, alien-looking "source code" running through reality — characters resembling Japanese Katakana, Hebrew, or Aramaic that multiple people see in the exact same spot.

We pulled the actual open datasets behind that story, read the published pilot report line by line, simulated the optics of a red laser, tested the human-drawn symbols with both geometry tools and two modern AI vision models, and ran a **completely separate independent study** (Track B) to check our own blind spots. **Here is the straight verdict in plain English:**

1. **The viral "matrix source code" story falls apart on inspection.** Even inside the same 19-minute video, the main researcher walks back the two biggest viral claims — that everyone sees the exact same character in the exact same spot, and that putting your arm in the beam changes the code.
2. **The public symbol database is messy enough to fool casual observers.** Out of 94 "community symbols" in `dmtcode.com` v4.2, 18 are actually computer-generated grid templates (not human drawings), 3 are decorative site graphics, zero are "I didn't see anything" reports, and 21 of the remaining 73 real drawings came from **one single person** uploading a waking-note sheet in one afternoon.
3. **We caught and corrected our own mistake too.** On the raw, uncleaned data, drawings from people who had already seen the viral code online looked much more similar to each other than drawings from newcomers. Once we stripped out that single person's 21-drawing afternoon burst, the gap vanished completely in our geometry-focused AI model (DINOv2) and shrank more than threefold in CLIP — showing how badly one bad batch of data can skew conclusions in either direction.
4. **There is no "Rosetta Stone" here yet.** There are zero multi-letter sentences, zero coordinate maps, and no shared hidden alphabet. Across every test we ran — geometry, ancient cave-art signs, 4-way rotated matching, and two AI vision models — **plain random doodles matched the DMT drawings closer than Katakana, Hebrew, Greek, Latin, or math symbols.**
5. **The real mystery is simpler and still genuinely interesting:** a coherent red laser projects ultra-sharp sparkling micro-texture (over **700× sharper** than an ordinary flashlight) onto a brain whose visual filter has been turned down by DMT. Two fast, blinded experiments — a **spinning diffuser** and a **texture-shuffled photograph** — could settle what is actually happening in an afternoon.

---

## 1. What Was Actually Claimed — and Walked Back — on Camera

When people hear about the "DMT laser experiment," they usually remember the punchiest soundbites: *"you can see through the wall,"* *"put your arm in front of it and the code changes,"* and *"three people in a row see the exact same characters."*

Watching the full 19-minute clip (`R0BDoAH1cQs`) closely tells a much quieter story. Those dramatic lines came from the opening guest (Chase Hughes, SRS #253). Later in the same clip, the experiment's creator, **Danny Goler**, directly walked both claims back:

- **Do multiple people see the same symbol in the same spot?** At `06:00`, Goler explicitly clarifies: *"Now, this is not yet the case, I want to be very clear."*
- **Does the code change when it hits your arm?** At `12:20`, Goler replies: *"as far as we know, the content is not really changing on anything, not on your skin, not on nothing."*
- **What about "seeing through the wall"?** Right at the start of the clip (`00:00–00:26`), Goler mentions the single most revealing clue in the entire interview: if you take a **still photograph** of the red laser band and look at it inside an Apple Vision Pro headset while on DMT, the symbols **still appear** — except they stop shimmering and stay frozen. Think about what that means: you cannot "see through a physical wall" by looking at a JPEG on a headset screen. Whatever triggers the effect has to be **inside the 2D pattern of bright and dark pixels** interacting with the brain.

We also read Goler's 2025 *IPI Letters* pilot report (`doi:10.59973/ipil.158`) word for word. Although frequently described online as a scientific study of over 1,000 people, it was published under **"News and Views"** (commentary, not a peer-reviewed trial), went from submission (`2025-01-02`) to acceptance (`2025-01-05`) in **three days**, had one named reviewer, and contains **zero raw data, zero tables, zero numbers on how many people saw nothing, zero blinding, and no ethics-board ID**. It also asserts that laser "speckle" is distinct from the observed code without measuring speckle size or testing a speckle-free light.

---

## 2. Opening the Hood on the Public Data: Five Surprises Nobody Mentions

The best open resource attached to this topic is `dmtcode.com/data.json` (version 4.2, CC-BY-4.0 license), which generously makes its symbol catalog, trial index, and bibliography publicly downloadable. That openness let us actually check the receipts — and we immediately found five huge data-quality quirks:

| Surprise in `dmtcode.com` v4.2 | Exact Count | Why It Matters to a Regular Reader |
| --- | --- | --- |
| **Computer-drawn grid templates mixed into "symbols"** | `18` 3×3 grid SVGs + `3` decorative graphics (out of `94`) | If you don't separate these out, the database looks super crisp and "digital": the 18 grid templates are **81.5% right-angle lines**, while the 73 real human drawings are only **43.7% right-angle lines** (a massive gap). |
| **One person's afternoon upload burst** *(caught by Track B)* | `21` of `73` drawings (`28.8%`) | On **October 18, 2026** (between 16:51 and 18:01 UTC), a single user broke apart one waking-note sheet into 21 separate entries — accounting for **over half (53.8%) of every "newcomer/unprimed" drawing** in the entire dataset. |
| **Missing "I saw nothing" reports** | `0` of `94` logged as null | Science needs both hits and misses. If only people who *saw* something upload a drawing, you have no idea whether 90% of people saw it or 5% did. |
| **Missing stroke recordings** | `64` of `77` registry entries empty | Only `13` of `77` interactive drawing entries actually saved the pen-stroke paths. |
| **Junk, sober, and off-topic entries** *(caught by Track B)* | `6` sober + `4` non-DMT/sleep/troll + `2` Earth-image notes | Includes a literal whiteboard laser cross, a troll entry claiming `"1488 mm wavelength"` (a swastika), psilocybin/sleep sketches, and desktop screenshots. After removing the burst and junk, **42 independent active-DMT drawings** remain (spanning **36 distinct sessions**). |

![Overview of the public dmtcode.com v4.2 archive showing reporting bias, zero negative reports, and recognition votes](../outputs/figures/fig01_corpus_overview_and_bias.png)

Looking directly at all 73 real human drawings side by side with the 18 computer-generated grid templates makes the difference unmistakable. Real human sketches range from sharp angular characters to dot clouds, wavy scribbles, triangles, and dense cross-hatching — nothing like a clean, standardized machine font.

![Complete visual atlas comparing all 73 human-drawn sketches (grouped by laser, closed-eye, other, and sober) against the 18 separate computer-generated grid templates](../outputs/figures/fig02_dmt_glyph_atlas_stratified.png)

---

## 3. Why a $15 Laser Can Look Like "Alien Code" Without Magic

Before jumping to simulation theories, ask a simpler question: **what does a laser actually do to your eyes that a regular flashlight doesn't?**

Ordinary light (a lamp, sunlight, a flashlight) is **messy** — its light waves are out of step, so they blend into a smooth, even glow. A cheap red diode laser is **orderly** (physicists call this *coherent*): all the waves march in lockstep. When that beam bounces off a slightly bumpy painted wall, the waves bump into each other and create **laser speckle** — a crackling, high-contrast carpet of bright hotspots and pitch-black canyons too tiny to notice casually, yet sharply visible when you stare up close.

We simulated both kinds of light on a computer using standard textbook optics (Goodman speckle physics):

- **Coherent 650 nm red laser speckle contrast:** `0.990` (almost maximum possible sparkle).
- **Normal smooth LED light contrast:** `0.0014`.
- **Difference:** **`713.7×` sharper micro-contrast.**

That explains two puzzles at once:
1. **Why any laser color works (red, green, or blue):** Goler notes in both the video and his 2025 paper that 650 nm (red), 530 nm (green), and 450 nm (blue) lasers all produce similar reports, and he only prefers red because it causes less headache. That kills the idea of a magical "secret red frequency." What all three share is **coherent speckle contrast**.
2. **Why a frozen VR photo stays static while a live laser shimmers:** When we kept the simulated light pattern fixed, our edge-detecting software pulled out the exact same shapes every time (**overlap = `1.000`**). When we shifted the light waves slightly (mimicking tiny eye or head movements against a live laser), the shapes morphed continuously (**overlap drops to `0.629`**, then **`0.338`**).

![Computer simulation turning coherent 650 nm laser speckle into brain-style edge skeletons, compared directly with real human-drawn laser sketches](../outputs/figures/fig03_speckle_to_glyph_pipeline.png)

Now add **brain biology** — and notice why **your brain makes *every* high-contrast tangle look strangely like writing**:

- In 2006, neuroscientist Mark Changizi and colleagues measured **115 human writing systems** around the world. They discovered something surprising: humans didn't invent random squiggles. **Alphabets like Katakana, Hebrew, Latin, and Aramaic evolved to copy the exact corner and fork shapes (`L`, `T`, `Y`, `X`) that appear where real-world objects overlap** — because the brain's visual wiring (primary visual cortex, or V1) is already built to detect those exact shapes.
- Normally, your brain knows a wall is just a wall and filters out noisy sparkle. Under **DMT and 5-MeO-DMT** (which strongly activate serotonin `5-HT2A` receptors), that filter relaxes and the visual cortex cranks up contrast sensitivity. Meanwhile, **ketamine** works on a completely different receptor system (`NMDA`) and reportedly fails to produce the code.
- Put those together: crisp laser speckle gives the brain sharp edges to latch onto, relaxed brain filters let visual pattern-matching run wild, and a reading-trained brain naturally snaps forks and corners into "almost-Katakana." That doesn't even require a laser on its own — **closed-eye DMT trips have produced "visible language" reports for decades** (McKenna, Strassman, Shanon), which is why in Track B's direct check, **laser drawings and closed-eye drawings looked statistically indistinguishable** (0 of 15 shape measurements differed significantly).

One honest caveat: our simple one-step edge simulator produced **far more T-forks (`77.7%`) and fewer closed loops (`1.9%`)** than real human drawings (`22.4%` T-forks, `11.9%` loops in naive laser sketches). That makes sense — a simple edge filter isn't a human hand drawing from memory. People naturally close gaps and tidy up symmetry when they sketch what they remember (even completely **sober** drawings in the dataset had `9.0` closed loops on average!).

![Comparison of corner/fork/loop shapes, right-angle alignment (showing the 18 grid templates spiking far above every human drawing), and structural symmetry](../outputs/figures/fig04_changizi_topology_and_scripts.png)

---

## 4. The Rosetta Stone Test: Is It Language, Math, or Neither?

To test whether these symbols could actually be decoded — like a real Rosetta Stone — we need to answer three plain questions:

1. **Are there ordered sentences?** No. Every record in `dmtcode.com` v4.2 is a single isolated sketch drawn from memory. There are **zero ordered strings of symbols** and **zero coordinate maps** showing which glyph sat next to which. Without sequences, you literally cannot test grammar, word order, or whether it is a language or math equation.
2. **Do the drawings cluster into a small shared alphabet (like Danny's 6-symbol menu)?** No. We measured how cleanly the drawings group together (a "clustering score" where values near `0` mean a blurry continuous cloud and high values mean distinct buckets). Both classically and in two modern AI vision models — **CLIP ViT-L/14** (trained on billions of web image-caption pairs) and **DINOv2-Large** (trained purely on visual geometry with zero text labels) — the drawings formed a loose scatter with **no crisp 6-symbol alphabet** (`silhouette @ 6` = `0.0468` in DINOv2, `0.0839` in CLIP, `0.1052` for laser-only in classical geometry).
3. **Do the drawings look more like Japanese Katakana, Hebrew, Math, or plain random doodles?** Across **every single test we ran**, **unstructured random 2-to-5-stroke doodles beat every real alphabet and math set**:

| Test Method | Winner (Closest Match to Human DMT Drawings) | Katakana | Hebrew | Math Symbols | Computer Grid SVGs |
| --- | --- | ---: | ---: | ---: | ---: |
| **Classical outline distance** *(size-matched, lower = closer)* | **`Random_Strokes` (`2.79 px`)** | `3.18 px` | `3.50 px` | `2.89 px` | — |
| **Nearest-match vote (18 laser drawings)** | **`Random_Strokes` (`10 / 18`)**, then `Speckle_V1` (`5 / 18`) | `1 / 18` | `0 / 18` | `0 / 18` | — |
| **CLIP AI vision similarity** *(42 clean active drawings, higher = closer)* | **`Random_Strokes` (`0.9495`)** | `0.9310` | `0.9343` | `0.9318` | `0.9320` |
| **DINOv2 geometry AI similarity** *(42 clean active drawings, higher = closer)* | **`Random_Strokes` (`0.7847`)** | `0.7366` | `0.7186` | `0.7184` | **`0.6925`** |
| **Clean laser drawings only — DINOv2** (`n = 15`) | **`Random_Strokes` (`0.8134`)** | `0.7517` | `0.7292` | `0.7300` | `0.7172` |

In other words: if you throw a handful of random stick-figures into a hat, you can almost always pull one out that looks *closer* to a DMT sketch than any Katakana character, Hebrew letter, or math operator.

![Shape-space map, cluster-score test for Danny Goler's 6-symbol menu, and closest Katakana, Math, and simulated-speckle lookalikes for 12 real non-sober laser drawings](../outputs/figures/fig05_embedding_clustering_and_nearest_matches.png)

### Checking Against 100,352 Simulated Laser-Speckle Patches (Colab L4 GPU)

Using a remote L4 GPU, we generated **100,352 patches** of simulated 650 nm laser-speckle ridges and measured how closely each group of shapes could be found inside that crackling sea of interference.

![Similarity of each symbol group to 100,352 simulated 650 nm laser-speckle edge patches measured by CLIP ViT-L/14](../outputs/figures/fig_phase1b_clip_dinov2_speckle_null.png)

Every thin white-on-black drawing scores fairly high in CLIP (`0.91–0.94`) because AI encoders group all simple line drawings into the same corner of their map — which is why comparing *across* groups matters far more than the raw score:
- **Zero DMT drawings fell outside the speckle universe** (`mean = 0.9226`, `min = 0.8330`, even cleaner than math symbols at `min = 0.6901`).
- Human DMT drawings actually matched raw laser speckle **closer than Katakana did** (`p = 0.002912`).
- Laser DMT drawings and random doodles were **statistically tied** (`p = 0.171908`).

### Catching Our Own Mistake: What Happened When We Cleaned Out the 21-Drawing Burst

This is the single most important self-correction in our entire report. **Before** we removed the single user's 21-drawing afternoon burst (all marked `naive`) and recovered 17 older `priming_*` tags hidden in the dataset, **priming looked like a runaway smoking gun** — exposed drawings looked far more alike than naive drawings (`p = 0.0001` in both CLIP and DINOv2).

**After** cleaning out that one submitter's burst and recovering the hidden tags (**`42` clean active drawings: `25` naive, `14` exposed, `3` unknown**), here is what actually survived:

| Test (After Removing Single-Submitter Burst & Junk) | Naive (`n = 25`) | Exposed (`n = 14`) | Real Gap? | Plain-English Meaning |
| --- | ---: | ---: | --- | --- |
| **DINOv2-Large** *(pure visual geometry)* | `0.6064` | `0.5980` | **No (`p = 0.484`)** | Completely vanished! One person's simple lines/dots/triangles had dragged the raw "naive" score down. |
| **CLIP ViT-L/14** *(broad style & concept)* | `0.9050` | `0.9161` | Small (`diff = −0.0111`, `p = 0.0003`) | Shrunk **3.5×** from raw (`−0.0390`), suggesting at most a mild nudge toward "glyph-like style" after seeing videos. |
| **Clean "Identical Twins" vs. Random Doodles (DINOv2)** | `0.8684` (top-10) | Null: `0.8959` | **No (`p = 1.000`)** | Clean DMT drawings are actually *less* alike than random 2-to-5-stroke doodles! |
| **Clean "Identical Twins" vs. Random Doodles (CLIP)** | `0.9672` (top-10) | Null: `0.9767` | **No (`p = 1.000`)** | Same result: no secret repeated glyphs hiding in the clean sample. |
| **Track B Independent 4-Way Rotated Twin Hunt** (`n = 43`) | `0.1848` | Null: `0.1831` | **No (`p = 0.571`)** | Dead center in the random range once burst duplicates and dense scribbles are removed. |

That is why independent verification pays off: **one single afternoon upload created a fake giant priming effect in DINOv2**, and catching it gave us a much truer — and far humbler — picture. Neither "secret alien language" nor "everyone copies TikTok" accounts for everything; what we actually have is a **tiny, noisy pool of 36 independent sessions** where people draw wildly varied simple shapes that look no more tightly clustered than random strokes.

### Independent Check From Track B (Non-Laser, Cave Art & Symmetry)

Kept strictly isolated in its own Git repository ([`dmt-visible-language-divergent`](https://github.com/zatamite/dmt-visible-language-divergent)), Track B asked completely different questions:
- **Ancient cave art (Paleolithic signs & entoptics):** `67.1%` of DMT drawings fell into classic geometric categories studied by rock-art researchers (dots, grids, combs, diamonds, branching runes) vs. `52.0%` of random doodles (`p = 0.061`, borderline). **The catch:** `Hebrew` scores **`100.0%`**, `Math_Ops` **`87.8%`**, and `Katakana` **`87.0%`** in those exact same simple buckets — confirming they are just universal easy-to-draw visual shapes, not an inherited shamanic code.
- **Hidden geometric symmetry:** No excess 3-fold, 4-fold, 6-fold, or 8-fold rotational symmetry appeared. The only bump in `laser_650nm` (2-fold horizontal stretching, `35.6%`) turned out to happen because people simply drew along a **horizontal laser line**!

---

## 5. Better Experiments — And Honestly, Are They Even Worth Running?

You don't need a million-dollar lab to stop guessing — **but you also shouldn't waste time on experiments that can't answer the question.** Here is our honest three-tier ranking:

### Tier 1 — Worth Doing This Weekend (~$15, Completely Sober, Zero Drugs)
- **Shoot two real photos** of a cheap Class 2 (`< 1 mW`) diffused red line laser: one on flat matte white drywall, one on your forearm skin, plus a quick shot through a **gently spinning frosted plastic disc** (a homemade rotating diffuser).
- **Why it matters:** Drop the real drywall photo straight into our Phase 2 kit (`--real-laser-photo`) to confirm real-world speckle grain size and see firsthand how red light scattering under human skin scrambles the micro-texture — settling Chase Hughes's "arm changes the code" claim purely with optics.

### Tier 2 — The Only Two Human Experiments Actually Worth Funding (Legal, Ethics-Approved Lab)
If a university neuroimaging group decides to investigate this seriously, **only two tests cut straight to the bone** — and both teach us genuinely useful facts about how human vision works even if the "simulation" idea turns out to be completely false:

1. **The 3-Minute Rotating-Diffuser Test:** Show volunteers the exact same `650 nm` red laser band at the exact same brightness, alternating a **stationary diffuser** (speckle contrast **`C ≈ 1.00`**) with a **spinning diffuser** (contrast collapsed 10× to **`C ≈ 0.10`**).
   - *Result:* If the "code" disappears when the diffuser spins, **coherent laser speckle is the physical trigger** — case closed on "hidden wavelength keys."
2. **The Blinded Picture-vs.-Shuffled-Picture VR Test (Arm A vs. Arm B2 IAAFT):** Show unprimed volunteers a **frozen high-res photo** of the laser band (`Arm A`) randomly mixed with a **mathematically scrambled copy (`Arm B2`)** that has the **exact same brightness, the exact same grain size, AND the exact same bright-hotspot distribution** — with only the local shapes shuffled like confetti.
   - Let them trace freehand shapes (NO forced 6-symbol menu!), include faint real hidden shapes (`Arm E`) to verify they can click accurately while dosed, and **mandatory-log every "I saw nothing" trial**.
   - *Result:* If people see the same symbols in the same spots on **Arm A** much more than **Arm B2** (passing our **10,000-shuffle permutation test** at `p < 0.001`), *then* you have something genuinely shocking worth chasing further. If **Arm A ≈ Arm B2**, the entire effect is **100% inside the human visual cortex snapping onto high-contrast noise**.

> **Important fix we caught and solved in our v2 stimulus kit:** Simple Fourier phase-scrambling (`Arm B1`) accidentally turns sharp bright laser hotspots into a smoother bell-curve pattern, creating a subtle brightness giveaway (`16.6%` clipped at black). By lowering baseline brightness (`0.15`) and using a **2D IAAFT algorithm (`Arm B2`)**, we matched **both** the spatial-frequency spectrum (`rel-L2 = 0.00157`, **99.84% identical**) **and** the exact brightness/hotspot curve (`C = 1.004` vs. `1.002`; skewness `+2.01` vs. `+1.95`; clipping `≤ 0.08%`), while guaranteeing zero spatial-layout overlap (`r = 0.00000`).

![Calibrated 7-arm blinded Phase 2 stimulus pack showing Arm A, B1, and the new IAAFT histogram-matched Arm B2 matching both spatial frequency and brightness distribution](../outputs/figures/fig06_phase2_arms_verification.png)

### Tier 3 — Honestly NOT Worth Anyone's Time or Money
- **Hunting for a "Rosetta Stone" in more crowdsourced single sketches:** Without ordered left-to-right strings from unprimed people looking at the *same* frozen image, adding another 500 memory doodles will only grow the pile of noise.
- **Unblinded forced-choice radial menus:** Showing people a 6-symbol menu *while they are tripping on DMT* guarantees you'll get back the 6 symbols you put on the menu.
- **Chasing metaphysics before fixing data hygiene:** Until an experiment logs negative reports, screens out prior TikTok/podcast exposure, and passes a basic Arm A vs. Arm B2 test, "simulation source code" is pure storytelling layered on top of cool visual neuroscience.

**Bottom line: Are future tests even worthwhile?**  
**Yes — for vision science, not for finding alien code.** Running the **Rotating Diffuser + Arm A vs. Arm B2** pair inside one existing, already-approved DMT imaging study costs almost nothing to add as a 10-minute visual block, and it would give neuroscientists a gorgeous, clean probe of how the brain turns pure optical texture into perceived letters under loosened top-down control. Chasing it as a standalone "break the simulation" mission is not worth the money.

---

## 6. Reproducibility, Data & Independent Tracks

Every number, figure, and statistical test in this paper is 100% reproducible on ordinary CPU hardware (with Phase 1B's deep vision embeddings reproducible in ~2–3 minutes via the 1-click Colab link):

- **Track A Repository (Public, CC-BY-4.0):** `https://github.com/zatamite/dmt-laser-code-research`
  - Includes raw archived `dmtcode_v4.2.json`, Goler (2025) PDF audit, SRS #320 timestamped claim log, clean 42-drawing audit (`outputs/metrics/clean_neural_audit.json`), Phase 1B L4 neural results (`outputs/metrics/phase1b_summary.json`), and the ready-to-use 7-arm blinded stimulus kit (`phase2_stimulus_kit/` + 10,000-shuffle harness).
- **Track B Independent Repository (Strictly Separate):** `https://github.com/zatamite/dmt-visible-language-divergent`
  - Completed in isolation without reading Track A's code or metrics; covers closed-eye counter-examples, Paleolithic/entoptic motif inventory, symmetry eigenmodes, and the 4-way rotated twin hunt.
- **Source Dataset Attribution:** `dmtcode.com` v4.2 (`doi:10.5281/zenodo.17816519`, CC-BY-4.0); Goler, D. (2025), *IPI Letters* 3(1): N1–N5 (`doi:10.59973/ipil.158`).
- **Key Peer-Reviewed Background:** Changizi et al. (2006), *The American Naturalist* 167(5): E117–E139; Bressloff et al. (2001), *Phil. Trans. R. Soc. B* 356: 299–330; Goodman (2007), *Speckle Phenomena in Optics*; Schreiber & Schmitz (1996), *Physical Review Letters* 77: 635 (IAAFT surrogates).
