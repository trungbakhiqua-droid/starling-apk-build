import pathlib
import sys
import re

def main():
    source = pathlib.Path(sys.argv[1]).resolve()
    src = source / "crates/sunrise-client/src"
    cut_layout = src / "cut_layout"
    
    # Files that were moved from src/ to cut_layout/
    moved_files = ["benchmark_retention.rs", "server_startup_settings.rs"]
    
    # 1. Copy files from cut_layout/ back to src/ (original location)
    for fname in moved_files:
        cut_file = cut_layout / fname
        src_file = src / fname
        
        if cut_file.exists() and not src_file.exists():
            src_file.write_bytes(cut_file.read_bytes())
            print(f"native_fix_split: copied {fname} back to original location")
    
    # 2. Fix #[path] attributes in cut_layout/game.rs
    # Change #[path = "../benchmark_retention.rs"] to #[path = "benchmark_retention.rs"]
    game_file = cut_layout / "game.rs"
    if game_file.exists():
        text = game_file.read_text(encoding="utf-8")
        original = text
        for fname in moved_files:
            text = text.replace(f'#[path = "../{fname}"]', f'#[path = "{fname}"]')
        if text != original:
            game_file.write_text(text, encoding="utf-8")
            print("native_fix_split: fixed #[path] attributes in cut_layout/game.rs")

if __name__ == "__main__":
    main()
