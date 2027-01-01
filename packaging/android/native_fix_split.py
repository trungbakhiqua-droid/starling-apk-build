"""Rewrite every `#[path = "..."]` that a module tree actually cannot resolve.

Sunrise split some modules into cut_layout/ and left attributes like
`#[path = "../../creatures/biome_facts.rs"]` pointing outside their own folder, and
moved some files away without updating the attribute. For each such attribute, find
the target by basename anywhere under the crate's src/, copy it next to the including
file and set the attribute to that name. If the target exists as written, leave it.

Usage: native_fix_split.py SOURCE
"""
import pathlib
import re
import sys

ATTR = re.compile(r'^(\s*)#\[path\s*=\s*"([^"]+)"\]\s*$')


def fix(source: pathlib.Path) -> None:
    for crate in sorted((source / "crates").iterdir()):
        src = crate / "src"
        if not src.is_dir():
            continue
        files = list(src.rglob("*.rs"))
        for file in sorted(files):
            text = file.read_text(encoding="utf-8")
            lines = text.split("\n")
            changed = False
            for i, line in enumerate(lines):
                m = ATTR.match(line)
                if not m:
                    continue
                target = (file.parent / m.group(2)).resolve()
                if target.is_file():
                    continue
                # Not where the attribute says: find the file by its name anywhere
                # in this crate's src/, copy it next to the including file, and
                # name it there.
                name = pathlib.Path(m.group(2)).name
                found = [p for p in files if p.name == name]
                if not found:
                    continue
                target_file = file.parent / name
                if target_file.exists():
                    continue
                found[0].write_bytes(target_file.write_bytes(found[0].read_bytes()) or b"") if False else None
                target_file.write_bytes(found[0].read_bytes())
                lines[i] = f'{m.group(1)}#[path = "{name}"]'
                changed = True
                print(f"native_fix_split: {file.relative_to(source)}: {m.group(2)} -> {name}")
            if changed:
                file.write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    fix(pathlib.Path(sys.argv[1]).resolve())
