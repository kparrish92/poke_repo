# Pokémon Buylist — local updates, GitHub Pages

The public website is `index.html` and always loads **`data/history.zip`** by default. There is no upload control on the website.

## Updating prices (RStudio + GitHub Desktop)

1. Open `poke_repo.Rproj` in RStudio (or set the working directory to this repository).
2. Put the raw TCGPlayer export in `incoming/`, named as a date, e.g. `12_13_2026.csv`. A ZIP containing exactly one raw CSV is also supported; name it `12_13_2026.zip`.
3. Run `source("UPDATE_PRICES.R")` in RStudio. Python 3 must be installed.
4. The script cleans the raw input, updates `data/history.zip`, scans for potential deals, and writes `data/deals_latest.csv` and `data/version.json`. It archives the source under `processed_raw/`.
5. Open GitHub Desktop and **commit and push** `data/history.zip`, `data/deals_latest.csv`, and `data/version.json` (if changed). You need the `main` branch and the Pages publishing workflow enabled.
6. In GitHub, check **Actions → Publish Pokémon Buylist** is successful. Refresh the Pages site. The website displays the latest database date and version identifier next to the loading status so you can confirm it changed.

### Why a local update does not instantly update the public website

GitHub Pages cannot read your local `incoming/` folder. The updater saves the changed database locally; **you must push that database file to GitHub**. Merely committing `incoming/` (which is gitignored) or changing another CSV will not update the website.

### Diagnose if the site still has old prices

- In GitHub's file browser, check `data/history.zip` was included in your latest commit.
- Check GitHub Actions Pages deployment completed successfully on `main`.
- Look at `data/version.json` at `https://YOUR_ACCOUNT.github.io/poke_repo/data/version.json`. The `latest_snapshot` and `history_sha256` should change when the history ZIP changes.
- Check the website's displayed **Database:** date/version. A new history hash but an unchanged price might mean the particular card had no new recorded price in the raw snapshot.
- A one-sided 2-SD upper-outlier rule may exclude an unusually high new listing from the displayed reference price.

### What files do

- `data/history.zip`: all dated cleaned snapshot CSV files (source of truth for the site).
- `data/deals_latest.csv`: latest scanner results; the site's deal panel uses this.
- `data/version.json`: generated archive fingerprint and latest recorded snapshot date.
- `deal_reports/`: local historical deal reports, not published.
- `processed_raw/`: local raw exports, not published.

The GitHub workflow simply publishes the files you've pushed, and regenerates the `version.json` identifier in its published copy as a safety check. No personal access token is needed.
