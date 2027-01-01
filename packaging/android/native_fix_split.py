import pathlib
import sys

def main():
    source = pathlib.Path(sys.argv[1]).resolve()
    src = source / "crates/sunrise-client/src"
    cut_layout = src / "cut_layout"
    
    # Files that were moved from src/ to cut_layout/
    moved_files = ["benchmark_retention.rs", "server_startup_settings.rs"]
    
    # Copy files back from cut_layout/ to src/ (original location)
    # Keep #[path] in cut_layout/game.rs as ../file.rs so it points to src/file.rs
    for fname in moved_files:
        cut_file = cut_layout / fname
        src_file = src / fname
        
        if cut_file.exists() and not src_file.exists():
            src_file.write_bytes(cut_file.read_bytes())
            print(f"native_fix_split: copied {fname} back to original location")

if __name__ == "__main__":
    main()
