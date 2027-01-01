"""Rewrite every `#[path = "..."]` that horizon-mixins cannot read.

horizon-mixins rejects any attribute containing '.' or '..'. Sunrise leaves several of
them (files split into cut_layout/, and files whose parent folder is several up). For
each one, copy the target next to the including file and set the attribute to the bare
name, so the module reads a file beside it.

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
                if ".." not in m.group(2) and target.is_file():
                    continue
                # horizon-mixins cannot read ".."; find the file by name and copy it
                # beside the including file.
                name = pathlib.Path(m.group(2)).name
                same = file.parent / name
                if same.is_file():
                    lines[i] = f'{m.group(1)}#[path = "{name}"]'
                    changed = True
                    print(f"native_fix_split: {file.relative_to(source)}: {m.group(2)} -> {name}")
                    continue
                found = [p for p in files if p.name == name]
                if not found:
                    print(f"native_fix_split: {file.relative_to(source)}: no {name} found")
                    continue
                same.write_bytes(found[0].read_bytes())
                lines[i] = f'{m.group(1)}#[path = "{name}"]'
                changed = True
                print(f"native_fix_split: {file.relative_to(source)}: {m.group(2)} -> {name} (copied)")
            if changed:
                file.write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    fix(pathlib.Path(sys.argv[1]).resolve())
