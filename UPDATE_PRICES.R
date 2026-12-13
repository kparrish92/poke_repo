# Pokémon Buylist updater — local only, NO automatic Git commit or push.
# Put dated raw TCGPlayer CSV/ZIP files in incoming/ and run:
# source("UPDATE_PRICES.R")

repo_dir <- getwd()  # When using poke_repo.Rproj, this is your project root.
repo_dir <- normalizePath(path.expand(repo_dir), mustWork = TRUE)

updater <- file.path(repo_dir, "scripts", "sync_local.py")
if (!file.exists(updater)) {
  stop("Missing scripts/sync_local.py in ", repo_dir,
       ". Make sure the scripts folder is in your project root.")
}

incoming <- file.path(repo_dir, "incoming")
dir.create(incoming, showWarnings = FALSE, recursive = TRUE)
raw_files <- list.files(incoming, pattern = "\\.(csv|zip)$", ignore.case = TRUE)
if (!length(raw_files)) {
  message("No new raw CSV/ZIP files in ", incoming)
} else {
  python <- Sys.which("python3")
  if (!nzchar(python)) python <- Sys.which("python")
  if (!nzchar(python)) stop("Python 3 not found. Install Python 3 and restart RStudio.")

  message("Processing: ", paste(raw_files, collapse = ", "))
  # Capture the FULL error, unlike the previous updater.
  result <- suppressWarnings(system2(
    command = python,
    args = shQuote(updater),
    stdout = TRUE,
    stderr = TRUE
  ))
  if (length(result)) cat(paste(result, collapse = "\n"), "\n")
  status <- attr(result, "status")
  if (is.null(status)) status <- 0L
  if (status != 0L) {
    stop("Update failed (Python exit code ", status,
         "). See the detailed error printed above.")
  }
  message("Local update complete. Review the deal reports, then commit/push with GitHub Desktop.")
}
