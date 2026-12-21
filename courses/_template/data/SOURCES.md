# Data sources

Every file in this folder, one row each. `load_checked()` in the notebook
refuses a file whose SHA-256 doesn't match this table, and
`tools/check_courses.py` refuses a file that isn't listed.

Get a checksum with `sha256sum data/<file>` (Linux), `shasum -a 256 data/<file>`
(macOS) or `Get-FileHash data\<file>` (Windows PowerShell).

Before adding a file, check its licence allows sharing it in a public
repository. If it doesn't, list it here with a download link and keep the
file itself out of git (add it to `.gitignore`).

| File | Source | Licence | Retrieved | SHA-256 |
|---|---|---|---|---|

The worked example in the template uses simulated data, so the table starts empty.
