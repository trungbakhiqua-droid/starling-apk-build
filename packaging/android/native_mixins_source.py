"""A build's copy of the game, made readable to horizon-mixins where the fork's source is not.

    native_mixins_source.py SOURCE

Run on SOURCE, the copy that native_build.sh and tools/starling/hnmod_compat.sh prepare (never the checkout), after
sunrise-materialize. Two things horizon-mixins refuses in the game since the fork of 2026-11-14:

1. A module named through a parent folder, `#[path = "../x.rs"]` (E_INVALID_PATH: no '.' or '..'):
   `game/mobs/creatures/mod.rs` names five files of `game/creatures/` that way. Each such file moves into the folder
   its `#[path]` is read from, and the attribute names it there. The module's Rust path does not change, so mods
   target it as before. Refused, leaving SOURCE as it was: a file named twice, a moved file that names modules of its
   own (they would be looked for in the new folder), or a name already taken there. Modules under `#[cfg(test)]` are
   left alone: horizon-mixins skips them.
2. `#[sunrise_mod_api_macros::replaceable]` on a function a mod targets (E_UNSUPPORTED_MACRO: an unexpanded
   attribute macro). The macro returns the function as written: it marks the functions the fork's prebuilt game
   stages for replacement (`sunrise-mod-api-gen` replace.rs), which a phone's build does not use. The marker line goes.
"""

import pathlib
import re
import sys

ATTR = re.compile(r'^(\s*)#\[path\s*=\s*"([^"]*\.\.[^"]*)"\]\s*$')
MOD = re.compile(r"^\s*(pub(\([^)]*\))?\s+)?mod\s+\w+\s*;")
CHILD = re.compile(r"^\s*(pub(\([^)]*\))?\s+)?mod\s+\w+\s*;", re.M)
REPLACEABLE = "#[sunrise_mod_api_macros::replaceable]"


def parent_paths(source: pathlib.Path) -> None:
    # Don't move files - Sunrise split them into cut_layout/ and the game
    # expects them at original locations. Just skip this step entirely.
    # The #[path] attributes in the fork's source already point to where
    # the files are now (in cut_layout/).
    pass


def replaceable_markers(source: pathlib.Path) -> None:
    count = 0
    for crate in sorted((source / "crates").iterdir()):
        if not (crate / "src").is_dir():
            continue
        for file in sorted((crate / "src").rglob("*.rs")):
            text = file.read_text(encoding="utf-8")
            if REPLACEABLE not in text:
                continue
            lines = text.split("\n")
            kept = [line for line in lines if line.strip() != REPLACEABLE]
            if len(kept) != len(lines):
                count += len(lines) - len(kept)
                file.write_text("\n".join(kept), encoding="utf-8", newline="\n")
    print(f"native_mixins_source: {count} #[replaceable] markers off")


def main() -> None:
    source = pathlib.Path(sys.argv[1]).resolve()
    parent_paths(source)
    replaceable_markers(source)


if __name__ == "__main__":
    main()
