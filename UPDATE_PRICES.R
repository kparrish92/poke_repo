# Pokemon Buylist — update historical prices from R / RStudio
#
# 1. Put dated raw TCGPlayer CSV or ZIP files in poke_repo/incoming/
#    Example: incoming/12_13_2026.csv
# 2. Save this script as poke_repo/UPDATE_PRICES.R
# 3. In RStudio set the working directory to poke_repo, then run:
#       source("UPDATE_PRICES.R")
#
# Runs the existing Python pipeline (standard library only):
# clean snapshot -> find price drops -> update historical ZIP -> archive raw
# -> print changed files. You commit and push in GitHub Desktop.

# Optional: set this to your full poke_repo directory if you run R elsewhere.
# Example (Mac): repo_dir <- "~/Documents/poke_repo"
repo_dir <- NULL

if (is.null(repo_dir)) {
  repo_dir <- getwd()
}
repo_dir <- normalizePath(path.expand(repo_dir), mustWork = TRUE)

updater <- file.path(repo_dir, "scripts", "sync_local.py")
if (!file.exists(updater)) {
  stop(
    "Cannot find scripts/sync_local.py in ", repo_dir, ".\n",
    "Set your RStudio working directory to poke_repo, ",
    "or set repo_dir at the top of this script."
  )
}

incoming <- file.path(repo_dir, "incoming")
dir.create(incoming, recursive = TRUE, showWarnings = FALSE)
raw_files <- list.files(incoming, pattern = "\\.(csv|zip)$", ignore.case = TRUE)

if (length(raw_files) == 0L) {
  message("No raw CSV or ZIP files in: ", incoming)
  message("Add a dated export, such as 12_13_2026.csv, then run this script again.")
} else {
  message("Found ", length(raw_files), " raw file(s): ", paste(raw_files, collapse = ", "))

  # Choose a Python executable on Mac, Windows, or Linux.
  python_candidates <- if (.Platform$OS.type == "windows") {
    c("py", "python", "python3")
  } else {
    c("python3", "python")
  }
  python_path <- ""
  python_args_prefix <- character()
  for (candidate in python_candidates) {
    exe <- unname(Sys.which(candidate))
    if (nzchar(exe)) {
      python_path <- exe
      if (identical(candidate, "py")) python_args_prefix <- "-3"
      break
    }
  }
  if (!nzchar(python_path)) {
    stop("Python 3 not found. Install Python 3 and restart RStudio.")
  }

  message("Running the Pokémon price update...")
  status <- suppressWarnings(system2(
    command = python_path,
    args = c(python_args_prefix, shQuote(updater)),
    stdout = "",
    stderr = ""
  ))
  if (!identical(as.integer(status), 0L)) {
    stop("The updater failed (exit code ", status, "). Read the messages above.")
  }

  message("\nUpdate completed.")
  message("Price history: ", file.path(repo_dir, "data", "history.zip"))
  message("Latest deals: ", file.path(repo_dir, "data", "deals_latest.csv"))
  message("Dated deal reports: ", file.path(repo_dir, "deal_reports"))
  message("Raw files archived: ", file.path(repo_dir, "processed_raw"))
  message("In GitHub Desktop, commit and push data/history.zip and data/deals_latest.csv.")
}
