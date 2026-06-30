# Lacquer — a one-directional theme manager for Anki.
#
# Each immediate subfolder of your themes directory is mapped, by name, to the
# notetype of the same name. Inside a folder it reads:
#     front.html    -> template[0]["qfmt"]
#     back.html     -> template[0]["afmt"]
#     styling.css   -> model["css"]
# and writes them onto the notetype. Flow is always disk -> Anki; Lacquer never
# writes back to your files. Your files stay the single source of truth.

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from aqt import mw, gui_hooks
from aqt.qt import (
    QAction,
    QMenu,
    QFileDialog,
    QFileSystemWatcher,
    QTimer,
    QKeySequence,
)
from aqt.utils import tooltip, qconnect, openFolder

ADDON = __name__

# filename on disk  ->  where it lands on the notetype
FILES = {"front.html": "qfmt", "back.html": "afmt", "styling.css": "css"}

_watcher: Optional[QFileSystemWatcher] = None
_debounce: Optional[QTimer] = None


# ---------------------------------------------------------------- config ----

def cfg() -> dict:
    return mw.addonManager.getConfig(ADDON) or {}


def save_cfg(c: dict) -> None:
    mw.addonManager.writeConfig(ADDON, c)


def themes_root() -> Optional[Path]:
    p = cfg().get("themes_dir") or ""
    if not p:
        return None
    path = Path(p).expanduser()
    return path if path.is_dir() else None


# ----------------------------------------------------------------- apply ----

def _read(folder: Path, fname: str, errors: list) -> Optional[str]:
    f = folder / fname
    if not f.is_file():
        return None
    try:
        return f.read_text(encoding="utf-8")
    except Exception as e:  # bad encoding, permissions, etc.
        errors.append(f"{folder.name}/{fname}: {e}")
        return None


def apply_all(verbose: bool = True) -> None:
    """Read every matching theme folder and apply it to its notetype."""
    if not mw.col:
        return

    root = themes_root()
    if root is None:
        if verbose:
            tooltip("Lacquer: set your themes folder first (Tools → Lacquer).")
        return

    applied: list = []
    skipped: list = []
    errors: list = []

    for entry in sorted(root.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue

        name = entry.name
        m = mw.col.models.by_name(name)
        if m is None:
            skipped.append(name)
            continue

        tmpl = m["tmpls"][0]  # notetypes here are single-template; index 0
        changes: list = []

        front = _read(entry, "front.html", errors)
        if front is not None and tmpl["qfmt"] != front:
            tmpl["qfmt"] = front
            changes.append("front")

        back = _read(entry, "back.html", errors)
        if back is not None and tmpl["afmt"] != back:
            tmpl["afmt"] = back
            changes.append("back")

        css = _read(entry, "styling.css", errors)
        if css is not None and m["css"] != css:
            m["css"] = css
            changes.append("css")

        if changes:
            try:
                mw.col.models.update_dict(m)  # template/css edit: no schema bump
                applied.append(f"{name} ({', '.join(changes)})")
            except Exception as e:
                errors.append(f"{name}: {e}")

    # If a card is on screen, re-render it so changes show immediately.
    if applied and mw.state == "review":
        mw.reset()

    _report(applied, skipped, errors, verbose)


def _report(applied: list, skipped: list, errors: list, verbose: bool) -> None:
    if not (applied or errors or verbose):
        return  # silent background pass with nothing to say

    parts = ["Applied " + "; ".join(applied)] if applied else ["No changes"]
    if errors:
        parts.append("errors: " + "; ".join(errors))
    if verbose and skipped:
        parts.append(f"no notetype for: {', '.join(skipped)}")
    tooltip("🎨 Lacquer — " + "  ·  ".join(parts), period=4500)


# --------------------------------------------------------------- watcher ----

def _watch_paths(root: Path) -> list:
    paths = [str(root)]
    for entry in root.iterdir():
        if entry.is_dir() and not entry.name.startswith("."):
            paths.append(str(entry))
            for fname in FILES:
                f = entry / fname
                if f.is_file():
                    paths.append(str(f))
    return paths


def setup_watcher() -> None:
    global _watcher, _debounce

    if _watcher is not None:
        try:
            _watcher.deleteLater()
        except Exception:
            pass
        _watcher = None

    if not cfg().get("live_reload", True):
        return

    root = themes_root()
    if root is None:
        return

    _watcher = QFileSystemWatcher(mw)
    _watcher.addPaths(_watch_paths(root))

    if _debounce is None:
        _debounce = QTimer(mw)
        _debounce.setSingleShot(True)
        _debounce.setInterval(150)  # coalesce editor save bursts
        qconnect(_debounce.timeout, _on_reload)

    qconnect(_watcher.fileChanged, lambda *_: _debounce.start())
    qconnect(_watcher.directoryChanged, lambda *_: _debounce.start())


def _on_reload() -> None:
    # Many editors replace files on save, which drops them from the watch list.
    # Re-add anything that went missing, then re-apply.
    root = themes_root()
    if root is not None and _watcher is not None:
        have = set(_watcher.files()) | set(_watcher.directories())
        missing = [p for p in _watch_paths(root) if p not in have]
        if missing:
            _watcher.addPaths(missing)
    apply_all(verbose=False)


# ------------------------------------------------------------------ menu ----

def pick_folder() -> None:
    start = cfg().get("themes_dir") or os.path.expanduser("~")
    d = QFileDialog.getExistingDirectory(mw, "Choose your themes folder", start)
    if d:
        c = cfg()
        c["themes_dir"] = d
        save_cfg(c)
        setup_watcher()
        tooltip(f"Lacquer: themes folder set to {d}")


def open_folder() -> None:
    root = themes_root()
    if root is not None:
        openFolder(str(root))
    else:
        tooltip("Lacquer: no themes folder set yet.")


def toggle_live(checked: bool) -> None:
    c = cfg()
    c["live_reload"] = checked
    save_cfg(c)
    setup_watcher()
    tooltip(f"Lacquer live reload {'on' if checked else 'off'}")


def build_menu() -> None:
    menu = QMenu("Lacquer", mw)
    mw.form.menuTools.addMenu(menu)

    act_apply = QAction("Apply themes now", mw)
    hk = cfg().get("hotkey", "")
    if hk:
        act_apply.setShortcut(QKeySequence(hk))
    qconnect(act_apply.triggered, lambda: apply_all(verbose=True))
    menu.addAction(act_apply)

    act_set = QAction("Set themes folder…", mw)
    qconnect(act_set.triggered, pick_folder)
    menu.addAction(act_set)

    act_open = QAction("Open themes folder", mw)
    qconnect(act_open.triggered, open_folder)
    menu.addAction(act_open)

    menu.addSeparator()

    act_live = QAction("Live reload", mw)
    act_live.setCheckable(True)
    act_live.setChecked(bool(cfg().get("live_reload", True)))
    qconnect(act_live.toggled, toggle_live)
    menu.addAction(act_live)


# ------------------------------------------------------------------ wire ----

def on_profile_open() -> None:
    if cfg().get("apply_on_profile_load", True):
        apply_all(verbose=False)
    setup_watcher()


build_menu()
gui_hooks.profile_did_open.append(on_profile_open)
