**Lacquer config**

- `themes_dir` — absolute path to the folder that holds your per-notetype theme
  folders. Easiest to set via *Tools → Lacquer → Set themes folder…*
- `apply_on_profile_load` — apply all matching themes automatically when a
  profile opens. Default `true`.
- `live_reload` — watch the themes folder and re-apply on save, so Anki's own
  preview/reviewer becomes a live previewer. Default `true`.
- `hotkey` — keyboard shortcut for *Apply themes now*. Default `Ctrl+Shift+L`.
  Set to `""` to disable.

Each subfolder of `themes_dir` must be named **exactly** like the notetype it
targets, and may contain `front.html`, `back.html`, and `styling.css` (any
subset is fine — missing files are simply skipped).
