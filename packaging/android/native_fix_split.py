import pathlib
import sys

def main():
    source = pathlib.Path(sys.argv[1]).resolve()
    src = source / "crates/sunrise-client/src"
    cut_layout = src / "cut_layout"
    
    moved_files = ["benchmark_retention.rs", "server_startup_settings.rs"]
    
    # Copy files from src/ to cut_layout/ so cut_layout/game.rs #[path] resolves
    for fname in moved_files:
        src_file = src / fname
        cut_file = cut_layout / fname
        
        if src_file.exists() and not cut_file.exists():
            cut_file.write_bytes(src_file.read_bytes())
            print(f"native_fix_split: copied {fname} to cut_layout/")
    
    # Fix #[path] in cut_layout/game.rs: "../file.rs" -> "file.rs" (same folder now)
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
