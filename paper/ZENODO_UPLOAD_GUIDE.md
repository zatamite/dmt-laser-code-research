# Zenodo Publishing Guide (Two Easy Options)

Everything is pre-packaged and licensed `CC-BY-4.0`:
- Preprint PDF: `paper/The_DMT_Laser_Code_Explained.pdf`
- Source Markdown: `paper/The_DMT_Laser_Code_Explained.md`
- Zenodo metadata: `.zenodo.json` & `CITATION.cff`
- Full upload bundle: `paper/zenodo_upload_bundle.zip`

## Option A — Direct Preprint Upload (Fastest, ~2 minutes)
1. Sign in at https://zenodo.org/uploads/new.
2. Drag & drop **`paper/The_DMT_Laser_Code_Explained.pdf`** (primary reader file) and optionally **`paper/zenodo_upload_bundle.zip`** (data, metrics, figures, JSON).
3. Copy metadata from `.zenodo.json`:
   - **Resource type:** `Publication → Preprint`
   - **Title:** `The DMT Laser 'Code' Explained: An Independent Audit of the Claims, the Data, and the Physics`
   - **Creator:** `Farell, Peter` (`Independent Researcher (zatamite)`)
   - **License:** `Creative Commons Attribution 4.0 International (CC-BY-4.0)`
   - **Related identifiers:**
     - `https://github.com/zatamite/dmt-laser-code-research` (`isSupplementTo`)
     - `https://github.com/zatamite/dmt-visible-language-divergent` (`references`)
     - `10.5281/zenodo.17816519` (`cites`)
     - `10.59973/ipil.158` (`reviews`)
4. Click **Publish** to mint your permanent DOI (`10.5281/zenodo.XXXXXXX`).

## Option B — Automatic GitHub Release → Zenodo DOI
1. Enable `zatamite/dmt-laser-code-research` under **Zenodo → GitHub** settings.
2. Tag a release (`v1.0.0`) on GitHub — Zenodo reads `.zenodo.json` automatically and mints a DOI synced directly to the repository snapshot.
