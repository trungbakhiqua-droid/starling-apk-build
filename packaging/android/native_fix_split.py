# Fix native-mods build: copy moved files back after sunrise-materialize
# Sunrise split files into cut_layout/ but the pipeline expects them at original locations

import pathlib
import sys

def main():
    source = pathlib.Path(sys.argv[1]).resolve()
    cut_layout = source / "crates/sunrise-client/src/cut_layout"
    src = source / "crates/sunrise-client/src"
    
    # Files that were moved from src/ to cut_layout/
    moved_files = ["benchmark_retention.rs", "server_startup_settings.rs"]
    
    for fname in moved_files:
        src_file = src / fname
        cut_file = cut_layout / fname
        
        if cut_file.exists() and not src_file.exists():
            # Copy file back to original location
            src_file.write_bytes(cut_file.read_bytes())
            print(f"native_fix_split: copied {fname} back to original location")

if __name__ == "__main__":
    main()
