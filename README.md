# Lacquer

A one-directional theme manager for Anki. Your `front.html` / `back.html` /
`styling.css` files stay the single source of truth; Lacquer pushes them onto
the matching notetype. You never open Anki's card-styling window again, so the
"edit in two places" problem disappears.

## Install

Copy the `lacquer` folder into your Anki addons folder:

- macOS: `~/Library/Application Support/Anki2/addons21/`
- Windows: `%APPDATA%\Anki2\addons21\`
- Linux: `~/.local/share/Anki2/addons21/`

(Find it via *Tools → Add-ons → View Files*.) Restart Anki.

Then *Tools → Lacquer → Set themes folder…* and point it at your themes
directory — you can point it straight at your git repo.

## Convention (auto mapping)

```
themes/
  Chinese Nova/
    front.html
    back.html
    styling.css
  Chinese Sentences/
    front.html
    back.html
    styling.css
```

Each subfolder name must match a notetype **exactly**. Folders with no matching
notetype are skipped (and named in the apply report so typos are obvious). Any
of the three files may be omitted; only present files are applied.

`front.html`/`back.html` go to the notetype's first card template; `styling.css`
is the shared notetype CSS.

## Triggers

- **Menu:** Tools → Lacquer → *Apply themes now*
- **Hotkey:** `Ctrl+Shift+L` (configurable)
- **On profile load:** applies automatically (toggle in config)
- **Live reload:** save a file and it re-applies; if a card is on screen it
  re-renders. Best paired with the reviewer or a Browse → Preview window. (The
  card-template editor's own preview renders from its text buffer, not the saved
  notetype, so use the reviewer/preview to see live-reload changes.)

## One active theme per notetype — by design

Mapping is folder-name → notetype, so a notetype has exactly one active theme at
a time. To switch which of several themes is active for, say, *Chinese Nova*,
point that folder at the variant you want — swap the files, or `ln -s` the
variant in. A proper side-by-side variant switcher is the natural phase-2
gallery, not part of this simple version.

## Direction

Disk → Anki only. Lacquer never writes to your files. If you edit a template
inside Anki, the next apply silently overwrites it from disk — keep edits in your
files.
