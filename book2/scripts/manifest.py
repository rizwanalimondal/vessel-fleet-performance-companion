import hashlib
from pathlib import Path

import pandas as pd


def sha256(path):
    """The SHA-256 fingerprint of a file's contents, as 64 hexadecimal characters."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


raw = Path("data/raw")
current = pd.DataFrame([{"file": path.relative_to(raw).as_posix(),
                         "bytes": path.stat().st_size,
                         "sha256": sha256(path)}
                        for path in sorted(raw.rglob("*")) if path.is_file()])

manifest = Path("data/raw_manifest.csv")
if not manifest.exists():
    current.to_csv(manifest, index=False)
    print(len(current), "files recorded")
else:
    recorded = pd.read_csv(manifest)
    both = recorded.merge(current, on="file", how="outer", suffixes=("_then", "_now"), indicator=True)
    changed = both[(both["_merge"] == "both") & (both["sha256_then"] != both["sha256_now"])]
    added = both[both["_merge"] == "right_only"]
    missing = both[both["_merge"] == "left_only"]
    print(len(changed), "changed,", len(added), "new,", len(missing), "missing")
    for name in pd.concat([changed, added, missing])["file"]:
        print("  ", name)
