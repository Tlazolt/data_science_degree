# Data sources

One row per data file the course uses. `lesson.data("<file>")` refuses a file
that isn't listed or whose SHA-256 differs, and downloads a listed file from
its Download link if it isn't on disk. `tools/check_courses.py` refuses a file
in this folder that isn't listed.

- **Prefer** openly licensed public data, or a small synthetic set made in the
  notebook when that teaches better.
- **Licence:** if it doesn't allow redistribution, keep the file out of git
  (add it to `.gitignore`) and give a Download link instead.
- **Limitations:** what the data can't support, and any assumption a lesson makes.

Checksum: `sha256sum <file>` (Linux), `shasum -a 256 <file>` (macOS),
`Get-FileHash <file>` (Windows PowerShell; lower-case the result).

| File | Source | Licence | Retrieved | Limitations and assumptions | Download | SHA-256 |
|---|---|---|---|---|---|---|
