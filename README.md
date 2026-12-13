# Pokémon Buylist (`poke_repo`)

A static GitHub Pages app with a versioned, dated TCGPlayer price-history database.

## Included

- `index.html` — the buylist (search, historical condition prices, outlier highlighting, growth/volatility, manual references, 55% purchase offers, CSV/HTML summary exports).
- `data/history.zip` — **32** cleaned snapshots, from 2025–2026, taken directly from the attached historical ZIP. This loads automatically on GitHub Pages; no manual import is needed.
- `scripts/update_history.py` — **stdlib-only Python** conversion of a raw TCGPlayer CSV into nine-column data, appended/replaced by date inside the history ZIP.
- `.github/workflows/publish.yml` — processes uploads and deploys the site using GitHub Pages.
- `incoming/` — temporary location for new raw uploads; processed files are removed after the price database is updated. **Uploaded data remains in Git history even after removal.**

## First-time setup

1. Create or open a GitHub repository named **`poke_repo`**; upload the **contents** of this folder to its **`main`** branch (not the parent folder). GitHub Desktop is convenient for a repository this size; GitHub's web uploader may have per-file or per-batch limits.
2. In **Settings → Pages → Build and deployment**, set **Source = GitHub Actions**.
3. In **Actions**, allow workflows to run; in **Settings → Actions → General → Workflow permissions**, allow **Read and write permissions** if the update job cannot push changes.
4. The workflow builds and deploys the site at `https://YOUR_USERNAME.github.io/poke_repo/` (or your GitHub Pages custom domain).

## Update from the site

1. Open your deployed buylist and expand **Update database**.
2. Choose a **raw TCGPlayer CSV** (with columns such as `Set Name`, `Product Name`, `Condition`, `TCG Low Price`). **Name the file for the date the export represents**, e.g. `12_13_2026.csv`; the date in the filename determines its place in the historical timeline. A two-digit year is accepted.
3. Enter your GitHub username and a **fine-grained personal access token** restricted to `poke_repo` with **Contents: Read and write**. The browser uses this token for a single authenticated upload; it is **not saved** in localStorage, the buylist, or the repository.
4. Click **Publish update to GitHub**. The browser compresses the raw CSV and commits it under `incoming/DATE.zip` using GitHub's Contents API. This triggers the workflow to clean the data, add/replace the date in `data/history.zip`, and republish the site. The uploaded file is removed from the working tree after processing. Refresh the site **after the Action finishes** to load the updated database.

If you'd rather not use a token in the website, upload the raw dated CSV (or a ZIP containing exactly one raw CSV) directly into `incoming/` using GitHub's repository web UI or a local Git client. The **same workflow** runs on push. No token is needed inside the app in this alternative.

### Critical hosting limitation

GitHub Pages is **read-only static hosting**. Selecting a file in the browser cannot update the public source database unless you authorize a write to GitHub (using a token or a separate authenticated backend). The app never claims a remote update succeeded without GitHub confirming the commit. Other visitors cannot update your database without repository write credentials.

## Local tests

```bash
python scripts/update_history.py --input /path/to/12_13_2026.csv --history data/history.zip
python -m http.server 8000
```

Then open `http://localhost:8000`. `file://` may block fetching the default ZIP; serving the directory over HTTP avoids this. Local Python updates change **only your local files** until you push them to the repository.

## Data behavior

- Keeps date-stamped snapshots; an update for the same date **replaces** that date rather than double counting it.
- Excludes `Pokemon VS`, the specified `smI` starter set, and unopened products. Keeps first-edition, holo, and reverse-holo variants separate.
- Uses TCGPlayer **Low Price**, not Market Price, for all five conditions.
- Existing browser pricing uses only high-side outlier exclusion at more than **2 population SD** within a card's condition series (minimum 4 observations); missing prices can be estimated, and manually overridden.
- This repo does not provide a multi-user synchronized buylist; each browser's buylist is held in its own localStorage.

The data in the ZIP is visible to visitors: use a **public** GitHub repository only if you're comfortable publishing it.
